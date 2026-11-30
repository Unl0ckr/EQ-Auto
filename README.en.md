<div align="center">

<img src="docs/images/icon.png" width="120" alt="EQ-Auto icon" />

# EQ-Auto

**The right sound for every app. Automatically.**

EQ-Auto switches your Windows system EQ by itself, depending on which application is playing sound: more bass in a shooter, a music curve for Spotify, clear mids for Discord.

[![License: MIT](https://img.shields.io/badge/License-MIT-ffcf70.svg)](LICENSE)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0a0a0b)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-0a0a0b)

[Download](../../releases) · [Requirements](#requirements) · [Usage](#usage) · [Development](#development) · [Deutsch](README.md) | **English**

<img src="docs/images/apps.png" width="760" alt="EQ-Auto, My Apps page (German UI)" />

</div>

> The app's interface is currently in German.

## Why EQ-Auto?

One headset, but every app wants a different sound: shooters need bass, music needs width, voice needs clarity. Adjusting by hand gets old. EQ-Auto does it for you:

- It detects which app is playing sound and switches the EQ profile automatically.
- The base is the **AutoEQ correction for your headphones** (preset: Logitech G435). The per-app profiles sit on top of it.
- **Footsteps louder** lets you hear opponents earlier.

## Features

| | |
| --- | --- |
| **Automatic switching** | The profile changes per application, only after 3 s of stable sound, so nothing flips back and forth. |
| **Priorities** | If several apps play sound, the higher number wins: game 3, voice 2, music 1. |
| **New apps** | EQ-Auto adds them itself (Spotify → music, Discord → voice). It recognizes games from Steam, Epic, Riot, GOG, Ubisoft, EA or Xbox by their install folder. |
| **Footsteps louder** | Emphasizes footsteps and voices: +3 dB at 2 kHz and 3.5 kHz. Hotkey `Ctrl+Alt+F`, a switch, or the tray. |
| **Fine tuning** | Bass, mids and treble (±6 dB) per app, right in the main card. |
| **Volume** | Slider from −12 to +12 dB. 0 dB is the safe level, above it may distort. |
| **Equal loudness** | All profiles are lowered to the level of the quietest one (never raised). Can be turned off. |
| **Hotkey** | `Ctrl+Alt+E` toggles auto-EQ on and off (uses `RegisterHotKey` only, no hooks). |
| **Pin a profile** | Via the dropdown or the tray menu. "Automatic" goes back to switching by sound. |
| **Before/after** | "Correction on/off" and a listening test with noise: one beep means without, two beeps mean with correction. |
| **Profiles** | Edit bands (PK, LSC, HSC), export and import profiles. |
| **Banner and check** | Warns if Equalizer APO is not active for your device or Windows uses hands-free mode. A check page with seven items shows what is missing. |
| **Tray** | Closing the window keeps EQ-Auto running in the tray. Only one instance runs at a time. |
| **Leaves games alone** | EQ-Auto does not touch game processes. |

<div align="center">
<img src="docs/images/kopfhoerer.png" width="48%" alt="Headphones page with correction and listening test" />
<img src="docs/images/einstellungen.png" width="48%" alt="Settings page with hotkeys and switch delay" />
</div>

## Download and start

1. Download the latest ZIP from [Releases](../../releases).
2. Extract it (do not run it from inside the ZIP).
3. Start `EQ-Auto.exe`.

> **Windows warning:** The file is not digitally signed. Windows SmartScreen may show "Windows protected your PC". Click "More info" and "Run anyway" to start it. To be safe, compare the SHA-256 checksum of the ZIP with the one in `SHA256.txt` (`Get-FileHash .\EQ-Auto-0.1.0-Windows.zip`), or build it [yourself](#development).

With `--minimized` EQ-Auto starts directly in the tray. The autostart ("Start with Windows" in the settings) uses this too.

## Requirements

1. Install **Equalizer APO** (system-wide EQ): <https://sourceforge.net/projects/equalizerapo/>. In its Configurator, tick your headphones under "Playback devices", then restart the Windows audio service or the PC.
2. Equalizer APO's config folder must be writable for your user account so EQ-Auto can place `eq-auto.txt` there (the installer normally sets this up). EQ-Auto reads the folder from the registry (`HKLM\SOFTWARE\EqualizerAPO\InstallPath`); the default is `C:\Program Files\EqualizerAPO\config`. You can override it with the environment variable `EQ_AUTO_APO_DIR`. Otherwise the app shows a banner at the top.
   > **Security note:** Anyone who can write there can inject filters into the audio service. Only set this up on a machine you trust.
3. **Bluetooth headphones:** Keep hands-free mode switched off in Windows, otherwise the sound drops to the worse headset mode.

## Usage

- **Apps:** Profile and priority per application. Switching happens only once the new app has played stable sound for 3 s.
- **Headphones:** Load the AutoEQ correction, correction on/off, listening test.
- **Profiles:** Neutral, Shooter, Music, Voice, Film and your own profiles.
- **Settings:** Hotkeys, delay, profile for unknown apps, equal loudness, start with Windows.
- **Check:** Equalizer APO, permissions, integration, device, hands-free mode, correction, hotkeys.
- **Quit** from the tray menu writes a flat EQ.
- Settings are stored in `%APPDATA%\EQ-Auto\config.json`.

## Development

Requires Python 3.11 or newer on Windows.

```powershell
git clone <this repository>
cd <folder>
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e . pytest pyinstaller
python -m eq_auto            # run
python -m pytest             # tests
python -m PyInstaller eq_auto.spec   # package to dist\EQ-Auto\EQ-Auto.exe
```

### Layout

```text
eq_auto/
  engine.py        picks the profile and writes the Equalizer APO config
  detector.py      detects which app is playing sound
  apo.py           path and format of the Equalizer APO files
  autoeq.py        loads the AutoEQ correction for the headphones
  profiles.py      profiles and bands (PK, LSC, HSC)
  games.py         recognizes game launcher folders
  health.py        checks and warnings
  hotkey.py        global hotkeys via RegisterHotKey
  store.py         settings in config.json
  ui/              user interface (PySide6)
tests/             pytest tests
docs/              screenshots and design documents
```

## License

[MIT](LICENSE). The AutoEQ corrections come from the [AutoEq](https://github.com/jaakkopasanen/AutoEq) project; Equalizer APO is a separate project with its own license.
