# Weboberfläche des Steckers

[Zurück zur Übersicht](../README.md)

Das WLAN-Modul von Lierda hat eine eigene Weboberfläche auf Chinesisch. Sie betrifft nur das WLAN-Modul, schalten lässt sich der Stecker damit nicht. Beschrieben wurde sie schon 2016 im [Forum von mikrocontroller.net](https://www.mikrocontroller.net/topic/406749).

Aufruf im Browser über die IP des Steckers, zum Beispiel `http://192.168.1.50`. Benutzer und Passwort sind ab Werk `admin` / `admin`, geprüft an einem DIS-124 mit Version 5.94.

## Zuerst das Passwort ändern

Laut dem Forenthread ist in der Oberfläche auch das **WLAN-Passwort** gespeichert. Mit dem Standard-Login kommt jeder im selben Netz heran. Deshalb unter **账号管理** ein eigenes Passwort setzen. Nicht das WLAN-Passwort dafür nehmen, denn die Seite wird unverschlüsselt übertragen.

## Menü

Die Übersetzung stammt aus den Menünamen. Geöffnet wurde für diese Anleitung nur die Seite mit den Systeminformationen.

| Menü | Übersetzung | Hinweis |
|---|---|---|
| 系统信息 | Systeminformationen | nur Anzeige |
| 模式设置 | Betriebsart | besser nicht ändern, der Stecker könnte aus dem WLAN fallen |
| STA设置 | WLAN, mit dem sich der Stecker verbindet | |
| AP设置 | eigenes WLAN des Steckers | |
| 其它设置 | weitere Einstellungen | |
| 账号管理 | Kontoverwaltung | hier das Passwort ändern |
| 软件升级 | Firmware-Update | besser nicht benutzen |
| 重启 | Neustart | |
| 恢复 | Zurücksetzen | Vorsicht, vermutlich gehen die WLAN-Daten verloren |

## Systeminformationen

| Feld | Übersetzung | Beispiel |
|---|---|---|
| 设备序列号 | Seriennummer | `1111222233334444` (offenbar ein Platzhalter) |
| 软件版本号 | Softwareversion | `V5.94 May 31 2016` |
| WiFi工作模式 | WLAN-Betriebsart | `STA` = Teilnehmer in einem vorhandenen WLAN |
| AP模式 | eigenes WLAN des Steckers | SSID `Li-Link`, IP `11.11.11.254` |
| STA模式 | verbundenes WLAN | Name des Routers, IP und MAC des Steckers |

Die MAC unter **STA模式** ist die, die `stecker.py` braucht.

## Idee für den Routerwechsel (nicht getestet)

Solange der Stecker noch im alten Netz ist, lässt sich das neue WLAN vermutlich unter **STA设置** eintragen. Dann wäre keine neue [Anmeldung](anmelden.md) nötig. Bei einem Tippfehler ist der Stecker allerdings offline und muss neu angemeldet werden. Rückmeldungen dazu gern als Issue.
