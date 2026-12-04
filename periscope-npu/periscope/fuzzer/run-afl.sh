#!/bin/sh
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$DIR/out/fuzzer_stats" ]; then
    cat "$DIR/out/fuzzer_stats"; rm "$DIR/out/fuzzer_stats"
fi
if [ -d "$DIR/out/queue" ]; then
    IN="-"
else
    rm -rf "$DIR/out"
    IN="$(ls -d "$DIR"/ctx:* 2>/dev/null | head -n1)"
    if [ -z "$IN" ]; then
        echo "run-afl.sh: nessuna seed dir (ctx:*) in $DIR" >&2
        exit 1
    fi
fi
AFL_NO_ARITH=1 AFL_NO_UI=1 AFL_FAST_CAL=1 AFL_NO_FORKSRV=1 AFL_SKIP_CPUFREQ=1 \
  nohup "$DIR/fuzzer" -i "$IN" -o "$DIR/out" -t 500000+ "$DIR/executor" @@ \
  >/dev/null 2>/dev/null &
exit 0
