"""Cross-device regressions with simulated instruments and real local files."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import Mock, patch

import numpy as np

from lapis_control.devices.laser.flare_nx import FlareNx, SystemFault, SystemStatus
from lapis_control.devices.oscilloscope.keysight_dsox1204g import AcquisitionTimeout, KeysightDSOX1204G, Waveform
from lapis_control.workflows.laser_shot import acquire_shot
from lapis_control.workflows.measurement import (ChannelSetup, Measurement, ScopeSetup, export_csv,
                                                load_measurement, save_measurement, waveform_statistics)


def scope_setup() -> ScopeSetup:
    return ScopeSetup(tuple(ChannelSetup(i, i <= 2, f'Signal {i}', 1, 0, 1, 'DC')
                            for i in range(1, 5)), 1e-5, 1, 2.5, 'POSITIVE', 10000)


def traces() -> dict[int, Waveform]:
    result = {}
    for ch in (1, 2):
        t = np.arange(5+ch) * ch * 2e-6
        v = np.arange(len(t), dtype=float)
        v[2] = np.nan
        result[ch] = Waveform(ch, t, v, np.arange(len(t), dtype=np.uint16),
                              {'x_increment': ch*2e-6}, np.isnan(v), v==0, v==4)
    return result


class ShotTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.fire, self.cancel = Event(), Event()
        self.enabled = False
        self.laser = Mock(spec=FlareNx, is_connected=True)
        self.laser.read_system_faults.return_value = SystemFault(0)
        self.laser.read_remote_enabled.return_value = False
        self.laser.read_system_status.side_effect = lambda: SystemStatus.EMISSION if self.enabled else SystemStatus.STANDBY
        self.laser.read_laser_enabled.side_effect = lambda: self.enabled
        self.laser.read_pulse_count.side_effect = AssertionError('Shot control queried the head pulse counter.')
        self.addCleanup(self.laser.read_pulse_count.assert_not_called)
        self.laser.arm_single_shot.side_effect = lambda: self.switch(True)
        self.laser.turn_off.side_effect = lambda: self.switch(False)
        self.scope = Mock(spec=KeysightDSOX1204G, idn='DSOX1204G,TEST')
        self.scope.wavegen_state.return_value = {'output': False}
        self.scope.wait_until_armed.side_effect = lambda **kw: self.events.append('scope ready')
        self.scope.single_trigger_seen.return_value = False
        self.scope.timed_ttl_window.side_effect = self.gate
        self.scope.wait_for_single.side_effect = lambda **kw: self.events.append('fresh acquisition')
        self.scope.read_waveforms.return_value = traces()
        self.scope.status.return_value = {'idn': self.scope.idn}

    def switch(self, enabled):
        self.enabled = enabled
        self.events.append('laser on' if enabled else 'laser off')

    def gate(self, *args, **kwargs):
        self.assertTrue(self.enabled)
        self.events.append('gate')
        return True

    def progress(self, stage):
        self.events.append(stage)
        if stage == 'armed':
            self.fire.set()

    def run_shot(self, **kwargs):
        options = dict(load='HIGHZ', cancel=self.cancel, fire=self.fire, progress=self.progress)
        return acquire_shot(self.laser, self.scope, scope_setup(), **{**options, **kwargs})

    def test_one_click_records_fresh_trace_after_verified_shutdown(self):
        measurement = self.run_shot()
        self.assertEqual(self.events, ['scope ready', 'laser on', 'armed', 'gate', 'laser off',
                                       'disarmed', 'fresh acquisition'])
        self.assertNotIn('laser_counts', measurement.metadata)
        self.assertEqual(measurement.metadata['trigger_source'], 'wavegen')
        self.assertEqual(measurement.labels, {1:'Signal 1', 2:'Signal 2'})
        self.scope.configure_ttl.assert_called_once_with(load='HIGHZ', low_v=0, high_v=5, frequency_hz=2,
                                                        pulse_width_s=20e-6)
        self.assertEqual(self.scope.timed_ttl_window.call_args.args, (.75, self.cancel))
        self.assertEqual(measurement.metadata['gate_limit_s'], .75)
        self.scope.read_waveforms.assert_called_once_with((1, 2), points=10000, stop=False)

    def test_cancel_in_wavegen_window_disarms_without_downloading(self):
        def cancel_gate(*args, **kwargs):
            self.cancel.set()
            return False

        self.scope.timed_ttl_window.side_effect = cancel_gate
        with self.assertRaises(InterruptedError):
            self.run_shot()
        self.assertFalse(self.enabled)
        self.assertIn('disarmed', self.events)
        self.scope.timed_ttl_window.assert_called_once()
        self.scope.read_waveforms.assert_not_called()

    def test_external_trigger_downloads_after_scope_event_without_wavegen(self):
        self.scope.single_trigger_seen.side_effect = [False, True]
        measurement = self.run_shot(load=None)
        self.assertEqual(measurement.metadata['trigger_source'], 'external')
        self.assertNotIn('laser_counts', measurement.metadata)
        self.assertEqual(self.events[-3:], ['laser off', 'disarmed', 'fresh acquisition'])
        self.scope.configure_ttl.assert_not_called()
        self.scope.timed_ttl_window.assert_not_called()

    def test_external_scope_report_after_deadline_cannot_yield_a_trace(self):
        with patch('lapis_control.workflows.laser_shot.time') as clock:
            clock.monotonic.return_value = 0.0

            def late_trigger(*, timeout_s):
                self.assertEqual(timeout_s, 1.0)
                clock.monotonic.return_value = 1.1
                return True

            self.scope.single_trigger_seen.side_effect = late_trigger
            with self.assertRaisesRegex(AcquisitionTimeout, 'external arming window'):
                self.run_shot(load=None, arm_timeout_s=1.0)
        self.assertFalse(self.enabled)
        self.scope.timed_ttl_window.assert_not_called()
        self.scope.read_waveforms.assert_not_called()
        self.scope.stop.assert_called_once()

    def test_hardware_interlock_and_preexisting_wavegen_block_arming(self):
        self.laser.read_system_faults.return_value = SystemFault.INTERLOCK_OPEN
        with self.assertRaisesRegex(RuntimeError, 'closed interlock'):
            self.run_shot()
        self.laser.read_system_faults.return_value = SystemFault(0)
        self.scope.wavegen_state.return_value = {'output': True}
        with self.assertRaisesRegex(RuntimeError, 'WaveGen is running'):
            self.run_shot()
        self.laser.arm_single_shot.assert_not_called()
        self.scope.timed_ttl_window.assert_not_called()

    def test_interlock_loss_and_cancellation_during_arm_disable_laser(self):
        def fault(stage):
            self.laser.read_system_faults.return_value = SystemFault.INTERLOCK_OPEN
            self.fire.set()

        with self.assertRaisesRegex(RuntimeError, 'permission lost'):
            self.run_shot(progress=fault)
        self.assertFalse(self.enabled)
        self.laser.read_system_faults.return_value = SystemFault(0)
        with self.assertRaises(InterruptedError):
            self.run_shot(progress=lambda _: self.cancel.set())
        self.assertFalse(self.enabled)
        self.scope.timed_ttl_window.assert_not_called()

    def test_expired_arm_or_premature_scope_trigger_never_starts_wavegen(self):
        with self.assertRaises(TimeoutError):
            self.run_shot(arm_timeout_s=1e-9)
        self.scope.single_trigger_seen.return_value = True
        with self.assertRaisesRegex(RuntimeError, 'Scope triggered before'):
            self.run_shot()
        self.scope.timed_ttl_window.assert_not_called()
        self.assertFalse(self.enabled)

    def test_active_trigger_input_blocks_wavegen(self):
        self.laser.read_system_status.side_effect = lambda: (SystemStatus.TRIGGER_INPUT if self.enabled
                                                            else SystemStatus.STANDBY)
        with self.assertRaisesRegex(RuntimeError, 'Trigger input is already active'):
            self.run_shot()
        self.scope.timed_ttl_window.assert_not_called()
        self.assertFalse(self.enabled)

    def test_transport_failure_and_missing_trigger_do_not_return_old_data(self):
        self.scope.timed_ttl_window.side_effect = OSError('OFF unconfirmed')
        with self.assertRaisesRegex(OSError, 'OFF unconfirmed'):
            self.run_shot()
        self.assertFalse(self.enabled)
        self.scope.timed_ttl_window.side_effect = self.gate
        self.scope.wait_for_single.side_effect = AcquisitionTimeout('missing trigger')
        with self.assertRaisesRegex(AcquisitionTimeout, 'missing trigger'):
            self.run_shot()
        self.scope.read_waveforms.assert_not_called()

    def test_lost_laser_connection_after_trigger_blocks_confirmation(self):
        def disconnect(*args, **kwargs):
            self.gate()
            self.laser.is_connected = False
            return True

        self.scope.timed_ttl_window.side_effect = disconnect
        with self.assertRaisesRegex(ConnectionError, 'Laser OFF unconfirmed'):
            self.run_shot()
        self.assertNotIn('disarmed', self.events)
        self.scope.timed_ttl_window.assert_called_once()
        self.scope.read_waveforms.assert_not_called()
        self.scope.stop.assert_called_once()

    def test_scope_triggered_before_laser_enable_blocks_arming(self):
        self.scope.require_untriggered_single.side_effect = RuntimeError('Premature trigger')
        with self.assertRaisesRegex(RuntimeError, 'Premature trigger'):
            self.run_shot()
        self.laser.arm_single_shot.assert_not_called()
        self.scope.timed_ttl_window.assert_not_called()
        self.scope.stop.assert_called_once_with()

    def test_wavegen_shutdown_failure_survives_secondary_scope_stop_error(self):
        self.scope.timed_ttl_window.side_effect = OSError('WaveGen OFF unconfirmed')
        self.scope.stop.side_effect = OSError('Scope session blocked')
        with self.assertLogs('lapis_control.workflows.laser_shot', 'ERROR'):
            with self.assertRaisesRegex(OSError, 'WaveGen OFF unconfirmed'):
                self.run_shot()
        self.laser.turn_off.assert_called_once()
        self.scope.timed_ttl_window.assert_called_once()
        self.scope.read_waveforms.assert_not_called()

    def test_changed_bender_blocks_trigger(self):
        check = Mock(side_effect=[{'electrodes': {'p0': {'enabled': True,'target_v': 15}}},
                                  {'electrodes': {'p0': {'enabled': False,'target_v': 15}}}])
        with self.assertRaisesRegex(RuntimeError, 'electrode setting changed'):
            self.run_shot(bender_check=check)
        self.scope.timed_ttl_window.assert_not_called()
        self.assertFalse(self.enabled)

    def test_no_edge_in_wavegen_window_does_not_attach_a_later_trace(self):
        self.scope.timed_ttl_window.side_effect = None
        self.scope.timed_ttl_window.return_value = False
        with self.assertRaisesRegex(AcquisitionTimeout, 'WaveGen window'):
            self.run_shot()
        self.laser.turn_off.assert_called_once()
        self.scope.timed_ttl_window.assert_called_once()
        self.scope.wait_for_single.assert_not_called()
        self.scope.read_waveforms.assert_not_called()

    def test_external_input_seen_without_scope_ends_the_arming_window(self):
        self.laser.read_system_status.side_effect = lambda: (SystemStatus.TRIGGER_INPUT if self.enabled
                                                             else SystemStatus.STANDBY)
        with patch.object(self.cancel, 'wait', side_effect=AssertionError('Trigger input was already active.')):
            measurement = acquire_shot(self.laser, None, scope_setup(), load=None, fire=self.fire,
                                       cancel=self.cancel, progress=self.progress)
        self.assertIsNone(measurement)
        self.assertFalse(self.enabled)


class TraceFileTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/'measurement.npz'
        self.record = Measurement(traces(), {1:'OptoSync',2:'Detektor, links'},
                                  {'transferred_utc':'2026-11-26T13:01:02+00:00','source':'single'})

    def test_roundtrip_preserves_every_axis_flag_and_raw_code(self):
        save_measurement(self.path, self.record)
        other = load_measurement(self.path)
        self.assertEqual(other.labels, self.record.labels)
        self.assertEqual(other.metadata, self.record.metadata)
        for ch, original in self.record.traces.items():
            actual = other.traces[ch]
            self.assertEqual(actual.preamble, original.preamble)
            for field in ('time_s','voltage_v','raw','missing','clipped_low','clipped_high'):
                np.testing.assert_equal(getattr(original, field), getattr(actual, field))
        with patch('numpy.savez_compressed', side_effect=OSError('full')):
            with self.assertRaises(OSError):
                save_measurement(self.path, self.record)
        self.assertEqual(load_measurement(self.path).metadata, self.record.metadata)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_csv_independent_lengths_and_statistics_with_gaps(self):
        out = self.path.with_suffix('.csv')
        export_csv(out, self.record)
        with out.open(encoding='utf-8', newline='') as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 13)
        self.assertEqual(rows[-1]['signal'], 'Detektor, links')
        self.assertEqual(float(rows[-1]['time_s']), self.record.traces[2].time_s[-1])
        self.assertEqual(rows[2]['missing'], '1')
        stats = waveform_statistics(self.record.traces[1], slice(1,5))
        self.assertEqual((stats['samples'], stats['missing'], stats['clipped'], stats['peak_to_peak']), (4,1,1,3))
        self.assertAlmostEqual(stats['mean'], 8/3)

    def test_old_curve_download_does_not_apply_draft_settings(self):
        scope = Mock(idn='test')
        scope.read_waveforms.return_value = traces()
        result = Measurement.download(scope, scope_setup(), 'memory', stop=True)
        self.assertNotIn('requested_setup', result.metadata)
        scope.configure_channel.assert_not_called()
        scope.arm_single.assert_not_called()
        scope.read_waveforms.assert_called_once_with((1,2), points=10000, stop=True)
