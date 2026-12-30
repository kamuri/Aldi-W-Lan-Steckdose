# Stecker in ein WLAN bringen

[Zurück zur Übersicht](../README.md)

Der Stecker kann nur **2,4 GHz** und WPA/WPA2. WLAN-Name und Passwort dürfen keine Umlaute enthalten.

> **Vorsicht:** Leuchtet der Stecker blau, ist er schon verbunden. Dann die Taste nicht lange drücken, denn dabei kann er seine WLAN-Daten verlieren.

## Welches Gerät eignet sich?

Der Stecker hört die Anmeldung per Funk mit. Der sendende Rechner sollte deshalb **selbst per WLAN** im Zielnetz sein, so wie früher das Handy.

| Weg | Erfahrung |
|---|---|
| Raspberry Pi über sein WLAN | hat funktioniert |
| Laptop im WLAN | sollte ebenso gehen, nicht getestet |
| PC am Netzwerkkabel | hat im Test nicht funktioniert |

## Mit einem Rechner im WLAN

```
python stecker.py anmelden --wlan MeinWLAN
```

1. WLAN-Passwort eingeben, es bleibt unsichtbar.
2. Warten, bis das Programm nach der Taste fragt.
3. Taste am Stecker etwa 10 Sekunden halten, bis die LED **schnell** blinkt.
4. Sofort Enter drücken und bis zu 2 Minuten warten.

Bei Erfolg meldet der Stecker „WLAN-Daten erhalten“ und erscheint kurz danach mit seiner IP. Stecker, die schon im Netz sind, werden dabei ignoriert.

## Mit einem Raspberry Pi

Praktisch, wenn der Pi am Kabel hängt und sein WLAN frei ist. Das Skript schaltet das WLAN nur für die Anmeldung ein und danach wieder aus. Die Kabelverbindung bleibt unverändert.

Voraussetzungen: `wpa_supplicant`, `dhcpcd`, `iw`, `rfkill`, Python 3 und `sudo` ohne Passwortabfrage. Mit NetworkManager ist es nicht getestet. Getestet auf einem Raspberry Pi 4 mit Debian 13.

```
bash pi-anmelden.sh MeinWLAN
```

Danach weiter wie oben. `stecker.py` muss im selben Ordner liegen.

## Altes WLAN nachbilden

Kennt der Stecker noch ein WLAN, das es nicht mehr gibt, kann der Pi es unter altem Namen und Passwort bereitstellen:

```
bash pi-ap.sh AltesWLAN
```

Das Netz ist abgeschottet und hat keinen Internetzugang. Mit Strg+C wird es beendet. Der Access Point selbst ist getestet, ein Stecker hat sich damit aber noch nicht verbunden.

| Variable | Bedeutung | Vorgabe |
|---|---|---|
| `DAUER` | Laufzeit in Sekunden, 0 = bis Strg+C | 0 |
| `FREQ` | Frequenz in MHz | 2437 (Kanal 6) |
| `PWDATEI` | Passwort aus einer Datei lesen | wird abgefragt |
