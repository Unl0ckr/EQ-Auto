# EQ-Auto

Schaltet den EQ automatisch um, je nachdem, welche Anwendung gerade Ton ausgibt
(Shooter mehr Bass, Spotify eine Musik-Kurve usw.). Grundlage ist die AutoEQ-Korrektur
für den Kopfhörer (vorbelegt: Logitech G435), darauf liegen die Profile pro App.

## Voraussetzungen
1. **Equalizer APO** (System-EQ) installieren: <https://sourceforge.net/projects/equalizerapo/>.
   Im Configurator unter "Wiedergabegeräte" den Kopfhörer anhaken, danach Windows-Audiodienst
   neu starten oder den PC neu starten.
2. Der Config-Ordner von Equalizer APO muss für dein Benutzerkonto beschreibbar sein, damit EQ-Auto dort
   `eq-auto.txt` ablegen kann (der Installer richtet das normalerweise ein). EQ-Auto liest den Ordner aus der
   Registry (`HKLM\SOFTWARE\EqualizerAPO\InstallPath`), Standard ist `C:\Program Files\EqualizerAPO\config`.
   Mit der Umgebungsvariable `EQ_AUTO_APO_DIR` lässt er sich überschreiben. Sonst zeigt das Programm oben eine Hinweisleiste.
   Hinweis: Wer dort schreiben darf, kann Filter in den Audiodienst einschleusen. Nur auf einem
   Rechner einrichten, dem du vertraust.
3. Bluetooth-Kopfhörer: Den Freisprechmodus in Windows ausgeschaltet lassen, sonst springt der
   Ton in den schlechteren Headset-Modus.

## Starten
- Entwicklung: `python -m eq_auto` (in der venv mit `pip install -e .` oder aus dem Projektordner).
- Paket: `python -m PyInstaller eq_auto.spec`, dann `dist\EQ-Auto\EQ-Auto.exe`.
- Mit `--minimized` startet das Programm direkt im Tray (so nutzt es der Autostart).

## Bedienung
- **Apps:** Profil und Priorität pro Anwendung. Bei mehreren tönenden Apps gewinnt die höhere Zahl
  (Spiel 3, Sprache 2, Musik 1). Gewechselt wird erst, wenn die neue App 3 s stabil Ton ausgibt.
- **Neue Apps** trägt EQ-Auto selbst ein, sobald sie Ton ausgeben (Spotify → Musik, Discord → Sprache).
  Spiele aus Steam, Epic, Riot, GOG, Ubisoft, EA oder Xbox erkennt es am Installationsordner (Priorität 3,
  Profil wählst du selbst).
- **Lautstärke:** Regler von −12 bis +12 dB. 0 dB ist der sichere Pegel, darüber kann es verzerren.
- **Hotkey:** Standard `Ctrl+Alt+E` schaltet Auto-EQ an und aus (nur `RegisterHotKey`, keine Hooks) und zeigt eine Tray-Meldung.
- **Gleiche Lautstärke:** Alle Profile werden auf den Pegel des leisesten gesenkt (nie angehoben), abschaltbar in den Einstellungen.
- **Feinabstimmung pro App:** Bass, Mitten und Höhen (±6 dB) für die gewählte App direkt in der Hauptkarte.
- **Schritte lauter** (Standard `Ctrl+Alt+F`, auch Schalter und Tray): hebt Schritte und Stimmen hervor, damit man Gegner früher hört. Technisch +3 dB bei 2 kHz und 3,5 kHz.
- **Profil festhalten:** Auswahlfeld in der Hauptkarte oder Tray-Menü. "Automatisch" wechselt wieder nach Ton.
- **Hinweisleiste:** warnt, wenn der Ton über ein Gerät läuft, für das Equalizer APO nicht aktiv ist, oder wenn Windows den Freisprechmodus nutzt.
- **Prüfung:** Seite mit sieben Punkten (Equalizer APO, Rechte, Einbindung, Gerät, Freisprechmodus, Korrektur, Hotkeys).
- **Hörprobe** (Seite Kopfhörer): Rauschen im Wechsel ohne (1 Piepton) und mit (2 Pieptöne) Korrektur.
- **Beenden** über das Tray-Menü schreibt einen flachen EQ. Das Fenster zu schließen lässt EQ-Auto im Tray weiterlaufen.
- Es läuft immer nur eine Instanz. Ein zweiter Start holt das laufende Fenster nach vorn.
- **Korrektur an/aus:** direkter Vorher/Nachher-Vergleich.
- **Profile:** Bänder bearbeiten (PK, LSC, HSC), Profile exportieren und importieren.
- Daten liegen in `%APPDATA%\EQ-Auto\config.json`.

## Tests
`python -m pytest`
