# EQ-Auto: automatischer EQ pro Anwendung (Design)

Stand: 2026-11-29. Status: Entwurf, wartet auf Freigabe.

## Absicht und Grund
Der Nutzer hört mit **einem** Kopfhörer (Logitech G435, per Bluetooth) Spiele, Musik und Sprache. Er kann den EQ nicht jedes Mal von Hand umstellen, wenn er die Anwendung wechselt. Das Programm soll das selbst tun: Es merkt, welche Anwendung gerade Ton ausgibt, und lädt die passende Klangkurve. Die Kurve basiert auf einer Korrektur für genau diesen Kopfhörer, damit Profile wie "Shooter" oder "Musik" auf echter Grundlage stehen und nicht auf Raten.

## Ziele
- Pro Anwendung ein Profil, das der Nutzer selbst zuweisen kann.
- Automatischer Wechsel, ohne dass der Nutzer eingreift.
- Kopfhörer-Korrektur aus der AutoEQ-Datenbank, Profile liegen darauf.
- Zusatz-Features (alle vom Nutzer bestätigt):
  - Profil pro Kopfhörer
  - Lautstärke-Ausgleich beim Wechsel
  - globaler Hotkey
  - Vorher/Nachher-Vergleich
  - Profile exportieren und teilen
  - Spiele automatisch einer Kategorie zuordnen (Shooter, Strategie, Film)
  - Tray-Icon und Autostart
- Oberfläche im Stil "Tresor" (Vorbild NordPass-Anmutung): Startseite ist eine Liste aller Apps mit Profil-Auswahl pro Zeile.

## Nicht-Ziele
- Kein gleichzeitig unterschiedlicher EQ für zwei Apps (es gilt immer ein Profil, siehe Priorität).
- Kein eigener Audiotreiber und kein virtuelles Audiogerät.
- Kein Mac/Linux.

## Anti-Ziele (wäre ein Misserfolg, auch wenn es technisch läuft)
- Ein Eingriff in Spielprozesse (Anti-Cheat-Risiko).
- Hörbares Knacken, Aussetzer oder Lautstärkesprünge beim Profilwechsel.
- Ständiges Hin- und Herspringen zwischen Profilen.
- Kopierte Logos oder Markenelemente von Nord.

## Randbedingungen
- Windows 11, Python 3.15.2 ist installiert, Equalizer APO ist **nicht** installiert.
- Aktiver Ausgang: "Kopfhörer (G435 Bluetooth Gaming Headset)".
- Equalizer APO braucht eine einmalige Installation mit Admin-Rechten und meist einen Neustart.
- Netzwerkzugriff nur zum Laden der Kopfhörer-Korrektur von AutoEQ. Keine Nutzerdaten gehen raus.
- Kopfhörer-Korrektur: In der AutoEQ-Liste steht "Logitech G435 LIGHTSPEED" (Rtings, HMS II.3). Das ist die gleiche Hardware-Familie, nicht garantiert dasselbe Bluetooth-Verhalten.

## Ansätze (Auswahl durch den Nutzer: A)
- **A: Python mit Qt-Oberfläche + Equalizer APO. Gewählt.** Eine Sprache, eine `.exe` am Ende, gute Anpassbarkeit des Looks. Schwäche: Sehr feine Animationen sind aufwendiger.
- B: Electron. Optik leichter, aber mehr RAM neben einem Spiel und Hilfsprozess für die Audio-Erkennung nötig. Verworfen.
- C: Eigener Audio-Router mit virtuellem Gerät. Nur nötig bei gleichzeitig verschiedenen EQs. Treiber-Aufwand, mehr Verzögerung, höheres Anti-Cheat-Risiko. Verworfen.

## Entscheidungen des Nutzers
- Ansatz A (Python + Qt), alle genannten Features, Stil "Tresor" (B) für den Startbildschirm. Der Nutzer hatte zuerst "Verbinden" (A) genannt und danach auf B korrigiert. Es gilt B.
- Nur ein Kopfhörer (G435). Die Mehr-Kopfhörer-Verwaltung bleibt trotzdem als einfache Liste drin, weil es ein bestätigtes Feature ist.

