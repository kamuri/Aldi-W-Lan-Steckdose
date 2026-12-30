"""Aldi Easy Home WLAN-Stecker (DIS-120/124, Lierda-Modul) ohne App nutzen.

  python stecker.py anmelden            Stecker ins WLAN bringen (fragt Name + Passwort ab)
  python stecker.py suchen              Stecker im Netz finden
  python stecker.py ein <IP> <MAC>      einschalten
  python stecker.py aus <IP> <MAC>      ausschalten
  python stecker.py status <IP> <MAC>   Schaltzustand und Version anzeigen

Der Stecker enthaelt auch einen Funksender fuer passende Funksteckdosen und Dimmer:
  python stecker.py funk <IP> <MAC> lernen                          neue Adresse anlernen
  python stecker.py funk <IP> <MAC> ein --adresse A1B2C3            einschalten
  python stecker.py funk <IP> <MAC> aus --adresse A1B2C3 --kanal B  Vierfachsteckdose
  python stecker.py funk <IP> <MAC> dimmen --adresse A1B2C3 --wert 5

Nachgebaut aus der App smart2connect 1.2.8 / 2.0: Lierda "EasyJoine", nach 6 s
zusaetzlich Hi-Flying SmartLink V7 + V3, in derselben Reihenfolge wie die App.
Nur Python-Standardbibliothek.
"""
import argparse
import getpass
import hashlib
import random
import socket
import sys
import threading
import time

CONFIG_PORT = 8888   # Zielport der Anmeldepakete
RESULT_PORT = 8801   # hier meldet das Modul "WLAN-Daten erhalten" (A0 B0 + MAC + Summe)
CONTROL_PORT = 8530  # Steuerung und Suche
HF_V7_PORT = 6000    # Hi-Flying SmartLink V7 (Multicast)
HF_V3_PORT = 49999   # Hi-Flying SmartLink V3 (Broadcast)
HF_DELAY = 6         # Sekunden, wie in der App 1.2.8

TABLES = [(15, 12, 8, 2), (13, 8, 10, 1), (1, 10, 13, 0), (3, 15, 0, 6),
          (11, 8, 12, 7), (4, 3, 2, 12), (6, 11, 13, 8), (2, 1, 14, 7)]

KEY = b"0123456789abcdef"  # AES-128-CBC, Schluessel = IV, fuer alle Stecker gleich
HEADER = bytes.fromhex("c21192dd")  # Hersteller, Geraetetyp, Kennung der App

# Klartext der Befehle (ohne Zaehler und HEADER)
COMMANDS = {
    "ein": bytes.fromhex("010000ffff"),
    "aus": bytes.fromhex("01000000ff"),
    "status": bytes.fromhex("0200000000"),
    "version": b"\x62",
    "suchen": bytes.fromhex("23ffffffffffff"),
}
RF_CHANNELS = {"A": 0, "B": 1, "C": 2, "D": 3}
DIMMAX = 15


def _aes_tables():
    """S-Box berechnen statt 256 Werte abzutippen."""
    sbox, p, q = [0] * 256, 1, 1
    while True:
        p = p ^ (p << 1) & 0xFF ^ (0x1B if p & 0x80 else 0)
        for s in (1, 2, 4):
            q ^= q << s & 0xFF
        if q & 0x80:
            q ^= 0x09
        x = q
        for s in range(1, 5):
            x ^= (q << s | q >> 8 - s) & 0xFF
        sbox[p] = x ^ 0x63
        if p == 1:
            break
    sbox[0] = 0x63
    return sbox, [sbox.index(i) for i in range(256)]


SBOX, INV_SBOX = _aes_tables()


def _mul(a, b):
    result = 0
    while b:
        if b & 1:
            result ^= a
        a = a << 1 ^ (0x11B if a & 0x80 else 0)
        b >>= 1
    return result


