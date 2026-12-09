# LAPIS Control Suite

Desktop-Anwendung für Bender, Kammerdruck, Pumpendiagnose, Laser und Oszilloskop am LAPIS-Aufbau. PySide6 übernimmt die Bedienung. Gerätezugriffe und Dateiübertragungen laufen im Hintergrund.

## Desktop-Anwendung starten

Unter Windows im Projektordner **LAPIS starten.cmd** doppelklicken. Bei einer neuen Installation zuerst die Projektumgebung einrichten:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[gui]"
.\.venv\Scripts\python.exe -m lapis_control.gui
```

Beim Start lädt die Anwendung die Gerätekonfiguration für den LAPIS-Aufbau. **Geräte verbinden** öffnet die Verbindungen. Jedes Gerät lässt sich auch einzeln verbinden und bedienen. Eine vorhandene NPZ-Messung lässt sich direkt offline öffnen.

Unter **Einstellungen → Gerätekonfiguration** steht der Pfad der geladenen JSON. Über **Datei bearbeiten** lassen sich etwa COM-Ports und die VISA-Adresse ändern. Beim ersten Anpassen des mitgelieferten Aufbaus speichert **Kopie speichern** eine eigene Datei. **Andere Datei wählen** übernimmt eine vorhandene JSON. Die Anwendung merkt sich die Auswahl für den nächsten Start. Ohne gespeicherte Auswahl verwendet sie eine vorhandene `config/devices.local.json` oder den mitgelieferten [LAPIS-Aufbau](config/devices.lapis.json). Mit `--config "Pfad\zum\aufbau.json"` lässt sich die Datei für einen einzelnen Start vorgeben.

## Am Arbeitsplatz

- **Einstellungen.** Links unten lassen sich Design und Sprache umstellen. Zur Wahl stehen Dunkel, Hell und die Systemeinstellung sowie Deutsch und Englisch. Die Auswahl wirkt sofort und wird für den nächsten Start gespeichert. Unter Windows übernimmt die Titelleiste das Design.
- **Tastenkürzel.** `Strg+1` bis `Strg+6` öffnen Laborübersicht, Messdaten, Vakuum, Bender, Laser und Oszilloskop in dieser Reihenfolge. `Strg+Tab` und `Strg+Umschalt+Tab` wechseln zur nächsten oder vorherigen Seite. `Strg+,` öffnet die Einstellungen mit der vollständigen Liste. Mit `Strg+O` eine Messdatei öffnen und mit `Strg+S` die ausgewählte Messung als NPZ speichern.
- **Sitzungsprotokoll.** Unter **Laborübersicht → Sitzungsprotokoll → Logdatei öffnen** lässt sich das laufende Protokoll einsehen. Unter Windows liegt es standardmäßig in `%LOCALAPPDATA%\LAPIS Control Suite\logs\lapis-control.log`. Es enthält Bedienmeldungen, Gerätefehler und Ausnahmeursachen mit Zeitstempeln. Beim TIC stehen auch gesendete Abfragen, empfangene Telegramme, Antwortzeiten und verworfene Fragmente darin. Beim Neustart wird die Datei fortgeschrieben. Ab 4 MiB beginnt eine neue Datei, die letzten drei Vorgänger bleiben im selben Ordner. Mit `--log-dir "D:\LAPIS-Logs"` lässt sich der Ordner wählen.
- **Geräte trennen.** Ein Klick während einer Statusabfrage merkt das Trennen vor. Das Gerät schließt, sobald die laufende Abfrage zurückkehrt. Die übrigen Geräte können währenddessen bereits getrennt werden. Während einer Aufnahme, Regelung oder eines Schaltvorgangs schützt die bestehende Gerätesperre den laufenden Vorgang.
- **Vakuum.** Nach dem Verbinden liest die Anwendung etwa sekündlich die gewählte Messröhre. Der Druck in mbar bleibt beim Seitenwechsel sichtbar. Ein Lesefehler oder ein Alter ab vier Sekunden ersetzt die Zahl durch einen Strich. Das separate Pumpenmonitoring liest Zustand, Drehzahl bzw. Motorfrequenz, Leistung, Temperaturen und Meldungen von nEXT und nXDS im gewählten Intervall.
- **Bender.** Für P0, P1, N0 und N1 vorzeichenrichtige Vorgaben eingeben. Mit **Sollwerte setzen** lassen sich die Spannungen auch bei aktiver HV ändern. Läuft gerade eine Statusabfrage, führt die Anwendung den Auftrag nach erfolgreichem Lesen aus. **HV einschalten** setzt die angezeigten Vorgaben und aktiviert die vier zuvor ausgeschalteten Kanäle. **Regelung mit HV starten** kann bereits aktive Kanäle übernehmen, wenn alle vier Sollwerte passen. Während der Nachregelung gelten neue Eingaben ab **Regelziele übernehmen**. Geänderte Elektroden durchlaufen erneut die eingestellte Einschwingzeit. Die Stromanzeige zeigt den gemessenen Strom in µA. Die Strombegrenzung folgt der vorhandenen Geräteeinstellung. Stoppen fährt die Kanäle ab und prüft Status und interne Restspannung. Auch beim Trennen fährt die Anwendung von ihr übernommene HV ab.
- **Oszilloskop.** Für CH1–CH4 Signalnamen, Aufnahmeauswahl, Skalierung, Offset, Tastkopf und Kopplung einstellen. Triggerquelle, Schwelle, Flanke, Zeitbasis, Aufnahmemodus und Punktzahl wählen. **Neue Single-Aufnahme** übernimmt diese Einstellungen und wartet auf einen frischen Trigger. **Vorhandene Kurve abrufen** stoppt die Erfassung und übernimmt die gewählten, bereits am Gerät angezeigten Kanäle mit ihren eigenen Zeitachsen.
- **Laser.** Im Labor den Interlock schließen. Für die Triggerquelle **Oszilloskop · WaveGen** am Scope unter *Utility → Options → Auxiliary → Gen Out* die Quelle *WaveGen* wählen und den Generator ausschalten. Im Oszilloskop-Tab den Kanal und die Flanke einstellen, die auf den Puls reagieren. Im CH1-Loopback war das die steigende Flanke bei 2,5 V. Einen gespeicherten Interlockfehler bei Bedarf über die separate Taste quittieren. **Scharfstellen** prüft Laserstatus und Scope-Bereitschaft. Bei verbundenem Bender werden alle vier Elektroden auf Zustand und Spannungsabweichung geprüft. **TTL auslösen** startet WaveGen mit 0–5 V, 20 µs Pulsbreite und 2 Hz. Der Laser-Tab verwendet High-Z. An einem tatsächlichen 50-Ω-Abschluss ergibt sich damit ein Pulspegel von etwa 2,5 V. [WaveGen-Last und Pegelanzeige bei Keysight](https://helpfiles.keysight.com/Standalone_BenchVueSoftware_PW_HelpFiles/PWScopeApp/Content/GUI/WaveGen%20Option/Waveform%20Configuration/Output%20Load%20Impedance.htm)

  Unter **Scharfstellzeit** für den nächsten Versuch 1 bis 60 Sekunden wählen (Vorgabe 15 Sekunden). Die Zeit beginnt mit der bestätigten Laserfreigabe und gilt für beide Triggerquellen. Die Restzeit ist auch beim Wechsel auf einen anderen Tab sichtbar.

  Sobald das Scope den ersten frischen Trigger im Statusbyte meldet, fordert das Backend WaveGen AUS an. Fehlt die Rückmeldung, fordert die Software nach 750 ms ab dem Einschaltbefehl AUS an. Ein Abbruch oder das Ende der Scharfstellzeit beendet das Warten früher. Nach bestätigtem WaveGen-AUS und Laser-AUS lädt die GUI die frische Einzelaufnahme herunter. Fehlt die Scope-Flanke im TTL-Fenster, meldet sie die fehlende Aufnahme. Eine unbestätigte Abschaltung erscheint als Fehler. Eine erneute Ausgabe braucht eine neue Bedienfreigabe. **Status lesen** zeigt den vom Lasercontroller gemeldeten Kopfzähler als Diagnosewert.

- **Externer Einzeltrigger.** Für eine hardwareseitig begrenzte Einzelausgabe die externe Einzelpulsquelle wählen. Mit verbundenem Scope löst die erste frische Scope-Flanke die Abschaltung und anschließend den Kurvendownload aus. Ohne Scope endet die Freigabe bei beobachtetem aktivem Triggereingang oder mit Ablauf der gewählten Scharfstellzeit. Kurze TTL-Pulse können zwischen zwei Statusabfragen liegen. Die GUI zeigt in diesem Modus das Ende des Triggerfensters an.
- **Messdaten.** Übertragene Messungen stehen einzeln zur Auswahl. Einen Zeitbereich mit der Maus aufziehen, um Min, Max, Spitze–Spitze, Mittelwert, RMS und die Zahl fehlender oder geclippter Samples zu sehen. **NPZ speichern** sichert Zeitachsen, Messwerte, Rohcodes, Qualitätsmasken, Signalnamen und Metadaten. **CSV exportieren** erzeugt eine Zeile je Sample mit Kanal, Signalname, Zeit in Sekunden, Spannung in Volt und Qualitätsflags. Der Zeitpunkt in `transferred_utc` bezeichnet die Übertragung. Ein mitgespeicherter Druckwert trägt seinen eigenen Lesezeitpunkt.
- **Messprofil.** Benderziele, Reglerparameter, Scope-Belegung und Monitoringeinstellungen können in einer eigenen JSON gespeichert werden. Laden übernimmt die Eingabefelder. Verbinden, Übernehmen, HV und Laserfreigabe bleiben eigene Bedienaktionen.

**Stand der Erprobung.** Die Geräte-Notebooks dokumentieren reale Einzelversuche, darunter einen extern ausgelösten Laserpuls. Beim Bender stimmte die intern gemessene Spannung (VMEAS) an den geprüften Punkten gut mit einem Multimeter überein. [Multimetervergleich der NHS-Module](src/lapis_control/devices/bender/README.md#multimetervergleich)

Im elektrischen Loopback am DSOX1204G zeigte Test 9c einen 19,95-µs-Puls. Das Messfenster reichte bis 900 ms nach der ersten Flanke und umfasste den nächsten möglichen Puls bei 500 ms. Am Arbeitsplatz wurde bei **TTL auslösen** ein einzelner optischer Puls beobachtet. Beim alleinigen Scharfstellen blieb die Emission aus. Die periodische Ausgabe hängt von den Antwortzeiten von Scope, USB und Betriebssystem ab. [Loopback in Test 9c](src/lapis_control/devices/oscilloscope/test_oscilloscope.ipynb) · [Laser-Testaufbau](src/lapis_control/devices/laser/README.md)

## Projektstruktur

```text
LAPIS-Control-Suite/
├── pyproject.toml                 Paket und optionale Abhängigkeiten
├── config/                       Beispiel für aufbauspezifische Anschlussdaten
├── docs/
│   ├── architecture/             ADRs, Herkunft und Bewertung
│   └── development/              Einrichtung und Struktur
├── src/lapis_control/
│   ├── devices/
│   │   ├── base_device.py        Optionale minimale Basis, keine Pflichtvererbung
│   │   ├── bender/               Treiber, Notebook, Dokumentation und tests/
│   │   ├── extrel_command_system/ Erster Kommunikationstest mit dem Extrel-Controller
│   │   ├── laser/                Treiber, Notebook, Dokumentation und tests/
│   │   ├── oscilloscope/         Treiber, Notebook, Dokumentation und tests/
│   │   └── vacuum/               Edwards TIC, Notebook, Dokumentation und tests/
│   ├── gui/                     PySide6-Oberfläche, Gerätejobs und Kurvendarstellung
│   └── workflows/               Regelung, Lasermessung, Kurvenübertragung und Auswertung
└── tests/                       Offline-Tests der Konfiguration, Workflows und GUI
```

Die Geräteordner enthalten weiterhin ihre Test-Notebooks. Die
[Strukturbeschreibung](docs/development/project-layout.md) erläutert Zuständigkeiten
und die Zuordnung der früheren Pfade unter `Treiber/`.

## Entwicklungsumgebung

Python ab 3.10 verwenden. Aus dem Repository-Root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[notebook]"
```

