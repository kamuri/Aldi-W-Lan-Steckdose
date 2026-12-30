# Aldi-WLAN-Steckdose (Easy Home / smart2connect) ohne App nutzen

Die WLAN-Stecker „Easy Home“ von Aldi wurden mit der App **smart2connect** eingerichtet und geschaltet. Diese App gibt es praktisch nicht mehr. Mit den Skripten hier funktionieren die Stecker trotzdem weiter: **lokal, ohne App, ohne Konto und ohne Cloud.**

*English: Local control for the Aldi "Easy Home" Wi-Fi plugs (INTER-UNION DIS-124, Lierda module) after the smart2connect app disappeared from the stores. Join them to Wi-Fi, switch them, read their state and use the built-in 433 MHz transmitter with plain Python. The [protocol](docs/protokoll.md) is documented; the docs are in German.*

## Warum dieses Projekt?

Ohne App lässt sich ein Stecker nicht mehr in ein neues WLAN bringen. Nach einem Routerwechsel wäre er Elektroschrott, obwohl er noch einwandfrei funktioniert.

| System | Stand (Dezember 2026) |
|---|---|
| **iOS** | Im deutschen App Store nicht mehr zu finden. |
| **Android** | Im deutschen Play Store nicht mehr abrufbar, weder die alte (1.x) noch die neue App (2.0). Die neuesten Fassungen, die sich auf APK-Seiten noch finden ließen, stammen von 2018. Seitdem sind keine Updates zu finden. |

Wer die App noch installiert hat, kann sie womöglich weiter benutzen. Verlassen sollte man sich darauf nicht.

## Was funktioniert

| Funktion | Stand |
|---|---|
| Ein- und ausschalten, mit Bestätigung | getestet |
| Schaltzustand und Version lesen | getestet |
| Stecker im Netz finden | getestet |
| Stecker in ein neues WLAN bringen | getestet, über das WLAN eines Raspberry Pi |
| Funksteckdosen über den eingebauten 433-MHz-Sender schalten | getestet mit DIS-119 |
| Funkdimmer und Vierfachsteckdosen | aus der App übernommen, nicht getestet |
| ioBroker | getestet |
| Zeitschaltuhr, Countdown und Anwesenheitsschutz im Stecker | nicht eingebaut, Lesebefehle [dokumentiert](docs/protokoll.md) |

## Geräte

| Gerät | Modell | Ergebnis |
|---|---|---|
| Easy Home WIFI ADAPTER | DIS-124 (05/2016, Version 5.00 / 5.94) | zwei Stück getestet |
| Easy Home FUNK ADAPTER | DIS-119 (05/2016, 433,92 MHz) | Anlernen, Ein und Aus getestet |

Andere Geräte, die mit smart2connect liefen, könnten ebenfalls funktionieren. Rückmeldungen gern als Issue.

## Schnellstart

Benötigt wird nur **Python 3.10 oder neuer**, keine Zusatzpakete.

```
git clone https://github.com/kamuri/Aldi-W-Lan-Steckdose.git
cd Aldi-W-Lan-Steckdose
python stecker.py suchen
```

Unter Linux heißt der Befehl meist `python3`. Leuchtet der Stecker blau, ist er bereits in einem WLAN und wird gefunden, wenn der Rechner im selben Netz ist. IP und MAC aus der Ausgabe einsetzen:

```
python stecker.py ein    192.168.1.50 00:95:69:12:34:56
python stecker.py aus    192.168.1.50 00:95:69:12:34:56
python stecker.py status 192.168.1.50 00:95:69:12:34:56
```

Wird er nicht gefunden: [in ein WLAN bringen](docs/anmelden.md) oder [Fehlersuche](docs/fehlersuche.md).

## Dokumentation

- [Stecker in ein WLAN bringen](docs/anmelden.md)
- [Funksteckdosen schalten](docs/funk.md)
- [ioBroker einrichten](docs/iobroker.md)
- [Fehlersuche und LED-Anzeigen](docs/fehlersuche.md)
- [Weboberfläche des Steckers](docs/weboberflaeche.md)
- [Protokoll](docs/protokoll.md)

| Datei | Zweck |
|---|---|
| `stecker.py` | Hauptprogramm: suchen, anmelden, schalten, Funk |
| `pi-anmelden.sh` | Anmeldung über das WLAN eines Raspberry Pi |
| `pi-ap.sh`, `mini_dhcp.py` | Raspberry Pi bildet ein altes WLAN nach |
| `iobroker-aldi-stecker.js` | Skript für den JavaScript-Adapter von ioBroker |

## Sicherheit

- **Jeder im selben Netz kann die Stecker schalten.** Es gibt kein Passwort, und der Schlüssel ist bei allen Geräten gleich.
- **Standardpasswort ändern:** Der Stecker hat eine [Weboberfläche](docs/weboberflaeche.md) mit dem Login `admin` / `admin`, in der laut Forum auch das WLAN-Passwort steht.
- Nichts anschließen, was unbeaufsichtigt gefährlich wird, zum Beispiel Heizgeräte.
- Die Stecker nicht aus dem Internet erreichbar machen, am besten in ein eigenes Netz für Smart-Home-Geräte stellen.
- Beim Anmelden wird das WLAN-Passwort praktisch ungeschützt gefunkt. So arbeitet das Verfahren des Herstellers, daran kann dieses Projekt nichts ändern.

## Dank

Die ursprünglichen Befehle zum Ein- und Ausschalten über UDP-Port 8530 hat **Heiko** 2016 im [Forum von mikrocontroller.net](https://www.mikrocontroller.net/topic/406749) veröffentlicht. Sie waren der Ausgangspunkt für dieses Projekt. Die Befehle für die eigenen Stecker wurden damals auf dieser Grundlage mit Wireshark mitgeschnitten, weil der Aufbau der Pakete noch nicht bekannt war.

## Rechtliches

Privates Projekt ohne Verbindung zu Aldi, INTER-UNION, Lierda oder den Entwicklern der App. Alle Namen gehören ihren Inhabern. Das Protokoll wurde durch eigene Netzwerkmitschnitte, Analyse der App und Versuche an eigenen Geräten ermittelt, damit vorhandene Geräte nutzbar bleiben. Die App selbst ist nicht enthalten. Nutzung auf eigene Gefahr.

## Lizenz

[MIT](LICENSE): frei nutzbar, auch zum Ändern und Weitergeben.
