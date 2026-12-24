# GTA 6 auf Deutsch – KI-Stimmen (unfertig, sucht jemanden zum Weitermachen)

*English: unfinished fan project that gives GTA 6 German AI voices. This repository contains only our own tools, no game text, no audio and no voices. We stopped because the voices are not good enough yet. Feel free to continue.*

Das ist ein Fan-Projekt. Es hat nichts mit Rockstar Games zu tun.

## Was es macht

Die Werkzeuge nehmen die deutschen Untertitel aus dem eigenen Spiel, finden zu jeder Aufnahme den passenden Satz, sprechen ihn mit einer KI-Stimme und bauen daraus ein Sprachpaket für die Mod **VoiceLayer** (von 0MN17RIX). Originaldateien des Spiels werden nicht verändert.

## Stand am 20.12.2026

| Schritt | Stand |
|---|---|
| Aufnahmen in der Liste der Mod | 121.506 |
| Aufnahmen abgehört | 118.616 |
| davon einem deutschen Satz zugeordnet | 107.136 |
| erste Fassung gesprochen und im Spiel ausprobiert | 50.405 |
| zweite, verbesserte Fassung gesprochen | 22.850 von 107.136, noch nicht im Spiel gehört |
| Zwischensequenzen (394 Stück) | nicht angefangen, bleiben Englisch |

Die gesprochenen Sätze sind hier **nicht** enthalten. Wer weitermacht, erzeugt sie neu. Bei uns waren das rund 240 Sätze pro Minute (RTX 3080 Laptop, 16 GB), also etwa 7 bis 8 Stunden für alles.

## Was noch nicht gut ist

- Die Stimmen von Jason und Lucia passen nicht gut.
- Die Betonung am Anfang und Ende und an Kommas klingt oft seltsam.
- Deutsch und Englisch sind gemischt, vor allem wegen der Zwischensequenzen.
- In der ersten Fassung war das Deutsche oft schneller fertig als die Szene. Die zweite Fassung gleicht die Länge besser an.
- Stimmen klangen nah und fern gleich laut. In `GTA6VoiceLayer.ini` könnte `SpeechClarity=0` helfen, das ist noch nicht bestätigt.

**Bester Ansatz zum Weitermachen:** zuerst nur Jason und Lucia in den Hauptmissionen mit einer besseren Sprach-KI neu sprechen (rund 16.500 Sätze, 530.000 Zeichen). Dafür muss nur `stapel.py` und der Aufruf in `runde.py` ersetzt werden, alles andere bleibt.

## Achtung: VoiceLayer öffnet alle Autos

*English: VoiceLayer has a hidden gameplay switch that unlocks every car. Missions where you must break into a car can get stuck. Set `UnlockAllVehicles=0` in `layer/GTA6VoiceLayer.ini`.*

Sind im Spiel plötzlich alle Autos und Kofferräume offen, kann das an VoiceLayer liegen. Bei uns stand in `layer/GTA6VoiceLayer.ini` dieser Schalter auf 1:

```ini
[Mods]
UnlockAllVehicles=1
```

Er wirkt auch dann, wenn die Stimmen selbst mit `Enabled=0` ausgeschaltet sind. Eine Mission, in der man ein Auto aufbrechen muss, ging bei uns damit nicht weiter.

**Lösung:** Spiel schließen, `UnlockAllVehicles=0` eintragen, speichern, Spiel neu starten.

**Geprüft (23.12.2026, VODKA 0.9.0):** Mit VoiceLayer waren die Autos offen, ganz ohne Mods waren sie gesperrt. Im Protokoll der Mod steht `unlock_veh=1`. Den Test mit `UnlockAllVehicles=0` im Spiel haben wir noch nicht gemacht.

### Mod „Autos offen“: selbst ein- und ausschalten

*English: `autos-offen/autos_offen.luau` is our own small VISE script. Alt+0 unlocks nearby cars, Alt+0 again restores their locks. Alt+6 lets you drive modern cars without cloning the key, Alt+6 again turns that off. You need the VISE mod loader (tested with 0.9.7). The VISE menu, VoiceLayer and other mods are not required.*

Wer die offenen Autos behalten, aber abschalten können will, nimmt stattdessen unser eigenes Skript [`autos-offen/autos_offen.luau`](autos-offen/autos_offen.luau):

**Was brauche ich dafür?**

| | Nötig? |
|---|---|
| **VISE** (Mod-Lader, getestet mit 0.9.7) | **Ja.** Die Datei allein herunterzuladen reicht nicht, VISE lädt sie ins Spiel. |
| **VISE-Menü** (F4) | Nein, das Skript benutzt es nicht. Ausprobiert haben wir es bisher nur mit installiertem Menü. |
| **VoiceLayer** oder andere Mods | Nein |

1. Den Mod-Lader VISE installieren, falls er noch fehlt.
2. `autos_offen.luau` in den Ordner `scripts` neben `vodka.exe` legen und das Spiel starten.
3. **Alt + 0** öffnet die Autos im Umkreis von etwa 40 Metern. Noch einmal **Alt + 0** gibt ihnen ihr altes Schloss zurück.
4. **Alt + 6** lässt dich moderne Autos fahren, ohne den Schlüssel zu klonen. Noch einmal **Alt + 6** schaltet das wieder aus.