def _round_keys(key):
    words, rcon = [list(key[i:i + 4]) for i in range(0, 16, 4)], 1
    for i in range(4, 44):
        w = words[-1]
        if i % 4 == 0:
            w = [SBOX[b] for b in w[1:] + w[:1]]
            w[0] ^= rcon
            rcon = _mul(rcon, 2)
        words.append([a ^ b for a, b in zip(words[-4], w)])
    return [sum(words[i:i + 4], []) for i in range(0, 44, 4)]


def _mix(s, factors):
    return [_mul(s[c], factors[0]) ^ _mul(s[c - c % 4 + (c + 1) % 4], factors[1])
            ^ _mul(s[c - c % 4 + (c + 2) % 4], factors[2])
            ^ _mul(s[c - c % 4 + (c + 3) % 4], factors[3]) for c in range(16)]


def _xor(a, b):
    return [x ^ y for x, y in zip(a, b)]


def _encrypt_block(block, keys):
    s = _xor(block, keys[0])
    for n in range(1, 11):
        s = [SBOX[s[(i + 4 * (i % 4)) % 16]] for i in range(16)]
        if n < 10:
            s = _mix(s, (2, 3, 1, 1))
        s = _xor(s, keys[n])
    return s


def _decrypt_block(block, keys):
    s = _xor(block, keys[10])
    for n in range(9, -1, -1):
        s = _xor([INV_SBOX[s[(i - 4 * (i % 4)) % 16]] for i in range(16)], keys[n])
        if n:
            s = _mix(s, (14, 11, 13, 9))
    return s


def encrypt(data):
    pad = 16 - len(data) % 16
    data, keys, prev, out = data + bytes([pad]) * pad, _round_keys(KEY), list(KEY), b""
    for i in range(0, len(data), 16):
        prev = _encrypt_block(_xor(data[i:i + 16], prev), keys)
        out += bytes(prev)
    return out


def decrypt(data):
    keys, prev, out = _round_keys(KEY), KEY, b""
    for i in range(0, len(data) - 15, 16):
        out += bytes(_xor(_decrypt_block(data[i:i + 16], keys), prev))
        prev = data[i:i + 16]
    return out[:-out[-1]] if out else b""


def crc8(data):
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ (0x8C if crc & 1 else 0)
    return crc


def multicast_packets(text, is_password):
    """Je Zeichen ein Paket: Inhalt steckt in Zieladresse 228.x.x.x und Paketlaenge."""
    data = text.encode() or b"\x01" * 8
    for i, byte in enumerate(data):
        index = (i & 0x3F) | (0x40 if is_password else 0)
        check = crc8(bytes([len(data), index, byte]))
        t = random.choice(TABLES)
        yield f"228.{len(data) ^ t[0]}.{index ^ t[1]}.{byte ^ t[2]}", check ^ t[3]


def broadcast_lengths(password):
    """Zweiter Weg: das Passwort steckt nur in den Laengen von Broadcast-Paketen."""
    data = password.encode() or b"\x01" * 8
    n = len(data)
    yield from [1] * 20 + [7] * 5 + [n] * 10 + [14] * 10
    for i, byte in enumerate(data):
        yield from [byte + (i % 4) * 256] * 5
        yield from [14 if i < n - 1 else 20] * 10
    yield from [(sum(data) & 0xFF) or 256] * 5


def hf_v7_data(ssid, password):
    """Laengenkopf + SSID + Passwort + fertiger WPA-Schluessel (PMK)."""
    s, p = ssid.encode(), password.encode()
    pmk = hashlib.pbkdf2_hmac("sha1", p, s, 4096, 32) if p else b""
    data = bytes([len(s), len(p), len(pmk), 0]) + s + p + pmk
    return data + b"\0" * (len(data) % 2)


def hf_v3_steps(password):
    """(Paketlaenge, Pause danach); das Passwort steckt in den Laengen."""
    yield from [(76, 0.01)] * 200
    for _ in range(5):
        yield from [(89, 0.05)] * 3
        for ch in password.encode():
            yield ch + 76, 0.05
        yield from [(86, 0)] * 2 + [(86, 0.1)]
        check = len(password) + 256 + 76
        yield from [(check, 0.05)] * 2 + [(check, 0.5)]


