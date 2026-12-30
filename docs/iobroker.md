# ioBroker einrichten

[Zurück zur Übersicht](../README.md)

`iobroker-aldi-stecker.js` läuft im JavaScript-Adapter und bietet:

- Schalten mit Bestätigung und bis zu vier Versuchen
- echten Zustand, auch wenn der Stecker woanders geschaltet wurde
- Anzeige, ob der Stecker erreichbar ist
- Erkennung über die MAC-Adresse, eine feste IP ist nicht nötig

## Einrichten

1. Für jeden Stecker einen Datenpunkt anlegen: Typ Boolean, lesbar und schreibbar. Die MAC steht klein und ohne Doppelpunkte im Namen:

   ```
   0_userdata.0.Aldi_Steckdose_009569123456.On
   ```

2. Im JavaScript-Adapter ein neues Skript vom Typ JavaScript anlegen und den Inhalt der Datei einfügen.
3. Oben im Skript die eigenen MAC-Adressen eintragen:

   ```js
   const MACS = ['009569123456', '009569abcdef'];
   ```

4. Skript starten. Den Datenpunkt `Erreichbar` legt es selbst an.

Geschaltet wird, indem `On` ohne Bestätigung (`ack=false`) gesetzt wird. So machen es zum Beispiel VIS und Blockly mit „steuere“. Beim Skriptstart wird nichts geschaltet.

## Hinweise

- ioBroker und die Stecker müssen im selben Netz sein, weil die Suche per Broadcast läuft.
- Das Skript belegt den UDP-Port 8530.
- Funksteckdosen sind im Skript nicht enthalten.
