"""Locate the station setup and edit its JSON without opening device connections."""
from __future__ import annotations

from importlib.metadata import files
from pathlib import Path

from PySide6.QtCore import QIODevice, QSaveFile, QSettings, QStandardPaths
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFileDialog, QPlainTextEdit, QVBoxLayout, QWidget

from lapis_control.configuration import Device, devices_from_json
from .i18n import tr
from .widgets import label


def station_setup() -> Path:
    package_root = Path(__file__).resolve().parents[2]
    if package_root.name == 'src':
        return package_root.parent / 'config' / 'devices.lapis.json'
    shared = Path('share/lapis-control-suite/config/devices.lapis.json')
    for entry in files('lapis-control-suite') or ():
        if entry.parts[-len(shared.parts):] == shared.parts and entry.locate().is_file():
            return Path(entry.locate()).resolve()
    return package_root / shared  # Flat installations, e.g. pip --target.


def startup_setup(preferences: QSettings, station: Path) -> Path:
    saved = preferences.value('deviceConfigPath')
    if isinstance(saved, str) and saved.strip():
        return Path(saved)
    for local in (station.with_name('devices.local.json'), Path('config/devices.local.json')):
        if local.is_file():
            return local
    return station


class SetupEditor(QDialog):
    def __init__(self, path: Path, original: str, station: Path, parent: QWidget) -> None:
        super().__init__(parent)
        self.path = path
        self.original = original
        self.station = station
        self.devices: dict[str, Device] = {}
        self.setWindowTitle(tr('Gerätekonfiguration bearbeiten'))
        self.resize(640, 520)
        layout = QVBoxLayout(self)
        layout.addWidget(label(str(path), 'muted', wrap=True))
        self.editor = QPlainTextEdit()
        self.editor.setPlainText(original)
        self.editor.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        layout.addWidget(self.editor)
        self.error = label('', 'problem', wrap=True)
        self.error.hide()
        layout.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        if path == station:
            buttons.button(QDialogButtonBox.StandardButton.Save).setText(tr('Kopie speichern …'))
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save(self) -> None:
        contents = self.editor.toPlainText()
        try:
            devices = devices_from_json(contents)
            target = self.path
            if target == self.station:
                folder = Path('config') if Path('config').is_dir() else Path(
                    QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation))
                name, _ = QFileDialog.getSaveFileName(self, tr('Konfigurationskopie speichern'),
                                                      str(folder / 'devices.local.json'), tr('Gerätekonfiguration (*.json)'))
                if not name:
                    return
                target = Path(name).resolve()
                if target == self.station:
                    self.show_error(tr('Für die eigene Konfiguration bitte eine andere Datei wählen.'))
                    return
            elif target.read_text(encoding='utf-8-sig') != self.original:
                self.show_error(tr('Die Datei wurde inzwischen geändert. Zum Bearbeiten erneut öffnen.'))
                return
            payload = (contents.rstrip() + '\n').encode('utf-8')
            file = QSaveFile(str(target))
            if not file.open(QIODevice.OpenModeFlag.WriteOnly) or file.write(payload) != len(payload) or not file.commit():
                raise OSError(file.errorString())
        except (ValueError, OSError) as exc:
            self.show_error(str(exc))
            return
        self.path = target
        self.devices = devices
        self.accept()

    def show_error(self, text: str) -> None:
        self.error.setText(text)
        self.error.show()
