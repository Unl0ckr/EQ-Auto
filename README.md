<div align="center">

<img src="docs/images/icon.png" width="120" alt="EQ-Auto Icon" />

# EQ-Auto

**Der richtige Klang für jede App. Automatisch.**

EQ-Auto schaltet deinen System-EQ unter Windows von selbst um, je nachdem, welche Anwendung gerade Ton ausgibt: mehr Bass im Shooter, eine Musik-Kurve bei Spotify, klare Mitten bei Discord.

[![Lizenz: MIT](https://img.shields.io/badge/Lizenz-MIT-ffcf70.svg)](LICENSE)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0a0a0b)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-0a0a0b)

[Download](../../releases) · [Voraussetzungen](#voraussetzungen) · [Bedienung](#bedienung) · [Entwicklung](#entwicklung) · **Deutsch** | [English](README.en.md)

<img src="docs/images/apps.png" width="760" alt="EQ-Auto, Seite Meine Apps" />

</div>

## Warum EQ-Auto?

Ein Kopfhörer, aber jede App will einen anderen Klang: Shooter brauchen Bass, Musik braucht Weite, Sprache braucht Klarheit. Von Hand nachzuregeln nervt. EQ-Auto erledigt das für dich:

- Es erkennt, welche App gerade Ton ausgibt, und wechselt das EQ-Profil automatisch.
- Grundlage ist die **AutoEQ-Korrektur für deinen Kopfhörer** (vorbelegt: Logitech G435). Darauf liegen die Profile pro App.
- Mit **Schritte lauter** hörst du Gegner früher.

## Funktionen

| | |
| --- | --- |
| **Automatischer Wechsel** | Das Profil wechselt pro Anwendung, erst nach 3 s stabilem Ton, damit nichts hin und her springt. |
| **Prioritäten** | Geben mehrere Apps Ton aus, gewinnt die höhere Zahl: Spiel 3, Sprache 2, Musik 1. |
| **Neue Apps** | Trägt EQ-Auto selbst ein (Spotify → Musik, Discord → Sprache). Spiele aus Steam, Epic, Riot, GOG, Ubisoft, EA oder Xbox erkennt es am Installationsordner. |
| **Schritte lauter** | Hebt Schritte und Stimmen hervor: +3 dB bei 2 kHz und 3,5 kHz. Hotkey `Ctrl+Alt+F`, Schalter oder Tray. |
| **Feinabstimmung** | Bass, Mitten und Höhen (±6 dB) pro App direkt in der Hauptkarte. |
| **Lautstärke** | Regler von −12 bis +12 dB. 0 dB ist der sichere Pegel, darüber kann es verzerren. |
| **Gleiche Lautstärke** | Alle Profile werden auf den Pegel des leisesten gesenkt (nie angehoben). Abschaltbar. |
| **Hotkey** | `Ctrl+Alt+E` schaltet Auto-EQ an und aus (nur `RegisterHotKey`, keine Hooks). |
| **Profil festhalten** | Per Auswahlfeld oder Tray-Menü. „Automatisch“ wechselt wieder nach Ton. |
| **Vorher/Nachher** | „Korrektur an/aus“ und eine Hörprobe mit Rauschen: ein Piepton heißt ohne, zwei heißen mit Korrektur. |
| **Profile** | Bänder bearbeiten (PK, LSC, HSC), Profile exportieren und importieren. |
| **Hinweisleiste und Prüfung** | Warnt, wenn Equalizer APO für das Gerät nicht aktiv ist oder Windows den Freisprechmodus nutzt. Eine Prüfseite mit sieben Punkten zeigt, was fehlt. |
| **Tray** | Das Fenster zu schließen lässt EQ-Auto im Tray weiterlaufen. Es läuft immer nur eine Instanz. |
| **Greift nicht in Spiele ein** | EQ-Auto verändert keine Spielprozesse. |

<div align="center">
<img src="docs/images/kopfhoerer.png" width="48%" alt="Seite Kopfhörer mit Korrektur und Hörprobe" />
<img src="docs/images/einstellungen.png" width="48%" alt="Seite Einstellungen mit Hotkeys und Wechselzeit" />
</div>

## Download und Start

1. Lade die aktuelle ZIP-Datei unter [Releases](../../releases) herunter.
2. Entpacke sie (nicht aus der ZIP heraus starten).
3. Starte `EQ-Auto.exe`.

> **Windows-Warnung:** Die Datei ist nicht digital signiert. Windows SmartScreen kann „Der Computer wurde durch Windows geschützt“ anzeigen. Über „Weitere Informationen“ und „Trotzdem ausführen“ startest du das Programm. Wer sichergehen will, vergleicht die SHA-256-Prüfsumme der ZIP-Datei mit der in `SHA256.txt` (`Get-FileHash .\EQ-Auto-0.1.0-Windows.zip`) oder baut das Programm [selbst](#entwicklung).

Mit `--minimized` startet EQ-Auto direkt im Tray. So nutzt es auch der Autostart („Mit Windows starten“ in den Einstellungen).

## Voraussetzungen

1. **Equalizer APO** (System-EQ) installieren: <https://sourceforge.net/projects/equalizerapo/>. Im Configurator unter „Wiedergabegeräte“ den Kopfhörer anhaken, danach den Windows-Audiodienst oder den PC neu starten.
2. Der Config-Ordner von Equalizer APO muss für dein Benutzerkonto beschreibbar sein, damit EQ-Auto dort `eq-auto.txt` ablegen kann (der Installer richtet das normalerweise ein). EQ-Auto liest den Ordner aus der Registry (`HKLM\SOFTWARE\EqualizerAPO\InstallPath`), Standard ist `C:\Program Files\EqualizerAPO\config`. Mit der Umgebungsvariable `EQ_AUTO_APO_DIR` lässt er sich überschreiben. Sonst zeigt das Programm oben eine Hinweisleiste.
   > **Sicherheitshinweis:** Wer dort schreiben darf, kann Filter in den Audiodienst einschleusen. Richte das nur auf einem Rechner ein, dem du vertraust.
3. **Bluetooth-Kopfhörer:** Den Freisprechmodus in Windows ausgeschaltet lassen, sonst springt der Ton in den schlechteren Headset-Modus.

## Bedienung

- **Apps:** Profil und Priorität pro Anwendung. Gewechselt wird erst, wenn die neue App 3 s stabil Ton ausgibt.
- **Kopfhörer:** AutoEQ-Korrektur laden, Korrektur an/aus, Hörprobe.
- **Profile:** Neutral, Shooter, Musik, Sprache, Film und eigene Profile.
- **Einstellungen:** Hotkeys, Wartezeit, Profil für unbekannte Apps, gleiche Lautstärke, Start mit Windows.
- **Prüfung:** Equalizer APO, Rechte, Einbindung, Gerät, Freisprechmodus, Korrektur, Hotkeys.
- **Beenden** über das Tray-Menü schreibt einen flachen EQ.
- Einstellungen liegen in `%APPDATA%\EQ-Auto\config.json`.

## Entwicklung

Voraussetzung ist Python 3.11 oder neuer unter Windows.

```powershell
git clone <dieses Repository>
cd <Ordner>
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e . pytest pyinstaller
python -m eq_auto            # starten
python -m pytest             # Tests
python -m PyInstaller eq_auto.spec   # Paket nach dist\EQ-Auto\EQ-Auto.exe
```

### Aufbau

```text
eq_auto/
  engine.py        wählt das Profil und schreibt die Equalizer-APO-Konfiguration
  detector.py      erkennt, welche App Ton ausgibt
  apo.py           Pfad und Format der Equalizer-APO-Dateien
  autoeq.py        lädt die AutoEQ-Korrektur für den Kopfhörer
  profiles.py      Profile und Bänder (PK, LSC, HSC)
  games.py         erkennt Spiele-Launcher-Ordner
  health.py        Prüfungen und Warnungen
  hotkey.py        globale Hotkeys per RegisterHotKey
  store.py         Einstellungen in config.json
  ui/              Oberfläche (PySide6)
tests/             pytest-Tests
docs/              Screenshots und Entwurfsdokumente
```

## Lizenz

[MIT](LICENSE). Die AutoEQ-Korrekturen stammen aus dem Projekt [AutoEq](https://github.com/jaakkopasanen/AutoEq), Equalizer APO ist ein eigenes Projekt mit eigener Lizenz.
