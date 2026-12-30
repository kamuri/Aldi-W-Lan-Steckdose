"""Winziger DHCP-Server nur fuer den Stecker-Access-Point auf dem Pi.

Aufruf (root):  python3 mini_dhcp.py wlan0 192.168.77.1
Verteilt .10 bis .99. Absichtlich ohne Gateway und DNS: Geraete bleiben im AP-Netz.
"""
import socket
import struct
import sys

MAGIC = b"\x63\x82\x53\x63"
DISCOVER, OFFER, REQUEST, ACK, NAK = 1, 2, 3, 5, 6
LEASE = 86400


def parse_options(data):
    options, i = {}, 0
    while i < len(data) and data[i] != 255:
        if data[i] == 0:
            i += 1
            continue
        if i + 1 >= len(data):
            break
        length = data[i + 1]
        options[data[i]] = data[i + 2:i + 2 + length]
        i += 2 + length
    return options


def lease_for(mac, server, leases):
    if mac not in leases:
        used = set(leases.values())
        base = server.rsplit(".", 1)[0]
        leases[mac] = next(a for a in (f"{base}.{n}" for n in range(10, 100)) if a not in used)
    return leases[mac]


def answer(packet, server, leases):
    """Gibt (Antwortpaket, MAC, IP, Typ) zurueck oder None."""
    if len(packet) < 240 or packet[0] != 1 or packet[2] != 6 or packet[236:240] != MAGIC:
        return None
    options = parse_options(packet[240:])
    kind = (options.get(53) or b"\0")[0]
    if kind not in (DISCOVER, REQUEST):
        return None
    me = socket.inet_aton(server)
    if options.get(54, me) != me:
        return None
    mac = packet[28:34]
    try:
        ip = lease_for(mac, server, leases)
    except StopIteration:
        return None
    reply = OFFER
    if kind == REQUEST:
        wanted = options.get(50) or packet[12:16]
        reply = ACK if wanted == socket.inet_aton(ip) else NAK
    given = b"\0" * 4 if reply == NAK else socket.inet_aton(ip)
    head = struct.pack("!BBBB", 2, 1, 6, 0) + packet[4:8] + b"\0\0" + packet[10:12]
    head += b"\0" * 4 + given + me + packet[24:28] + packet[28:44] + b"\0" * 192 + MAGIC
    opts = bytes([53, 1, reply, 54, 4]) + me
    if reply != NAK:
        opts += bytes([51, 4]) + struct.pack("!I", LEASE)
        opts += bytes([1, 4, 255, 255, 255, 0, 28, 4]) + me[:3] + b"\xff"
    return (head + opts + b"\xff").ljust(300, b"\0"), mac, ip, reply


def main():
    card, server = sys.argv[1:3]
    leases = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, card.encode() + b"\0")
        s.bind(("", 67))
        while True:
            packet, _ = s.recvfrom(2048)
            result = answer(packet, server, leases)
            if result:
                data, mac, ip, reply = result
                s.sendto(data, ("255.255.255.255", 68))
                if reply == ACK:
                    print("IP-VERGEBEN", ip, ":".join(f"{b:02x}" for b in mac), flush=True)


if __name__ == "__main__":
    main()
