# Extrel Command System

Der erste Versuch am LAPIS-Aufbau hat zwei Dinge bestätigt. Der Labor-PC
(`172.16.0.2`) konnte den Controller über Ethernet auf `172.16.0.1:30000`
erreichen. Auf einer frisch geöffneten TCP-Verbindung lieferte die
Versionsabfrage die Antwort `1.0`. Anfrage und Antwort sind im
[Testnotebook](test_extrel_command_system.ipynb) als Hexdump erhalten.

## Unterlagen aus der Merlin-Installation

Das lokal bereitgestellte Archiv `Extrel_Kommunikationstest.zip` enthält den
Verzeichnisbaum der Merlin-Installation, zwei Herstellerhandbücher und die
beiden für den Versuch relevanten Dateien aus `programs`.

| Datei | Bedeutung für den Versuch |
|---|---|
| `RemoteDsp.ini` | Im Abschnitt `[Device]` stehen die getestete Ethernet-Adresse und Port `30000`. Für USB nennt ein Kommentar die Adresse `172.17.0.1`. |
| `RemoteDsp.dll` | Grundlage für das Nachrichtenformat und den Opcode `0xC9` der Versionsabfrage im Notebook. |

Das Notebook verwendet Python-Sockets aus der Standardbibliothek. Die DLL und
die INI-Datei müssen zum Ausführen des Notebooks nicht installiert oder kopiert werden.

## Beim nächsten Labortermin

1. Das Notebook am Labor-PC öffnen, sobald keine Messung läuft und Merlin vom Controller getrennt ist.
2. In der ersten Codezelle `HOST` und `PORT` mit der lokalen `RemoteDsp.ini` abgleichen. Dann die Zelle „TCP-Verbindung prüfen“ ausführen.
3. Für eine erneute Versionsabfrage `QUERY_FIRMWARE` in der letzten Zelle auf `True` setzen und diese einmal ausführen. Die gespeicherten Ausgaben stammen aus dem ersten Versuch.

Weitere Controllerbefehle und die Anbindung an die LAPIS-Anwendung sind offen.
