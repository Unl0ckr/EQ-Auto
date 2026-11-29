import os

# Qt-Tests laufen ohne sichtbares Fenster.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
