#!/bin/bash
# Self-test for both skills on a synthetic HLG chart. Needs ffmpeg, ffprobe, python3 and Xcode's swiftc. Mac only.
# Writes into a temporary folder and deletes it; touches nothing else.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
echo "1/4 Apple Log chart, HEVC"
python3 "$ROOT/skills/hdr-to-apple-log/scripts/hdr_to_applelog.py" chart --out "$T/hevc" | tail -2
echo "2/4 Apple Log chart, ProRes"
python3 "$ROOT/skills/hdr-to-apple-log/scripts/hdr_to_applelog.py" chart --out "$T/prores" --prores | tail -1
echo "3/4 SDR conversion of the HLG chart"
mkdir -p "$T/sdr-src/chart"
ffmpeg -nostdin -v error -y -i "$T/hevc/chart/chart_hlg.mov" -c copy "$T/sdr-src/chart/chart_hlg.mov"
python3 "$ROOT/skills/hdr-to-sdr/scripts/hdr_to_sdr.py" convert "$T/sdr-src/chart" --stage "$T/sdr-stage" | tail -2
python3 - "$T/sdr-stage/hdr_to_sdr_log.json" <<'PY'
import json, sys
rows = [r for r in json.load(open(sys.argv[1])) if r["step"] == "convert"]
assert rows and all(r["result"] == "ok" for r in rows), rows
print("SDR: PASS", rows[0]["frames"], rows[0]["transfer"])
PY
echo "4/4 Premiere project tagging on a copy (built from the seed, override removed)"
python3 - "$ROOT/skills/hdr-to-apple-log/assets/applelog-seed.prproj" "$T/untagged.prproj" <<'PY'
import gzip, re, sys
x = gzip.decompress(open(sys.argv[1], "rb").read()).decode()
x = re.sub(r"\n\s*<OverriddenColorSpace>.*?</OverriddenColorSpace>", "", x)
x = re.sub(r"\n\s*<IsColorSpacOverridden>true</IsColorSpacOverridden>", "", x)
assert "IsColorSpacOverridden" not in x
open(sys.argv[2], "wb").write(gzip.compress(x.encode()))
PY
before=$(md5 -q "$T/untagged.prproj")
python3 "$ROOT/skills/hdr-to-apple-log/scripts/tag_premiere_project.py" "$T/untagged.prproj" /Users/Shared/iphone-hdr-tools/skills/hdr-to-apple-log/assets | tail -1
[ "$(md5 -q "$T/untagged.prproj")" = "$before" ] || { echo "the original project was changed"; exit 1; }
gunzip -c "$T/untagged - Apple Log.prproj" | grep -q '9,1050,0,Full,RGB,32f,Scene-Referred' || { echo "no Apple Log tag in the copy"; exit 1; }
gunzip -c "$T/untagged - Apple Log.prproj" | grep -q '<IsColorSpacOverridden>true' || { echo "no override flag in the copy"; exit 1; }
echo "Premiere tag: PASS (original unchanged, copy tagged)"
echo "all passed"