Beide Schalter sind unabhängig: Du kannst zum Beispiel nur die Türen öffnen und den Schlüssel weiter klonen.

Nach jedem Spielstart ist beides aus, damit es keine Mission stört. Im Spiel ausprobiert: Türen an und aus, Fahren ohne Klonen an. Ob nach dem Ausschalten von Alt + 6 jedes Auto wieder einen Schlüssel verlangt, ist noch nicht bestätigt. Ist VoiceLayer an, muss dort `UnlockAllVehicles=0` stehen, sonst bleiben die Autos offen.

## Was man braucht

- Windows, das eigene Spiel mit VODKA 0.7.0 (Spielversion 1.0.2.1) und der Mod-Lader VISE
- die Mod VoiceLayer und ihr russisches Sprachpaket (`gta6-ru.pack`). Das Paket wird nur zum Zuordnen gebraucht.
- NVIDIA-Grafikkarte, am besten mit 16 GB Speicher, `ffmpeg` und Git Bash
- zwei getrennte Python-Umgebungen: `requirements-analyse.txt` und `requirements-sprechen.txt`

## Ablauf

Zuerst die Ordner in `werkzeuge/pfade.py` eintragen. Dann alles im Ordner `werkzeuge` starten, mit `PYTHONUTF8=1`. `A` ist das Python der Analyse-Umgebung, `S` das der Sprech-Umgebung.

| Nr. | Befehl | Ergebnis |
|---|---|---|
| 1 | `A ernte.py` (Spiel läuft, Stimmen-Mod aus) | deutsche Untertitel, `texte2.pkl` |
| 2 | `A stimmen.py` | Stimmabdrücke, `stimmen.npz` |
| 3 | `PY=A ./abhoeren.sh` | russische Mitschrift, `ru_a.jsonl` und `ru_b.jsonl` |
| 4 | `A alles_zuordnen.py` | Satz zu Aufnahme, `zu_alles.jsonl` |
| 5 | `A figuren.py`, `A rollen.py`, `A geschlecht.py` | wer spricht, Mann oder Frau |
| 6 | `S stimmenbau.py` | erfundene deutsche Stimmen in `stimmen/` |
| 7 | `A liste.py`, dann `A auftrag.py zu_flach.json alles_auftrag.jsonl` | Sprechliste |
| 8 | `PY_SPRECHEN=S ./sprechen_alles.sh` | gesprochene Sätze und Paket in `ausgabe/` |
| 9 | `A hoerpruefung.py alles_auftrag.jsonl ausgabe`, dann `A nachbessern.py ausgabe` | undeutliche Sätze aussortieren |
| 10 | Schritt 8 noch einmal, `A hoerpruefung.py alles_auftrag.jsonl ausgabe nur`, `A nachbessern.py ausgabe wahl`, dann Schritt 8 | bessere Fassung behalten, Paket bauen |

Das fertige `ausgabe/gta6-de.pack` kommt in den Ordner `layer` der Mod. Vorher den alten Ordner sichern. Wird die Datei wieder entfernt, spricht das Spiel Englisch.

Schritt 3 und 8 machen Pause, solange das Spiel läuft, und machen danach weiter. Alle Programme nutzen nur drei Viertel der Prozessorkerne.

**Nach Schritt 5 prüfen:** `figuren.py` nummeriert die Stimmgruppen. Bei uns war 10 Jason, 4 Lucia und 30 der Vater aus der Geburtsmission. Andere Nummern in `rollen.py` und `auftrag.py` eintragen.

## Was getestet ist

Mit unseren Daten geprüft: Schritt 5, 7, 8 und 9 (Sprechen und Abhören mit 24 Sätzen), das Entziffern der Untertitel und das fertige Paketformat. Schritt 1 bis 4 und 6 liefen bei uns in einer älteren Fassung der Skripte, nach dem Aufräumen aber nicht noch einmal. `python test_einpassen.py` prüft die Längenanpassung.

## Technische Notizen

- **Paketformat:** `GTA6VP01`, Anzahl (u32), 0 (u32), dann je Aufnahme 24 Bytes: FNV-1a-64 des Namens, Position (u64), Größe (u32), Merkmale (u32), nach Hash sortiert. Danach die MP3-Dateien, 24 kHz mono.
- **Untertitel:** Der Blockname ist der Gruppenname der Aufnahmen. Textnummern sind `joaat(<Gesprächsanfang><laufende Nummer>)`. Sie verraten nicht, welche Aufnahme dazugehört, darum die Zuordnung über Bedeutung, Reihenfolge und Länge.
- **Zwischensequenzen:** BINK-Videos mit eigener Tonspur, die Mod meldet sie als `bink_<hash>`.

## Bitte beachten

- Keine Spieltexte, Tonaufnahmen, Sprachpakete oder Stimmen hier hochladen. Die `.gitignore` sperrt sie.
- Keine Stimmen echter Schauspieler nachahmen. Unsere Stimmen sind aus Beschreibungen erfunden.
- Das Modell für die Zuordnung (`facebook/nllb-200-distilled-600M`) ist nur für nicht-kommerzielle Nutzung freigegeben.
- Die MIT-Lizenz gilt nur für die Werkzeuge in diesem Ordner.
