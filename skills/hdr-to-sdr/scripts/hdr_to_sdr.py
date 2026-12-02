#!/usr/bin/env python3
"""iPhone HDR (HLG or PQ) to SDR Rec.709 with Apple's own conversion.

  convert  every HDR take in the folders -> STAGE/<folder name>/<same file name>, through sdr.swift (AVFoundation export
           with a Rec.709 video composition, HEVC highest quality, rotation baked in). Non-HDR takes are skipped. Each output
           is checked: same frame count (1 frame of slack), Rec.709 transfer, sound kept. Nothing on the footage drive changes.
  swap     put each checked SDR file over its original, same path and name. Refused unless every original has a verified
           copy elsewhere (--backup DIR: same name, same size, same MD5). The original goes first, then the copy moves in,
           so a nearly full drive still works; each copy is compared byte for byte with the staged file.
  proxies  remake the Resolve proxies in each folder's Proxy/ (H.264 Main, about 6 Mb/s, Rec.709, AAC 320k, same name .mov)
           from the SDR takes, staged first, then swapped over the old ones (old removed first).
Log: STAGE/hdr_to_sdr_log.json, one row per take and step.

    python3 hdr_to_sdr.py convert FOLDER... --stage DIR
    python3 hdr_to_sdr.py swap    FOLDER... --stage DIR --backup DIR [--backup DIR ...]
    python3 hdr_to_sdr.py proxies FOLDER... --stage DIR [--swap]"""
import argparse, filecmp, hashlib, json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
HDR = ("arib-std-b67", "smpte2084")
def probe(p, entries, stream="v:0"):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", entries, "-of", "csv=p=0", p], capture_output=True, text=True)
    return r.stdout.strip().split("\n")[0].split(",")[0] if r.stdout.strip() else ""
def frames(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", p], capture_output=True, text=True)
    return int((r.stdout.split() or ["0"])[0].split(",")[0] or 0)
def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
def takes(folder):
    return sorted(os.path.join(folder, f) for f in os.listdir(folder) if not f.startswith("._") and f.lower().endswith((".mov", ".mp4")))
def tool():
    b = os.path.join(HERE, "sdr")
    if not os.path.exists(b) or os.path.getmtime(b) < os.path.getmtime(b + ".swift"):
        subprocess.run(["swiftc", "-O", "-o", b, b + ".swift"], check=True)
    return b
def staged(stage, src):
    d = os.path.dirname(src); return os.path.join(stage, os.path.basename(os.path.dirname(d)) + "__" + os.path.basename(d), os.path.basename(src))
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("step", choices=("convert", "swap", "proxies")); ap.add_argument("folders", nargs="+")
    ap.add_argument("--stage", required=True); ap.add_argument("--backup", action="append", default=[]); ap.add_argument("--swap", action="store_true")
    a = ap.parse_args(); os.makedirs(a.stage, exist_ok=True)
    logp = os.path.join(a.stage, "hdr_to_sdr_log.json"); log = json.load(open(logp)) if os.path.exists(logp) else []
    def note(row): log.append(row); print(row, flush=True); json.dump(log, open(logp, "w"), indent=1)
    if a.step == "convert":
        sdr = tool()
        for d in a.folders:
            for src in takes(d):
                tr = probe(src, "stream=color_transfer")
                if tr not in HDR: note({"step": "convert", "take": src, "result": f"skip, not HDR ({tr or 'no tag'})"}); continue
                out = staged(a.stage, src); os.makedirs(os.path.dirname(out), exist_ok=True)
                if not os.path.exists(out):
                    r = subprocess.run([sdr, src, out + ".part.mov", "AVAssetExportPresetHEVCHighestQuality"], capture_output=True, text=True)
                    if r.returncode: note({"step": "convert", "take": src, "result": "FAILED " + (r.stdout + r.stderr)[-300:]}); continue
                    os.replace(out + ".part.mov", out)
                fa, fb = frames(src), frames(out); t2 = probe(out, "stream=color_transfer"); au = probe(out, "stream=codec_name", "a:0")
                good = abs(fa - fb) <= 1 and t2 == "bt709" and (au or not probe(src, "stream=codec_name", "a:0"))
                note({"step": "convert", "take": src, "out": out, "frames": [fa, fb], "transfer": t2, "audio": au, "result": "ok" if good else "CHECK"})
    elif a.step == "swap":
        rows = [r for r in log if r["step"] == "convert" and r["result"] == "ok"]
        want = {r["take"]: r["out"] for r in rows if any(r["take"].startswith(d.rstrip("/") + "/") for d in a.folders)}
        if not a.backup: sys.exit("swap refused: name the folder(s) holding a verified copy of every original with --backup")
        missing = []
        for src in want:
            n, s = os.path.basename(src), os.path.getsize(src)
            cands = [os.path.join(root, n) for b in a.backup for root, _, fs in os.walk(b) if n in fs]
            same = [c for c in cands if os.path.getsize(c) == s]
            if not same or md5(src) not in {md5(c) for c in same}: missing.append(src)
        if missing: sys.exit(f"swap refused: no verified copy (same size and MD5) of {len(missing)} originals, e.g. {missing[:3]}")
        for src, out in want.items():
            if not os.path.exists(out): note({"step": "swap", "take": src, "result": "skip, no staged file"}); continue
            os.remove(src); shutil.copy2(out, src)   # the original goes first (full drives); its verified copy is elsewhere
            if not filecmp.cmp(out, src, shallow=False): note({"step": "swap", "take": src, "result": "FAILED, the copy differs from the staged file"}); continue
            os.remove(out); note({"step": "swap", "take": src, "result": "swapped", "frames": frames(src)})
    else:
        for d in a.folders:
            px = os.path.join(d, "Proxy"); os.makedirs(px, exist_ok=True)
            for src in takes(d):
                name = os.path.splitext(os.path.basename(src))[0] + ".mov"; st = os.path.join(a.stage, "proxies", os.path.basename(d.rstrip("/")) + "__" + name); os.makedirs(os.path.dirname(st), exist_ok=True)
                if a.swap:
                    if os.path.exists(st):
                        if os.path.exists(os.path.join(px, name)): os.remove(os.path.join(px, name))
                        shutil.move(st, os.path.join(px, name)); note({"step": "proxy swap", "take": src, "result": "swapped"})
                    continue
                if not os.path.exists(st):
                    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a:0?", "-vf", "format=yuv420p",
                                        "-c:v", "h264_videotoolbox", "-profile:v", "main", "-b:v", "6M", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                                        "-c:a", "aac", "-b:a", "320k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", st + ".part.mov"], capture_output=True, text=True)
                    if r.returncode: note({"step": "proxy", "take": src, "result": "FAILED " + r.stderr[-200:]}); continue
                    os.replace(st + ".part.mov", st)
                fa, fb = frames(src), frames(st); note({"step": "proxy", "take": src, "frames": [fa, fb], "result": "ok" if abs(fa - fb) <= 1 else "CHECK"})
    bad = [r for r in log if r["result"] not in ("ok", "swapped") and not r["result"].startswith("skip")]
    print("done |", len(log), "rows | needing a look:", len(bad))
if __name__ == "__main__": main()
