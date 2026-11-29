# ADR-010 · Startkonfiguration des LAPIS-Arbeitsplatzes

Angenommen am 29.11.2026. Ergänzt [ADR-008](ADR-008-central-communication-configuration.md)
um die Dateiauswahl der Desktop-Anwendung.

Die GUI bedient einen festen Aufbau. Die dokumentierten Anschlussdaten werden in
`config/devices.lapis.json` mitgeliefert. Für einen einzelnen Start hat
`--config` Vorrang. Sonst verwendet die GUI die in den Einstellungen gewählte
Datei, danach eine vorhandene `config/devices.local.json` und schließlich die
mitgelieferte Stationsdatei. Eine fehlerhafte oder fehlende gewählte Datei
führt zu einer Fehlermeldung. Der Bediener kann die Auswahl in den Einstellungen
korrigieren.

Der JSON-Editor verwendet dieselbe Validierung wie der Dateilader. Änderungen
am mitgelieferten Aufbau speichert er in einer eigenen Datei. Erst eine
erfolgreiche Auswahl oder Speicherung in den Einstellungen setzt den Pfad für
weitere Starts. Das Laden erzeugt unverbundene Geräteinstanzen. Verbindungen
öffnet der Bediener wie bisher ausdrücklich.
