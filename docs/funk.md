# Funksteckdosen schalten

[Zurück zur Übersicht](../README.md)

Im WLAN-Stecker steckt auch ein 433-MHz-Sender. Damit lassen sich passende Funksteckdosen über das WLAN schalten. Getestet ist die Funksteckdose **DIS-119** aus derselben Serie. Ob fremde Funksteckdosen dasselbe Funkprotokoll verstehen, ist nicht bekannt.

`<IP>` und `<MAC>` gehören immer zum **WLAN-Stecker**, der den Befehl funkt.

## Anlernen

```
python stecker.py funk <IP> <MAC> lernen
```

1. Die angezeigte **Funkadresse notieren**, zum Beispiel `A1B2C3`. Sie wird zufällig gewählt und nirgends gespeichert.
2. Lerntaste an der Funksteckdose halten, bis ihre LED blinkt.
3. Während sie blinkt, Enter drücken.

Mit `--adresse A1B2C3` wird eine vorhandene Adresse erneut angelernt.

## Schalten

```
python stecker.py funk <IP> <MAC> ein --adresse A1B2C3
python stecker.py funk <IP> <MAC> aus --adresse A1B2C3
```

Aus der App übernommen, aber noch mit keinem Gerät getestet:

```
python stecker.py funk <IP> <MAC> ein    --adresse A1B2C3 --kanal B
python stecker.py funk <IP> <MAC> dimmen --adresse A1B2C3 --wert 5
```

`--kanal` wählt den Steckplatz einer Vierfachsteckdose (A bis D), `--wert` die Helligkeit von 0 bis 15.

## Keine Rückmeldung

Funk ist hier eine Einbahnstraße. „Funkbefehl angenommen“ heißt nur, dass der WLAN-Stecker den Befehl erhalten hat. Ob die Funksteckdose geschaltet hat, erfährt er nicht.
