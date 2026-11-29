# Startliste bekannter Spiele und Player (exe-Name kleingeschrieben -> Kategorie).
# Der Nutzer kann sie in der App ergaenzen; classify bevorzugt seine Liste.
KNOWN_GAMES: dict[str, str] = {
    "valorant.exe": "Shooter",
    "valorant-win64-shipping.exe": "Shooter",
    "cs2.exe": "Shooter",
    "csgo.exe": "Shooter",
    "overwatch.exe": "Shooter",
    "r5apex.exe": "Shooter",
    "tslgame.exe": "Shooter",
    "rainbowsix.exe": "Shooter",
    "fortniteclient-win64-shipping.exe": "Shooter",
    "sc2_x64.exe": "Strategie",
    "aoe2de_s.exe": "Strategie",
    "civilizationvi.exe": "Strategie",
    "stellaris.exe": "Strategie",
    "spotify.exe": "Musik",
    "itunes.exe": "Musik",
    "musicbee.exe": "Musik",
    "foobar2000.exe": "Musik",
    "tidal.exe": "Musik",
    "deezer.exe": "Musik",
    "discord.exe": "Sprache",
    "teams.exe": "Sprache",
    "ms-teams.exe": "Sprache",
    "zoom.exe": "Sprache",
    "skype.exe": "Sprache",
    "ts3client_win64.exe": "Sprache",
    "vlc.exe": "Film",
    "mpc-hc64.exe": "Film",
    "potplayermini64.exe": "Film",
}


# Installationsordner der gaengigen Launcher (kleingeschrieben, mit Backslashes drumherum).
GAME_FOLDERS = (
    "\\steamapps\\common\\", "\\epic games\\", "\\riot games\\", "\\gog galaxy\\games\\",
    "\\gog games\\", "\\ubisoft game launcher\\games\\", "\\ea games\\", "\\xboxgames\\",
)


def is_game_path(path: str | None) -> bool:
    if not path:
        return False
    lowered = path.lower().replace("/", "\\")
    return any(folder in lowered for folder in GAME_FOLDERS)


def classify(exe: str, user_games: dict[str, str] | None = None) -> str | None:
    key = exe.lower()
    if user_games:
        user = {k.lower(): v for k, v in user_games.items()}
        if key in user:
            return user[key]
    return KNOWN_GAMES.get(key)
