"""Operator-armed acquisition using a physical interlock and external TTL."""
from __future__ import annotations

from collections.abc import Callable
import logging
import math
from threading import Event
import time

from lapis_control.devices.laser.flare_nx import FlareNx, SystemStatus
from lapis_control.devices.oscilloscope.keysight_dsox1204g import AcquisitionTimeout, KeysightDSOX1204G
from .measurement import Measurement, ScopeSetup

WAVEGEN_FREQUENCY_HZ = 2.0
WAVEGEN_PULSE_WIDTH_S = 20e-6
# Allow the observed one-period startup plus half a period for detection.
MAX_GATE_S = 1.5 / WAVEGEN_FREQUENCY_HZ
DEFAULT_ARM_TIMEOUT_S = 15.0
log = logging.getLogger(__name__)


def check_cancel(cancel: Event) -> None:
    if cancel.is_set():
        raise InterruptedError('Operation cancelled.')


def _check_armed(laser: FlareNx) -> SystemStatus:
    faults = laser.read_system_faults()
    status = laser.read_system_status()
    blocking = SystemStatus.FAULT | SystemStatus.WARM_UP | SystemStatus.TEMPERATURE_FAULT
    if faults or status & blocking or not laser.read_laser_enabled():
        raise RuntimeError(f'Laser permission lost (faults 0x{faults:08X}, status 0x{status:08X}).')
    return status


def _wait_for_trigger(laser: FlareNx, scope: KeysightDSOX1204G | None, timed: bool,
                      fire: Event, cancel: Event, deadline: float,
                      check_electrodes: Callable[[], None]) -> bool:
    while time.monotonic() < deadline:
        check_cancel(cancel)
        status = _check_armed(laser)
        check_cancel(cancel)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        if scope is None:
            triggered = bool(status & SystemStatus.TRIGGER_INPUT)
        else:
            triggered = scope.single_trigger_seen(timeout_s=min(remaining, 1.0))
            if time.monotonic() >= deadline:
                break
        if triggered:
            if timed:
                raise RuntimeError('Scope triggered before the requested WaveGen start.')
            return True
        if timed and fire.is_set():
            check_electrodes()
            if _check_armed(laser) & SystemStatus.TRIGGER_INPUT:
                raise RuntimeError('Trigger input is already active.')
            check_cancel(cancel)
            return scope.timed_ttl_window(MAX_GATE_S, cancel, deadline=deadline)
        cancel.wait(min(0.1, max(0.0, deadline - time.monotonic())))
    check_cancel(cancel)
    if timed:
        raise TimeoutError('Arming window expired before WaveGen start.')
    return False


def acquire_shot(laser: FlareNx, scope: KeysightDSOX1204G | None, setup: ScopeSetup, *,
                 load: str | None, fire: Event, cancel: Event,
                 progress: Callable[[str], None], arm_timeout_s: float = DEFAULT_ARM_TIMEOUT_S,
                 bender_check: Callable[[], dict] | None = None) -> Measurement | None:
    """Use one operator arm per attempt. load=None selects an external single-pulse source.

    WaveGen runs until the scope reports its first trigger or the time limit
    expires. After verified shutdown, return the fresh scope recording. Without a
    scope an external arming window ends on observed trigger input or timeout.
    """
    if not math.isfinite(arm_timeout_s) or arm_timeout_s <= 0:
        raise ValueError('Arming timeout must be positive and finite.')
    if load is not None and (scope is None or load not in ('HIGHZ', '50OHM')):
        raise ValueError('Select the connected WaveGen load and connect the scope.')
    check_cancel(cancel)
    faults = laser.read_system_faults()
    if faults or laser.read_laser_enabled() or laser.read_remote_enabled():
        raise RuntimeError(f'Arming requires a closed interlock, zero faults, ENA and REM off (0x{faults:08X}).')
    if laser.read_system_status() & SystemStatus.TRIGGER_INPUT:
        raise RuntimeError('Trigger input must be low before setup.')
    pending = False
    electrode_checks = []

    def check_electrodes() -> None:
        if bender_check is None:
            return
        snapshot = bender_check()
        if electrode_checks:
            for key, reading in snapshot['electrodes'].items():
                old = electrode_checks[0]['electrodes'][key]
                if reading['enabled'] != old['enabled'] or reading['target_v'] != old['target_v']:
                    raise RuntimeError(f'{key}: electrode setting changed after arming.')
        electrode_checks.append(snapshot)

    try:
        if scope is not None:
            if scope.wavegen_state()['output']:
                raise RuntimeError('WaveGen is running. Switch it off before arming.')
            setup.apply(scope)
            if load is not None:
                scope.configure_ttl(load=load, low_v=0, high_v=5, frequency_hz=WAVEGEN_FREQUENCY_HZ,
                                    pulse_width_s=WAVEGEN_PULSE_WIDTH_S)
        laser.configure_single_shot()
        check_cancel(cancel)
        if scope is not None:
            pending = True
            scope.arm_single()
            scope.wait_until_armed(cancel=cancel)
        check_electrodes()
        if scope is not None:
            scope.require_untriggered_single()
        check_cancel(cancel)
        try:
            laser.arm_single_shot()
            deadline = time.monotonic() + arm_timeout_s
            progress('armed')
            edge_seen = _wait_for_trigger(laser, scope, load is not None, fire, cancel,
                                          deadline, check_electrodes)
        finally:
            # Independent serial connection, also attempted after a VISA failure.
            # The driver closes the port itself on ambiguous laser enable.
            connected_at_shutdown = laser.is_connected
            if connected_at_shutdown:
                laser.turn_off()
                progress('disarmed')
        if not connected_at_shutdown:
            raise ConnectionError('Laser OFF unconfirmed because the laser disconnected.')
        check_cancel(cancel)
        if scope is None:
            return None
        if not edge_seen:
            window = 'external arming' if load is None else 'WaveGen'
            raise AcquisitionTimeout(f'No fresh scope trigger reported in the {window} window.')
        scope.wait_for_single(cancel=cancel)
        pending = False
        measurement = Measurement.download(scope, setup, 'laser', stop=False)
        measurement.metadata['trigger_source'] = 'external' if load is None else 'wavegen'
        if load is not None:
            measurement.metadata.update(gate_limit_s=MAX_GATE_S, wavegen_frequency_hz=WAVEGEN_FREQUENCY_HZ,
                                        wavegen_pulse_width_s=WAVEGEN_PULSE_WIDTH_S)
        if electrode_checks:
            measurement.metadata['bender_checks'] = electrode_checks
        return measurement
    except BaseException:
        if pending:
            try:
                scope.stop()
            except Exception:
                log.exception('Scope STOP also failed while ending the shot.')
        raise
