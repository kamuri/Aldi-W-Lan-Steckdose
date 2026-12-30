# Fehlersuche

[Zurück zur Übersicht](../README.md)

## LED am WLAN-Stecker

Beobachtet am DIS-124, eine offizielle Beschreibung liegt nicht vor.

| LED | Bedeutung |
|---|---|
| blau | mit dem WLAN verbunden |
| schnelles Blinken | Anmeldemodus |
| langsames rotes Blinken | kein WLAN |

## Der Stecker wird nicht gefunden

- **LED blau:** Er ist verbunden, aber vielleicht in einem anderen Netz. Der Rechner muss im selben Netz sein, denn Gastnetze und getrennte IoT-Netze lassen die Suche nicht durch.
- **MAC suchen:** In der Geräteliste des Routers nach einer Adresse schauen, die mit `00:95:69` beginnt.
- **Firewall:** Die Antwort kommt immer an UDP-Port 8530. Eingehende Pakete auf diesem Port müssen erlaubt sein.
- **Mehrere Netzwerkkarten:** Die richtige mit `--ip` angeben, unter Linux auch mit `--karte`. Beides steht vor dem Befehl:

  ```
  python stecker.py --ip 192.168.1.20 suchen
  ```

- **LED blinkt langsam rot:** Er hat kein WLAN, siehe [Stecker in ein WLAN bringen](anmelden.md).

## Der Stecker reagiert nicht mehr

Oft hat der Router ihm eine andere IP gegeben. `python stecker.py suchen` zeigt die aktuelle. Eine feste Zuweisung im Router verhindert das.

## Die Anmeldung klappt nicht

- Vom PC am Kabel aus hat es im Test nicht funktioniert, besser ein Gerät im WLAN nehmen.
- Das Zielnetz muss 2,4 GHz anbieten.
- Der Anmeldemodus läuft nach einiger Zeit ab. Hört das schnelle Blinken auf, Taste erneut halten. Das Programm sendet weiter.
- Den Stecker nah an den Sender oder Access Point stecken.
- Bricht das Pi-Skript mit „Cannot assign requested address“ ab, war das WLAN kurz weg. Einfach noch einmal starten.

## Nach einem Stromausfall ist der Stecker aus

Das ist normal, er schaltet sich nicht von selbst wieder ein. Für Geräte, die immer laufen müssen, etwa einen Kühlschrank, ist er deshalb nicht geeignet.

## Die Funksteckdose reagiert nicht

- Enter erst drücken, während sie im Lernmodus ist.
- Mit derselben Adresse erneut anlernen: `lernen --adresse A1B2C3`
- Abstand zum WLAN-Stecker verringern.
