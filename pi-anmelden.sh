#!/bin/bash
# Meldet einen Aldi-WLAN-Stecker vom Raspberry Pi aus an.
# Schaltet dafuer wlan0 kurz ein (nur 2,4 GHz) und danach wieder aus.
# eth0 und Pi-hole bleiben unveraendert. Aufruf:
#   bash pi-anmelden.sh <WLAN-Name>
set -u
export PATH="$PATH:/usr/sbin:/sbin"

WLAN="${1:-${WLAN:-}}"
PWTEMP=""
[ -n "$WLAN" ] || { echo "Aufruf: bash pi-anmelden.sh <WLAN-Name>"; exit 1; }
if [ -z "${PWDATEI:-}" ]; then
    # Passwort liegt nur waehrend des Laufs im Arbeitsspeicher
    PWDATEI="$(mktemp /dev/shm/stecker.XXXXXX)"
    PWTEMP="$PWDATEI"
    trap 'rm -f "$PWTEMP"' EXIT
    IFS= read -rsp "Passwort fuer '$WLAN' (bleibt unsichtbar): " P; echo
    printf '%s' "$P" > "$PWDATEI"; unset P
fi
KARTE=wlan0
HIER="$(cd "$(dirname "$0")" && pwd)"
CONF=/run/stecker-wpa.conf
PID=/run/stecker-wpa.pid

[ -s "$PWDATEI" ] || { echo "Passwortdatei fehlt oder ist leer: $PWDATEI"; exit 1; }
sudo -n true || { echo "sudo ohne Passwort wird benoetigt."; exit 1; }
if [ "$(cat /sys/class/net/$KARTE/operstate)" = up ]; then
    echo "$KARTE ist schon in Benutzung, ich aendere nichts."; exit 1
fi

ARP_I=$(sysctl -n net.ipv4.conf.$KARTE.arp_ignore)
ARP_A=$(sysctl -n net.ipv4.conf.$KARTE.arp_announce)

aufraeumen() {
    trap - EXIT INT TERM HUP
    echo "WLAN am Pi wird wieder ausgeschaltet ..."
    [ -f "$PID" ] && sudo kill "$(cat "$PID")" 2>/dev/null
    sleep 1
    sudo ip link set "$KARTE" down
    sudo sysctl -qw net.ipv4.conf.$KARTE.arp_ignore="$ARP_I" net.ipv4.conf.$KARTE.arp_announce="$ARP_A"
    sudo rfkill block wlan
    sudo rm -f "$CONF" "$PID"
    [ -n "$PWTEMP" ] && rm -f "$PWTEMP"
}
trap aufraeumen EXIT
trap 'exit 130' INT TERM HUP

# Der Pi soll seine LAN-Adresse nicht ueber WLAN bekannt geben (sonst stockt Pi-hole)
sudo sysctl -qw net.ipv4.conf.$KARTE.arp_ignore=1 net.ipv4.conf.$KARTE.arp_announce=2

# Konfiguration nur im Arbeitsspeicher und nur fuer root lesbar
WLAN="$WLAN" PWDATEI="$PWDATEI" python3 - <<'PY' | sudo sh -c "umask 077; cat > $CONF"
import hashlib, os
ssid = os.environ["WLAN"].encode()
with open(os.environ["PWDATEI"], encoding="utf-8") as f:
    pw = f.read().rstrip("\r\n").encode()
psk = hashlib.pbkdf2_hmac("sha1", pw, ssid, 4096, 32).hex()
print("country=DE\nnetwork={\n ssid=%s\n psk=%s\n key_mgmt=WPA-PSK" % (ssid.hex(), psk))
print(" freq_list=" + " ".join(str(2407 + 5 * k) for k in range(1, 14)) + "\n}")
PY

sudo rfkill unblock wlan
sudo ip link set "$KARTE" up
sudo wpa_supplicant -B -q -i "$KARTE" -c "$CONF" -P "$PID" >/dev/null || { echo "wpa_supplicant startet nicht."; exit 1; }

echo -n "Verbinde mit '$WLAN' auf 2,4 GHz "
IP=""
for _ in $(seq "${WARTEN:-40}"); do
    IP=$(ip -4 -o addr show "$KARTE" scope global | awk '{split($4,a,"/"); if (a[1] !~ /^169\.254/) print a[1]}' | head -1)
    [ -n "$IP" ] && break
    echo -n .; sleep 1
done
echo
if [ -z "$IP" ]; then
    echo "Keine Verbindung. Status:"
    iw dev "$KARTE" link | head -3
    echo "Bitte WLAN-Namen und Passwortdatei pruefen."
    exit 1
fi
if ip -4 -o addr show | grep -v " $KARTE " | grep -q " $IP/"; then
    echo "Der Router hat dem WLAN dieselbe Adresse wie dem Kabel gegeben ($IP). Abbruch."; exit 1
fi
echo "Verbunden mit IP $IP"
iw dev "$KARTE" link | grep -E "Connected|freq|signal"

python3 "$HIER/stecker.py" --karte "$KARTE" anmelden --wlan "$WLAN" --passwort-datei "$PWDATEI"