In VS Code `.venv\Scripts\python.exe` als Interpreter und Notebook-Kernel wählen.
Für reine Geräteansteuerung genügt `pip install -e .`; Matplotlib/Jupyter sind
optional. PySide6 wird mit `pip install -e ".[gui]"` installiert.
Eine funktionierende VISA-Laufzeit für das Scope ist unabhängig von der
Python-Paketinstallation erforderlich. Details: [Einrichtung](docs/development/setup.md).

## Geräte und Tests

| Gerät | Dokumentation | Interaktiver Test |
|---|---|---|
| Bender / iseg NHS | [README](src/lapis_control/devices/bender/README.md) | [test_bender.ipynb](src/lapis_control/devices/bender/test_bender.ipynb) |
| Keysight DSOX1204G | [README](src/lapis_control/devices/oscilloscope/README.md) | [test_oscilloscope.ipynb](src/lapis_control/devices/oscilloscope/test_oscilloscope.ipynb) |
| Coherent Flare NX | [README](src/lapis_control/devices/laser/README.md) | [test_laser.ipynb](src/lapis_control/devices/laser/test_laser.ipynb) |
| Edwards TIC / nEXT 300 / nXDS | [README](src/lapis_control/devices/vacuum/README.md) | [test_vacuum.ipynb](src/lapis_control/devices/vacuum/test_vacuum.ipynb) |
| Extrel Command System (erster TCP-Test mit Firmwareabfrage) | [README](src/lapis_control/devices/extrel_command_system/README.md) | [test_extrel_command_system.ipynb](src/lapis_control/devices/extrel_command_system/test_extrel_command_system.ipynb) |