def frame(command, mac="ffffffffffff"):
    """command: Name aus COMMANDS oder fertige Befehlsbytes."""
    body = encrypt(b"\x00\xff\xff" + HEADER + COMMANDS.get(command, command))
    return b"\x01\x40" + bytes.fromhex(mac) + bytes([len(body)]) + body


def rf_command(address, action, channel="A", value=0):
    """Funkbefehl; die Zuordnung stammt aus der App."""
    if action == "dimmen":
        return b"\x08" + address + bytes([0, value])
    return b"\x08" + address + bytes([(0x60 if action == "ein" else 0x70) + RF_CHANNELS[channel]])


def rf_address(text):
    try:
        address = bytes.fromhex(text)
    except ValueError:
        address = b""
    if len(address) != 3:
        raise argparse.ArgumentTypeError("Funkadresse bitte als 6 Hex-Zeichen angeben, z. B. A1B2C3")
    return address


def request(sock, ip, mac, command, tries=3):
    """Befehl senden, bis der Stecker antwortet; liefert die Antwort im Klartext ab Befehlsbyte."""
    code = COMMANDS.get(command, command)[0]
    for _ in range(tries):
        sock.sendto(frame(command, mac), (ip, CONTROL_PORT))
        end = time.monotonic() + 1
        while time.monotonic() < end:
            try:
                data, (sender, _) = sock.recvfrom(2048)
            except (TimeoutError, ConnectionResetError):
                continue
            if sender != ip or len(data) < 25 or data[1] != 0x42 or data[2:8].hex() != mac:
                continue
            answer = decrypt(data[9:9 + data[8]])[7:]
            if answer and answer[0] == code:
                return answer
    return None


def clean_mac(text):
    mac = text.lower().replace(":", "").replace("-", "")
    if len(mac) != 12 or any(c not in "0123456789abcdef" for c in mac):
        raise argparse.ArgumentTypeError("MAC bitte wie 00:95:69:12:34:56 angeben")
    return mac


def nice_mac(raw):
    return ":".join(f"{b:02x}" for b in raw)


def default_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))  # sendet nichts, waehlt nur die Netzwerkkarte
        return s.getsockname()[0]


def card_ip(name):
    """IP einer Netzwerkkarte unter Linux, z. B. wlan0."""
    import fcntl
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        packed = fcntl.ioctl(s.fileno(), 0x8915, name.encode()[:15].ljust(256, b"\0"))
    return socket.inet_ntoa(packed[20:24])


CARD = None  # nur Linux: alles fest ueber diese Netzwerkkarte schicken


def udp(ip, port=0):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(ip))
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
    if CARD:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, CARD.encode() + b"\0")
    # Linux liefert Broadcasts nur an Sockets ohne feste Adresse
    s.bind(("" if port and sys.platform == "linux" else ip, port))
    s.settimeout(0.3)
    return s


def listen(sock, own_ip, stop, on_packet):
    while not stop.is_set():
        try:
            data, (ip, _) = sock.recvfrom(2048)
        except (TimeoutError, ConnectionResetError):
            continue
        except OSError:
            return
        if ip != own_ip:
            on_packet(data, ip)


def on_control(found, data, ip):
    if len(data) >= 9 and data[0] == 1 and data[2:8] != b"\xff" * 6:
        mac = nice_mac(data[2:8])
        if found.get(mac) != ip:
            found[mac] = ip
            print(f"\n*** Stecker im Netz: IP {ip}  MAC {mac}")


def on_result(data, ip):
    if len(data) >= 9 and data[:2] == b"\xa0\xb0" and sum(data[2:8]) & 0xFF == data[8]:
        print(f"\n*** Stecker {nice_mac(data[2:8])} meldet: WLAN-Daten erhalten ({ip})")