## Meine Festlegungen (Nutzer hat sie nicht ausdrücklich gewählt)
- **Engine:** Das Programm schreibt eine eigene Datei im Config-Ordner von Equalizer APO und bindet sie per `Include:` in die Haupt-Config ein. Equalizer APO lädt Änderungen live nach.
- **Erkennung:** Welche App Ton ausgibt, kommt aus den Windows-Audiositzungen (Pegel über einer Schwelle), nicht aus dem Vordergrundfenster. So zählt Spotify im Hintergrund auch. Gibt es mehrere, gewinnt die höchste Priorität (Standard: Spiel vor Sprache vor Musik, änderbar).
- **Ruhe beim Wechsel:** Ein Profil wechselt erst, wenn die neue App einige Sekunden stabil Ton ausgibt, und es wird kein Wechsel zurück gemacht, bevor die alte App wieder hörbar ist.
- **Profil-Aufbau:** Kopfhörer-Korrektur, dann App-Profil, dann eigene Anpassung. Das Preamp wird aus der Summe der positiven Anhebungen berechnet (Schutz gegen Übersteuern, das ist zugleich der Lautstärke-Ausgleich).
- **Vorlagen:** Neutral, Shooter (Bass +, klarere Stimmen/Schritte), Musik, Sprache, Film.
- **Spiele-Kategorien:** Eine mitgelieferte Liste bekannter `.exe`-Namen, die der Nutzer ergänzen und ändern kann.
- **Daten:** JSON-Dateien in `%APPDATA%\EQ-Auto` (Profile, App-Zuordnung, Kopfhörer, Einstellungen).
- **Oberfläche (Stil "Tresor"):** Links Navigation (Apps als Startseite, Kopfhörer, Profile, Einstellungen). Apps-Seite: Titel "Meine Apps", Knopf "+ App", darunter eine Liste mit einer Zeile pro App (Symbol, Name, Art, Profil als Auswahlfeld). Die App, die gerade Ton ausgibt, ist markiert ("läuft gerade"). Unter der Liste steht die Kurve der gewählten App mit ihrer Priorität. Mein Zusatz: oben ein Schalter "Auto-EQ aktiv" und eine Zeile mit dem aktuellen Profil. Dunkles Marineblau, ein blauer Akzent, Text mindestens 12 px, kein starker Schein.
- **Vergleich:** Ein Umschalter "Korrektur an/aus", damit der Nutzer vorher/nachher direkt hört.
- **Teilen:** Export und Import eines Profils als einzelne JSON-Datei.

## Erster Schritt: Test vor dem Bauen
Vor der Oberfläche gibt es einen kurzen Test mit Equalizer APO am G435:
1. Nutzer installiert Equalizer APO mit Admin-Rechten und wählt den G435 als Gerät.
2. Wir prüfen, dass eine Änderung der Config hörbar wirkt.
3. Wir prüfen, dass der EQ erhalten bleibt, wenn Windows zwischen Musik- und Headset-Modus (mit Mikrofon) wechselt.

Fällt der Test durch (Bluetooth-Problem), gibt es zwei Ausweichwege: den mitgelieferten USB-Empfänger des G435 nutzen oder neu entscheiden. Dann kommt die Freigabe von Ansatz A noch einmal zurück zum Nutzer.

## Was dem Bauenden offen bleibt
- Kann das Programm den Config-Ordner ohne Admin-Rechte beschreiben, oder braucht es eine einmalige Rechte-Änderung?
- Gibt es für Python 3.15 schon fertige Pakete für PySide6, pycaw und pywin32? Wenn nicht, ist eine ältere Python-Version nötig.
- Genaue Schwellen und Zeiten für die Erkennung (Pegel, Wartezeit beim Wechsel).
- Aufbau des Hotkeys und die Standard-Tasten.
- Form des Installers oder der `.exe` (PyInstaller).

## Nicht geprüft
- Ob Equalizer APO auf Windows 11 Build 26300 mit dem G435 stabil läuft (das klärt der Test).
- Ob die Rtings-Korrektur gut zum Bluetooth-G435 passt. Sie wird als Startpunkt genutzt, der Nutzer kann sie im Editor feinstellen.
