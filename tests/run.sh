#!/bin/bash
# Self-test for both skills on a synthetic HLG chart. Needs ffmpeg, ffprobe, python3 and Xcode's swiftc. Mac only.
# Writes into a temporary folder and deletes it; touches nothing else.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
echo "1/3 Apple Log chart, HEVC"
python3 "$ROOT/skills/hdr-to-apple-log/scripts/hdr_to_applelog.py" chart --out "$T/hevc" | tail -2
echo "2/3 Apple Log chart, ProRes"
python3 "$ROOT/skills/hdr-to-apple-log/scripts/hdr_to_applelog.py" chart --out "$T/prores" --prores | tail -1
echo "3/3 SDR conversion of the HLG chart"
mkdir -p "$T/sdr-src/chart"
ffmpeg -nostdin -v error -y -i "$T/hevc/chart/chart_hlg.mov" -c copy "$T/sdr-src/chart/chart_hlg.mov"
python3 "$ROOT/skills/hdr-to-sdr/scripts/hdr_to_sdr.py" convert "$T/sdr-src/chart" --stage "$T/sdr-stage" | tail -2
python3 - "$T/sdr-stage/hdr_to_sdr_log.json" <<'PY'
import json, sys
rows = [r for r in json.load(open(sys.argv[1])) if r["step"] == "convert"]
assert rows and all(r["result"] == "ok" for r in rows), rows
print("SDR: PASS", rows[0]["frames"], rows[0]["transfer"])
PY
echo "all passed"
