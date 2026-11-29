# EQ-Auto

Schaltet den EQ automatisch um, je nachdem, welche Anwendung gerade Ton ausgibt
(Shooter mehr Bass, Spotify eine Musik-Kurve usw.). Grundlage ist die AutoEQ-Korrektur
für den Kopfhörer (vorbelegt: Logitech G435), darauf liegen die Profile pro App.

## Voraussetzungen
1. **Equalizer APO** (System-EQ) installieren: <https://sourceforge.net/projects/equalizerapo/>.
   Im Configurator unter "Wiedergabegeräte" den Kopfhörer anhaken, danach Windows-Audiodienst
   neu starten oder den PC neu starten.
2. Der Ordner `C:\Program Files\EqualizerAPO\config` muss für dein Benutzerkonto beschreibbar sein,
   damit EQ-Auto dort `eq-auto.txt` ablegen kann. Sonst zeigt das Programm oben eine Hinweisleiste.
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
- **Hotkey:** Standard `Ctrl+Alt+E` schaltet Auto-EQ an und aus (nur `RegisterHotKey`, keine Hooks).
- **Korrektur an/aus:** direkter Vorher/Nachher-Vergleich.
- **Profile:** Bänder bearbeiten (PK, LSC, HSC), Profile exportieren und importieren.
- Daten liegen in `%APPDATA%\EQ-Auto\config.json`.

## Tests
`python -m pytest`