Alle vorhandenen Offline-Regressionstests gemeinsam, ohne Gerätezugriff:

```powershell
python -m unittest discover -s src -t src -v
python -m unittest discover -s tests -t . -v
```

Einzelne Geräteordner unterstützen weiterhin `python -m unittest discover -s tests -v`.
Hardwaretests werden bewusst über das zugehörige Notebook oder CLI gestartet.
Schreib-/Ausgabefreigaben in den Notebooks stehen zunächst auf `False`.
Nach der Strukturumstellung vorhandene Kernel neu starten und die Notebooks am
neuen Pfad öffnen; gespeicherte Messausgaben bleiben erhalten.

Beispiel für einen Paketimport nach der Installation:

```python
from lapis_control.devices.bender.iseg_nhs import Bender
from lapis_control.devices.oscilloscope.keysight_dsox1204g import KeysightDSOX1204G
from lapis_control.devices.laser.flare_nx import FlareNx
```

Import und Instanziierung öffnen bei keinem Treiber eine Verbindung. Einheitlich
gilt: `device.connect()` verbindet, `device.close()` schließt. Alternativ übernimmt
ein `with`-Block beides:

```python
scope = KeysightDSOX1204G("USB0::...::INSTR")  # Settings only; use the actual address.
with scope:
    print(scope.idn)
```

