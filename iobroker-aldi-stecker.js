// Aldi Easy Home WLAN-Stecker (DIS-124) ohne App schalten.
// Findet die Stecker ueber ihre MAC-Adresse, die IP darf sich also aendern.
// Einrichtung: MACS unten anpassen und je Stecker den Datenpunkt BASIS + <mac> + '.On'
// (Boolean, schreibbar) anlegen. '.Erreichbar' legt das Skript selbst an.
const dgram = require('dgram');
const crypto = require('crypto');

const PORT = 8530;
const BASIS = '0_userdata.0.Aldi_Steckdose_';
const MACS = ['009569xxxxxx']; // anpassen: MAC-Adressen klein, ohne Doppelpunkte
const ABFRAGE_MS = 30000;   // Status aller Stecker abfragen
const OFFLINE_MS = 100000;  // so lange ohne Antwort = nicht erreichbar
const VERSUCHE = 4;         // Schaltbefehl so oft senden, 1 s Abstand

const KEY = Buffer.from('0123456789abcdef');
const EIN = '5b94d42ef5c01e302b1b7cb7a7d8eab0';
const AUS = '6630bcfe88830cb4eeab4a784356ab9f';
const STATUS = '7950a5ec83322479ad8a6f8f93b39c8c';

const stecker = {};
MACS.forEach(mac => { stecker[mac] = { ip: null, gesehen: 0, online: null, auftrag: null }; });

const paket = (mac, inhalt) => Buffer.from('0140' + mac + '10' + inhalt, 'hex');

const socket = dgram.createSocket({ type: 'udp4', reuseAddr: true });
let bereit = false;

function senden(p, ip) {
    if (bereit) socket.send(p, PORT, ip, err => { if (err) log('Aldi-Stecker: ' + err.message, 'debug'); });
}

function setzeOnline(mac, online) {
    const s = stecker[mac];
    if (s.online === online) return;
    s.online = online;
    setState(BASIS + mac + '.Erreichbar', online, true);
    log('Aldi-Stecker ' + mac + (online ? ' erreichbar unter ' + s.ip : ' nicht erreichbar'));
}

// Klartext des Pakets oder null
function entschluesseln(daten) {
    try {
        const d = crypto.createDecipheriv('aes-128-cbc', KEY, KEY);
        return Buffer.concat([d.update(daten.subarray(9, 9 + daten[8])), d.final()]);
    } catch (e) { return null; }
}

socket.on('message', (daten, von) => {
    if (daten.length < 25 || daten[0] !== 1) return;
    const mac = daten.toString('hex', 2, 8);
    const s = stecker[mac];
    if (!s) return;
    const k = entschluesseln(daten);
    if (!k || k.length < 12) return;
    // 0x42 = Antwort des Steckers, 0x40 + Befehl 6 = Meldung des Steckers.
    // Alles andere sind Befehle, z. B. unsere eigenen Rundsendungen.
    if (daten[1] !== 0x42 && !(daten[1] === 0x40 && k[7] === 6)) return;
    s.ip = von.address;
    s.gesehen = Date.now();
    setzeOnline(mac, true);
    if (k.length !== 12 || ![1, 2, 6].includes(k[7])) return; // Schalten, Status, Meldung
    // 0xff = ein, 0 = aus, 0x40 = aus nach Stromunterbrechung
    if (![0xff, 0, 0x40].includes(k[10])) return;
    const an = k[10] === 0xff;
    if (s.auftrag) {
        if (s.auftrag.an !== an) return; // alter Stand, Befehl laeuft noch
        clearTimeout(s.auftrag.timer);
        s.auftrag = null;
    }
    const alt = getState(BASIS + mac + '.On');
    if (!alt || alt.val !== an || !alt.ack) setState(BASIS + mac + '.On', an, true);
});

function schalten(mac, an) {
    const s = stecker[mac];
    if (s.auftrag) clearTimeout(s.auftrag.timer);
    const auftrag = { an, timer: null };
    s.auftrag = auftrag;
    let n = 0;
    const versuch = () => {
        if (s.auftrag !== auftrag) return;
        if (n++ >= VERSUCHE) {
            s.auftrag = null;
            log('Aldi-Stecker ' + mac + ' hat den Befehl nicht bestaetigt', 'warn');
            return;
        }
        senden(paket(mac, an ? EIN : AUS), s.ip || '255.255.255.255');
        if (n > 1) senden(paket(mac, an ? EIN : AUS), '255.255.255.255'); // IP evtl. geaendert
        auftrag.timer = setTimeout(versuch, 1000);
    };
    versuch();
}

function abfragen() {
    senden(paket('ffffffffffff', STATUS), '255.255.255.255');
    MACS.forEach(mac => {
        // zusaetzlich direkt fragen, Rundsendungen gehen im WLAN leicht verloren
        if (stecker[mac].ip) senden(paket(mac, STATUS), stecker[mac].ip);
        if (Date.now() - stecker[mac].gesehen > OFFLINE_MS && Date.now() - start > 9500) setzeOnline(mac, false);
    });
}

const start = Date.now();
socket.on('error', err => log('Aldi-Stecker: Netzwerkfehler ' + err.message, 'error'));
MACS.forEach(mac => {
    createState(BASIS + mac + '.Erreichbar', false, { name: 'Erreichbar', type: 'boolean', role: 'indicator.reachable', read: true, write: false });
    // Nur Befehle (ack=false) schalten; beim Skriptstart wird nichts geschaltet
    on({ id: BASIS + mac + '.On', change: 'any', ack: false }, obj => schalten(mac, !!obj.state.val));
});
socket.bind(PORT, () => {
    socket.setBroadcast(true);
    bereit = true;
    abfragen();
    for (let i = 1; i <= 8; i++) setTimeout(abfragen, i * 1000);
    setTimeout(abfragen, 10000);
    setInterval(abfragen, ABFRAGE_MS);
});
onStop(cb => { bereit = false; try { socket.close(cb); } catch (e) { cb(); } }, 1000);
