# Aldi "Easy Home" WLAN-Stecker (smart2connect) ohne App nutzen

*Control the discontinued smart2connect Wi-Fi plugs locally, without app or cloud: join them to Wi-Fi, switch them and use the built-in RF transmitter. Documentation is in German.*

Die App **smart2connect** ist nicht mehr im Apple App Store. Mit diesen Skripten lassen sich die Stecker trotzdem ins WLAN bringen und schalten, rein lokal und ohne Cloud.

Getestet mit zwei Steckern **DIS-124** (INTER-UNION, 2016, Version 5.00 / 5.94). Benoetigt wird nur Python 3.10 oder neuer, keine Zusatzpakete.

## Schalten

```
python stecker.py suchen
python stecker.py ein    192.168.1.50 00:95:69:12:34:56
python stecker.py aus    192.168.1.50 00:95:69:12:34:56
python stecker.py status 192.168.1.50 00:95:69:12:34:56
```

## Ins WLAN bringen

Der Stecker kann nur 2,4 GHz. Am zuverlaessigsten klappt es von einem Geraet, das selbst **per WLAN** im Zielnetz haengt:

```
python stecker.py anmelden --wlan MeinWLAN
```

Taste am Stecker etwa 10 Sekunden halten, bis die LED schnell blinkt, dann Enter.

Von einem PC am Netzwerkkabel aus hat es im Test nicht funktioniert. Ueber einen Raspberry Pi (wpa_supplicant, dhcpcd, sudo ohne Passwort) ging es; seine Kabelverbindung bleibt dabei unveraendert:

```
bash pi-anmelden.sh MeinWLAN
```

Kennt der Stecker noch ein altes WLAN, kann der Pi es mit `bash pi-ap.sh AltesWLAN` nachbilden (abgeschottet, ohne Internet). Der Access Point startet im Test, ein Stecker hat sich damit aber noch nicht verbunden.

| LED | Bedeutung (beobachtet) |
|---|---|
| blau | mit dem WLAN verbunden |
| schnelles Blinken | Anmeldemodus |
| langsam rot | kein WLAN |

## Funk

Der Stecker hat einen Funksender fuer passende Funksteckdosen und Dimmer:

```
python stecker.py funk <IP> <MAC> lernen
python stecker.py funk <IP> <MAC> ein    --adresse A1B2C3
python stecker.py funk <IP> <MAC> aus    --adresse A1B2C3 --kanal B
python stecker.py funk <IP> <MAC> dimmen --adresse A1B2C3 --wert 5
```

Beim Anlernen zeigt das Programm eine Funkadresse an, die man sich notieren muss. Enter erst druecken, waehrend die Funksteckdose im Lernmodus ist.

**Getestet:** Anlernen, Ein und Aus mit der Funksteckdose **DIS-119** (Easy Home, 433,92 MHz). Dimmen und die Kanaele B bis D sind aus der App uebernommen, aber nicht mit einem Geraet getestet. Der Stecker bestaetigt nur, dass er den Funkbefehl angenommen hat (`08 00`). Ob die Funksteckdose geschaltet hat, erfaehrt er nicht.

## ioBroker

`iobroker-aldi-stecker.js` in den JavaScript-Adapter kopieren und `MACS` anpassen. Das Skript findet die Stecker ueber die MAC-Adresse, prueft jeden Schaltbefehl und meldet Zustand und Erreichbarkeit zurueck.

## Protokoll

UDP-Port 8530; der Stecker antwortet immer an Port 8530.

```
01 40 <MAC, 6 Byte> <Laenge> <AES-128-CBC>     Befehl
01 42 <MAC, 6 Byte> <Laenge> <AES-128-CBC>     Antwort
```

Schluessel und IV sind bei allen Steckern `0123456789abcdef`, Auffuellung PKCS7. Klartext: `00 <Zaehler, 2 Byte> C2 11 92 DD <Befehl> <Daten>`.

| Befehl | Daten | Bedeutung | getestet |
|---|---|---|---|
| `01` | `00 00 FF FF` / `00 00 00 FF` | ein / aus | ja |
| `02` | `00 00 00 00` | Zustand: `FF` ein, `00` aus, `40` aus nach Stromunterbrechung | ja |
| `04` | `00 00` | Zeitschaltuhr lesen, 11 Plaetze zu 8 Byte | ja |
| `06` | | Meldung des Steckers nach dem Schalten | ja |
| `08` | `<Adresse, 3 Byte> <Code>` | Funk: `60`-`63` ein, `70`-`73` aus (Kanal A-D), `00 <0-15>` dimmen | Ein/Aus Kanal A |
| `0A` | | Anwesenheitsschutz lesen | ja |
| `23` | `<MAC oder FF...>` | Suche | ja |
| `62` | | Version | ja |

Die Anmeldung nutzt Lierda "EasyJoine" (Multicast 228.x.x.x, Port 8888) und Hi-Flying SmartLink V7/V3. Einzelheiten stehen in `stecker.py`.

## Sicherheit

Der Schluessel ist oeffentlich bekannt und bei allen Geraeten gleich. **Jeder im selben Netz kann die Stecker schalten.** Deshalb nichts Gefaehrliches wie Heizgeraete anschliessen und die Stecker nicht aus dem Internet erreichbar machen. Beim Anmelden wird das WLAN-Passwort praktisch ungeschuetzt gefunkt, das ist Teil des Verfahrens.

Kein offizielles Projekt von Aldi, INTER-UNION oder Lierda. Nutzung auf eigene Gefahr.

## Lizenz

[MIT](LICENSE): frei nutzbar, auch zum Aendern und Weitergeben.
