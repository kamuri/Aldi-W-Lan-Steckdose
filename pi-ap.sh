#!/bin/bash
# Macht den Raspberry Pi zum Access Point mit dem ALTEN WLAN-Namen der Stecker.
# Nur wlan0; eth0, Pi-hole und ioBroker bleiben unveraendert. Beenden mit Strg+C.
# Aufruf:  bash pi-ap.sh <WLAN-Name>
set -u
export PATH="$PATH:/usr/sbin:/sbin"

WLAN="${1:-${WLAN:-}}"
PWTEMP=""
[ -n "$WLAN" ] || { echo "Aufruf: bash pi-ap.sh <WLAN-Name>"; exit 1; }
if [ -z "${PWDATEI:-}" ]; then
    # Passwort liegt nur waehrend des Laufs im Arbeitsspeicher
    PWDATEI="$(mktemp /dev/shm/stecker.XXXXXX)"
    PWTEMP="$PWDATEI"
    trap 'rm -f "$PWTEMP"' EXIT
    IFS= read -rsp "Passwort fuer '$WLAN' (bleibt unsichtbar): " P; echo
    printf '%s' "$P" > "$PWDATEI"; unset P
fi
FREQ="${FREQ:-2437}"      # Kanal 6
DAUER="${DAUER:-0}"       # Sekunden, 0 = bis Strg+C
KARTE=wlan0
IP=192.168.77.1
HIER="$(cd "$(dirname "$0")" && pwd)"
CONF=/run/stecker-ap.conf
PID=/run/stecker-ap.pid
LOG=/run/stecker-ap.log
DPID=/run/stecker-dhcp.pid

[ -s "$PWDATEI" ] || { echo "Passwortdatei fehlt oder ist leer: $PWDATEI"; exit 1; }
sudo -n true || { echo "sudo ohne Passwort wird benoetigt."; exit 1; }
if [ "$(cat /sys/class/net/$KARTE/operstate)" = up ]; then
    echo "$KARTE ist schon in Benutzung, ich aendere nichts."; exit 1
fi
if [ "$(sysctl -n net.ipv4.ip_forward)" != 0 ]; then
    echo "Hinweis: Der Pi leitet Pakete weiter, das AP-Netz ist nicht abgeschottet."
fi

ARP_I=$(sysctl -n net.ipv4.conf.$KARTE.arp_ignore)
ARP_A=$(sysctl -n net.ipv4.conf.$KARTE.arp_announce)

aufraeumen() {
    trap - EXIT INT TERM HUP
    echo; echo "Access Point wird beendet ..."
    for p in "$DPID" "$PID"; do
        [ -f "$p" ] && sudo kill "$(cat "$p")" 2>/dev/null
    done
    sleep 1
    sudo ip addr del "$IP/24" dev "$KARTE" 2>/dev/null
    sudo ip link set "$KARTE" down
    sudo sysctl -qw net.ipv4.conf.$KARTE.arp_ignore="$ARP_I" net.ipv4.conf.$KARTE.arp_announce="$ARP_A"
    sudo rfkill block wlan
    sudo rm -f "$CONF" "$PID" "$LOG" "$DPID"
    [ -n "$PWTEMP" ] && rm -f "$PWTEMP"
}
trap aufraeumen EXIT
trap 'exit 130' INT TERM HUP

sudo sysctl -qw net.ipv4.conf.$KARTE.arp_ignore=1 net.ipv4.conf.$KARTE.arp_announce=2

# Konfiguration nur im Arbeitsspeicher und nur fuer root lesbar
WLAN="$WLAN" PWDATEI="$PWDATEI" FREQ="$FREQ" python3 - <<'PY' | sudo sh -c "umask 077; cat > $CONF"
import hashlib, os, sys
ssid = os.environ["WLAN"].encode()
with open(os.environ["PWDATEI"], encoding="utf-8") as f:
    pw = f.read().rstrip("\r\n").encode()
if not 8 <= len(pw) <= 63 or not 1 <= len(ssid) <= 32:
    sys.exit("WLAN-Name (1-32) oder Passwort (8-63 Zeichen) hat eine ungueltige Laenge.")
psk = hashlib.pbkdf2_hmac("sha1", pw, ssid, 4096, 32).hex()
print("country=DE\nap_scan=2\nnetwork={\n ssid=%s\n psk=%s\n mode=2\n frequency=%s" % (ssid.hex(), psk, os.environ["FREQ"]))
print(" key_mgmt=WPA-PSK\n proto=RSN\n pairwise=CCMP\n group=CCMP\n}")
PY
sudo test -s "$CONF" || exit 1

sudo rfkill unblock wlan
sudo ip link set "$KARTE" up
sudo wpa_supplicant -B -i "$KARTE" -c "$CONF" -P "$PID" -f "$LOG" >/dev/null || { echo "Access Point startet nicht."; exit 1; }
for _ in $(seq 15); do
    sudo grep -q "AP-ENABLED" "$LOG" && break
    sleep 1
done
if ! sudo grep -q "AP-ENABLED" "$LOG"; then
    echo "Access Point startet nicht:"; sudo tail -5 "$LOG"; exit 1
fi
sudo ip addr add "$IP/24" dev "$KARTE"
sudo sh -c "echo \$\$ > $DPID; exec python3 '$HIER/mini_dhcp.py' $KARTE $IP >> $LOG 2>&1" &

echo "Access Point '$WLAN' laeuft (Kanal $(( (FREQ - 2407) / 5 )))."
echo "Stecker jetzt kurz aus- und wieder einstecken, Taste NICHT halten. Beenden mit Strg+C."

ZEILE=0
START=$SECONDS
while [ "$DAUER" = 0 ] || [ $((SECONDS - START)) -lt "$DAUER" ]; do
    NEU=$(sudo tail -n +$((ZEILE + 1)) "$LOG")
    [ -n "$NEU" ] && ZEILE=$((ZEILE + $(printf '%s\n' "$NEU" | wc -l)))
    while read -r z; do
        case "$z" in
            *AP-STA-CONNECTED*)    echo "$(date +%T)  verbunden:   ${z##*CONNECTED }" ;;
            *AP-STA-DISCONNECTED*) echo "$(date +%T)  getrennt:    ${z##*DISCONNECTED }" ;;
            *PSK-MISMATCH*)        echo "$(date +%T)  FALSCHES PASSWORT bei ${z##*MISMATCH }" ;;
            *Traceback*|*Error*)   echo "Fehler: $z" ;;
            *IP-VERGEBEN*)
                set -- $z
                echo "$(date +%T)  Adresse:     $2  fuer $3"
                case "$3" in 00:95:69:*)
                    echo "*** Das ist ein Stecker! Ich frage ihn ab ..."
                    sleep 3
                    python3 "$HIER/stecker.py" --karte "$KARTE" suchen --sekunden 6
                    echo "Schalten (2. Fenster auf dem Pi):  python3 $HIER/stecker.py --karte $KARTE ein $2 $3" ;;
                esac ;;
        esac
    done <<< "$NEU"
    sleep 1
done