`connect()` gibt die Instanz zurück und verwendet eine bereits intakte Verbindung
weiter. `close()` lässt beim Bender HV unverändert, versucht beim Laser OFF und
schaltet beim Scope WaveGen ab, sofern die Instanz ihn verwendet hat. Details und
Kompatibilitätsaliase stehen in [ADR-007](docs/architecture/ADR-007-driver-lifecycle-and-protocol-settings.md).

## Anschlussdaten und Entwicklung

[config/devices.example.json](config/devices.example.json) enthält Aufbaudaten und
Kommunikationsparameter. Eine lokale Kopie `config/devices.local.json` wird von Git
ignoriert. `lapis_control.configuration.load_devices(path)` prüft die gewählte
Datei und erzeugt unverbundene Geräteobjekte. Die JSON enthält ausschließlich
einstellbare Werte. Das feste Kommunikationsprotokoll legt der jeweilige Treiber fest.
Die Notebooks der integrierten Geräte wählen die Datei über `CONFIG_PATH`. Details und ein Beispiel
stehen in der [Konfigurationsanleitung](config/README.md).

Dokumentation und Notebook-Erklärungen sind Deutsch; Programmbezeichner,
Kommentare und Docstrings sind Englisch. Gerätekommunikation bleibt in den
Treibern, GUI-Zustand in `gui/` und geräteübergreifende Logik in `workflows/`.
Ein späterer Simulationsmodus ist vorgesehen, aktuell existieren nur die
gezielten Geräte-Doubles der Offline-Tests.

Verbindliche Projektanweisungen stehen in [AGENTS.md](AGENTS.md).
