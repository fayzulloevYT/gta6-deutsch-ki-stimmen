#!/bin/bash
# Grosser Sprechlauf. Pausiert, solange das Spiel laeuft; macht nach Abbruch weiter.
cd "$(dirname "$0")"; export PYTHONUTF8=1; S=${PY_SPRECHEN:-python}
spiel(){ tasklist | grep -qi vodka.exe; }
f=0
while :; do
  while spiel; do sleep 20; done
  $S runde.py alles_auftrag.jsonl stimmen ausgabe >> sprechen.log 2>&1 & X=$!; p=0
  while kill -0 $X 2>/dev/null; do if spiel; then kill $X; p=1; break; fi; sleep 10; done
  wait $X; r=$?
  [ $p = 1 ] && continue
  [ $r = 0 ] && break
  f=$((f+1)); [ $f -ge 5 ] && { echo "5 Fehler, Abbruch"; tail -n 5 sprechen.log; exit 1; }
done
tail -n 2 sprechen.log
