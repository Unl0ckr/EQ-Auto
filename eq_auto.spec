# Bauen: python -m PyInstaller eq_auto.spec  ->  dist\EQ-Auto\EQ-Auto.exe
a = Analysis(
    ["eq_auto/__main__.py"],
    pathex=["."],
    hiddenimports=["comtypes.stream", "win32timezone"],
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="EQ-Auto", console=False, icon="EQ-Auto.ico")
coll = COLLECT(exe, a.binaries, a.datas, name="EQ-Auto")
