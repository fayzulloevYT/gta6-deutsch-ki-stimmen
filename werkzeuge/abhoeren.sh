#!/bin/bash
# Wartet, solange GTA laeuft; hoert sonst alles ab. Macht nach jeder Pause von allein weiter.
cd "$(dirname "$0")"; PY=${PY:-python}; touch ru_a.jsonl ru_b.jsonl
spiel(){ MSYS_NO_PATHCONV=1 tasklist /FI "IMAGENAME eq vodka.exe" /NH | grep -qi vodka.exe; }
for n in $(seq 200); do
  while spiel; do sleep 30; done
  echo "$(date +%T) Start $n"
  $PY -X utf8 abhoeren_gpu.py ru_a.jsonl >>gpu.log 2>&1 & A=$!
  $PY -X utf8 abhoeren_cpu.py ru_b.jsonl >>cpu.log 2>&1; b=$?; wait $A; a=$?
  echo "$(date +%T) Ende gpu=$a cpu=$b"
  [ $a = 3 ] || [ $b = 3 ] || break
  sleep 20
done
tail -n 3 gpu.log; tail -n 3 cpu.log; wc -l ru_a.jsonl ru_b.jsonl
