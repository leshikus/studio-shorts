#!/bin/sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
ffmpeg -loglevel error -f lavfi -i testsrc2=size=480x270:rate=10 -f lavfi -i sine=frequency=250 -t 6 "$d/example1234.mp4"
for i in 1 2; do
  python3 shorts.py draft --seconds 5 --source "$d" --output "$d/out"
done
test "$(find "$d/out" -name '*.mp4' | wc -l)" -eq 1
test "$(ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=p=0 "$d"/out/*.mp4)" = 1080,1920