def send_config(ip, ssid, password, stop):
    with udp(ip) as s:
        def group(rounds, action):
            for _ in range(rounds):
                if stop.wait(0.5):
                    return
                action()

        def multi():
            for text, is_pw in ((password, True), (ssid, False)):
                for addr, length in multicast_packets(text, is_pw):
                    if stop.is_set():
                        return
                    for _ in range(5):
                        s.sendto(b"A" * length, (addr, CONFIG_PORT))
                    time.sleep(0.02)

        def broad():
            for length in broadcast_lengths(password):
                if stop.is_set():
                    return
                s.sendto(bytes(length), ("255.255.255.255", CONFIG_PORT))
                time.sleep(0.02)

        while not stop.is_set():
            group(3, multi)
            group(3, broad)


def send_hf_v7(ip, ssid, password, stop):
    data = hf_v7_data(ssid, password)
    if stop.wait(HF_DELAY):
        return
    with udp(ip) as s:
        while not stop.is_set():
            for _ in range(5):
                s.sendto(bytes(30), ("239.48.0.0", HF_V7_PORT))
                time.sleep(0.01)
            for i in range(len(data) // 2):
                s.sendto(bytes(30 + i), (f"239.46.{data[2 * i]}.{data[2 * i + 1]}", HF_V7_PORT))
                time.sleep(0.01)
            stop.wait(0.1)


def send_hf_v3(ip, password, stop):
    if stop.wait(HF_DELAY):
        return
    with udp(ip) as s:
        while not stop.is_set():
            for length, pause in hf_v3_steps(password):
                if stop.is_set():
                    return
                s.sendto(b"\x05" * length, ("255.255.255.255", HF_V3_PORT))
                time.sleep(pause)


def run(ip, seconds, wifi=None, known=()):
    """Sucht Stecker; mit wifi=(ssid, passwort) wird gleichzeitig angemeldet.

    Stecker aus known (schon im Netz) beenden die Anmeldung nicht."""
    found, stop = {}, threading.Event()
    control, result = udp(ip, CONTROL_PORT), udp(ip, RESULT_PORT)
    jobs = [(listen, (control, ip, stop, lambda d, a: nice_mac(d[2:8]) in known or on_control(found, d, a))),
            (listen, (result, ip, stop, on_result))]
    if wifi:
        jobs += [(send_config, (ip, *wifi, stop)),
                 (send_hf_v7, (ip, *wifi, stop)),
                 (send_hf_v3, (ip, wifi[1], stop))]
    threads = [threading.Thread(target=f, args=a, daemon=True) for f, a in jobs]
    for t in threads:
        t.start()
    end = time.monotonic() + seconds
    try:
        while time.monotonic() < end and not (wifi and found):
            control.sendto(frame("suchen"), ("255.255.255.255", CONTROL_PORT))
            print(".", end="", flush=True)
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nAbgebrochen.")
    stop.set()
    for t in threads:
        t.join(2)
    control.close()
    result.close()
    print()
    return found


def check_wifi(ssid, password):
    if not ssid or len(ssid.encode()) > 32:
        return "Der WLAN-Name muss 1 bis 32 Zeichen lang sein."
    if password and not 8 <= len(password) <= 63:
        return "Das WLAN-Passwort muss 8 bis 63 Zeichen lang sein."
    if not (ssid + password).isascii():
        return "Umlaute/Sonderzeichen ausserhalb von ASCII kann das Verfahren nicht uebertragen."
    return None


def control(parser, sock, args):
    ip, mac = args.ziel, args.mac
    if args.cmd == "funk":
        address, learn = args.adresse, args.aktion == "lernen"
        if not address:
            if not learn:
                parser.error("--adresse fehlt (wird beim Anlernen angezeigt)")
            address = random.randrange(1, 0xFFFFFF).to_bytes(3, "big")
        if not 0 <= args.wert <= DIMMAX:
            parser.error("--wert muss zwischen 0 und 15 liegen")
        if learn:
            print(f"Funkadresse: {address.hex().upper()}  (bitte notieren)")
            input("Lerntaste an der Funksteckdose druecken, dann Enter: ")
        command = rf_command(address, "ein" if learn else args.aktion, args.kanal, args.wert)
        for _ in range(2 if learn else 1):  # die App sendet beim Anlernen zweimal
            answer = request(sock, ip, mac, command)
        if answer is None:
            print("Der Stecker antwortet nicht.")
            return 1
        print("Der Stecker hat den Funkbefehl angenommen. "
              "Ob die Funksteckdose reagiert hat, kann er nicht melden.")
        return 0
    answer = request(sock, ip, mac, args.cmd)
    if answer is None:
        print("Der Stecker antwortet nicht.")
        return 1
    # 0xff = ein, 0 = aus, 0x40 = aus nach Stromunterbrechung
    print("Stecker ist", {0xFF: "EIN", 0: "AUS", 0x40: "AUS (nach Stromunterbrechung)"}.get(answer[3], "unbekannt"))
    if args.cmd == "status":
        version = request(sock, ip, mac, "version")
        if version:
            hardware, rest = version[2:2 + version[1]], version[2 + version[1]:]
            print(f"Version: {hardware.decode('ascii', 'replace')} / "
                  f"{rest[1:1 + rest[0]].decode('ascii', 'replace')}")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ip", help="eigene IP der zu nutzenden Netzwerkkarte (sonst automatisch)")
    p.add_argument("--karte", help="nur Linux: Name der Netzwerkkarte, z. B. wlan0")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("anmelden")
    a.add_argument("--sekunden", type=int, default=120)
    a.add_argument("--wlan", help="WLAN-Name (sonst wird gefragt)")
    a.add_argument("--passwort-datei", help="Datei mit dem WLAN-Passwort (sonst wird gefragt)")
    b = sub.add_parser("suchen")
    b.add_argument("--sekunden", type=int, default=8)
    for name in ("ein", "aus", "status", "funk"):
        c = sub.add_parser(name)
        c.add_argument("ziel", help="IP des Steckers")
        c.add_argument("mac", type=clean_mac)
        if name == "funk":
            c.add_argument("aktion", choices=("lernen", "ein", "aus", "dimmen"))
            c.add_argument("--adresse", type=rf_address, help="Funkadresse, 6 Hex-Zeichen")
            c.add_argument("--kanal", choices=list(RF_CHANNELS), default="A",
                           help="Steckplatz einer Vierfachsteckdose")
            c.add_argument("--wert", type=int, default=0, help="Dimmwert, 0 bis 15")
    args = p.parse_args()
    if args.karte:
        global CARD
        if sys.platform != "linux":
            p.error("--karte gibt es nur unter Linux, sonst --ip benutzen")
        try:
            args.ip = card_ip(args.karte)
        except OSError:
            p.error(f"{args.karte} hat keine IP-Adresse (nicht verbunden?)")
        CARD = args.karte
    ip = args.ip or default_ip()

    if args.cmd in ("ein", "aus", "status", "funk"):
        with udp(ip, CONTROL_PORT) as s:
            return control(p, s, args)

    print(f"Netzwerkkarte: {ip}")
    if args.cmd == "suchen":
        found = run(ip, args.sekunden)
    else:
        ssid = args.wlan or input("WLAN-Name (2,4 GHz): ")
        if args.passwort_datei:
            with open(args.passwort_datei, encoding="utf-8") as f:
                password = f.read().rstrip("\r\n")
        else:
            password = getpass.getpass("WLAN-Passwort (bleibt unsichtbar): ")
        error = check_wifi(ssid, password)
        if error:
            print(error)
            return 2
        print("Pruefe, welche Stecker schon im Netz sind ...")
        known = run(ip, 4)
        if known:
            print("Diese sind schon angemeldet und werden ignoriert.")
        input("Stecker-Taste halten, bis die LED schnell blinkt. Dann Enter druecken: ")
        found = run(ip, args.sekunden, (ssid, password), known)
    if not found:
        print("Kein Stecker gefunden.")
        return 1
    for mac, addr in found.items():
        print(f"Einschalten:  python stecker.py ein {addr} {mac}")
        print(f"Ausschalten:  python stecker.py aus {addr} {mac}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
