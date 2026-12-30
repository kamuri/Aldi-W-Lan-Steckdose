# Protokoll

[Zurück zur Übersicht](../README.md)

Ausgangspunkt waren die Schaltbefehle, die Heiko 2016 auf [mikrocontroller.net](https://www.mikrocontroller.net/topic/406749) veröffentlicht hat. Darauf folgten eigene Mitschnitte mit Wireshark. Der Aufbau der Pakete und die übrigen Befehle wurden später aus den App-Versionen 1.2.8 und 2.0 und durch Versuche an eigenen Geräten ermittelt. Alle Werte sind hexadezimal, sofern nicht anders angegeben. „Aus der App“ heißt: im App-Code gefunden, aber nicht an einem Gerät geprüft.

## Steuerung

UDP, Port 8530. Der Stecker antwortet **immer an Port 8530**, also muss auch der eigene Absenderport 8530 sein.

```
01 40 <MAC, 6 Byte> <Länge> <verschlüsselter Inhalt>     Befehl oder Meldung
01 42 <MAC, 6 Byte> <Länge> <verschlüsselter Inhalt>     Antwort
```

Mit der MAC `FF FF FF FF FF FF` antwortet jeder Stecker.

**Verschlüsselung:** AES-128-CBC mit PKCS7. Schlüssel und IV sind bei allen Geräten der Text `0123456789abcdef`.

**Inhalt im Klartext:**

```
00 <Zähler, 2 Byte> C2 11 92 DD <Befehl> <Daten>
```

`C2` ist der Hersteller, `11` der Gerätetyp, `92 DD` eine feste Kennung. Der Zähler darf beliebig sein.

### Befehle

| Befehl | Daten | Bedeutung | geprüft |
|---|---|---|---|
| `01` | `00 00 FF FF` | einschalten | ja |
| `01` | `00 00 00 FF` | ausschalten | ja |
| `02` | `00 00 00 00` | Zustand lesen | ja |
| `04` | `00 00` | Zeitschaltuhr lesen | ja |
| `06` | wie bei `01` | Meldung des Steckers nach dem Schalten | ja |
| `08` | `<Adresse, 3 Byte> <Code>` | Funkbefehl senden | teilweise |
| `0A` | | Anwesenheitsschutz lesen | ja |
| `23` | `<MAC>` oder `FF` x 6 | Suche, die Antwort enthält die IP | ja |
| `62` | | Version lesen | ja |

Die Antwort beginnt mit demselben Befehl. Bei `01`, `02` und `06` steht der Zustand im dritten Datenbyte:

| Wert | Zustand |
|---|---|
| `FF` | ein |
| `00` | aus |
| `40` | aus, seit der letzten Stromunterbrechung nicht geschaltet |

### Funk

Der Stecker bestätigt mit `08 00`, dass er den Befehl angenommen hat.

| Code | Bedeutung | geprüft |
|---|---|---|
| `60` / `70` | ein / aus, Kanal A | ja, mit DIS-119 |
| `61` bis `63` / `71` bis `73` | ein / aus, Kanal B bis D | aus der App |
| `00 <00 bis 0F>` | dimmen | aus der App |

Zum Anlernen wählt die App eine zufällige Adresse und sendet zweimal `60`, während der Empfänger im Lernmodus ist.

### Zeitschaltuhr

Die Antwort auf `04 00 00` ist `04 00`, gefolgt von 11 Einträgen zu 8 Byte. Plätze 1 bis 10 sind Schaltzeiten, Platz 11 ist der Countdown. Geprüft ist nur das Lesen leerer Plätze, der Aufbau stammt aus der App:

```
<Platz> <Tage> <Stunde> <Minute> 00 00 <Aktion> FF
```

- **Tage:** Bit 7 = aktiv, Bits 0 bis 6 = Wochentage
- **Stunde, Minute:** `FF FF` = Platz ist leer
- **Aktion:** `FF` = ein, `00` = aus

## Anmeldung

Alle Verfahren laufen ohne Verbindung zum Stecker. Er hört den Funkverkehr mit und liest die Daten aus Zieladressen und Paketlängen. Die App 1.2.8 startet mit EasyJoine und sendet nach 6 Sekunden zusätzlich die beiden anderen. `stecker.py` macht es genauso. Welches Verfahren im Test den Erfolg brachte, ist nicht getrennt untersucht.

### Lierda EasyJoine

Port 8888. Jedes Zeichen von Passwort und WLAN-Name wird ein Multicast-Paket:

```
Adresse:  228.(n ^ t0).(i ^ t1).(z ^ t2)
Länge:    CRC8(n, i, z) ^ t3
```

`n` ist die Textlänge, `i` die Position (beim Passwort zusätzlich `40`), `z` das Zeichen. `t0` bis `t3` kommen aus einer von acht festen Tabellen, siehe `TABLES` in `stecker.py`. Die Prüfsumme ist CRC-8/MAXIM. Zusätzlich wird das Passwort in den Längen von Broadcast-Paketen gesendet.

Hat der Stecker alles empfangen und ist im WLAN, meldet er sich per UDP an Port 8801:

```
A0 B0 <MAC, 6 Byte> <Summe der MAC-Bytes, unteres Byte>
```

### Hi-Flying SmartLink

- **V7:** Multicast an `239.46.x.y`, Port 6000 (dezimal). Zwei Datenbyte je Adresse, die Position steckt in der Paketlänge.
- **V3:** Broadcast an Port 49999 (dezimal), das Passwort steckt in den Paketlängen.
