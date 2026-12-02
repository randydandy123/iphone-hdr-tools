#!/usr/bin/env python3
"""iPhone HDR (HLG, or PQ / Dolby Vision) to Apple Log / Rec.2020 files for Premiere .

The picture is not graded or tone mapped: each pixel is decoded back to the light the camera saw (BT.2100) and
written again with Apple's published Apple Log curve, the same curve Premiere 2026 uses for "Apple Log / Rec. 2020"
(OCIO builtin CURVE - APPLE_LOG_to_LINEAR). Colours stay in Rec.2020, as Apple Log is.

Light reference (ITU-R BT.2408): HLG 75% is diffuse white, 38% is an 18% grey card, so HLG scene light / 0.2650
is the reflectance Apple Log takes (grey 0.18 -> Apple Log code 0.488). PQ goes through the BT.2100 inverse OOTF
for a 1000-nit display, where 203 nits lands on the same diffuse white.

  convert  every HDR take in the folders -> OUT/<folder name>/<same name>.mov. SDR takes are skipped.
           HEVC 10-bit by default (about the source's size), --prores for ProRes 422 HQ (about 8x bigger).
           Each output is checked: same frame count, 10-bit, Rec.2020, sound kept. The originals are never touched.
  chart    builds a test chart with known values, converts it, and checks every patch against the formula.

    python3 hdr_to_applelog.py convert FOLDER_OR_FILE... --out DIR [--prores]
    python3 hdr_to_applelog.py chart --out DIR
Log: OUT/hdr_to_applelog_log.json"""
import argparse, json, math, os, struct, subprocess, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
HLG_A, HLG_B, HLG_C = 0.17883277, 0.28466892, 0.55991073
AL = dict(R0=-0.05641088, Rt=0.01, c=47.28711236, beta=0.00964052, gamma=0.08550479, delta=0.69336945)

def hlg_inv(v):                      # HLG signal -> scene light 0..1 (BT.2100 inverse OETF)
    v = min(max(v, 0.0), 1.0)
    return v * v / 3.0 if v <= 0.5 else (math.exp((v - HLG_C) / HLG_A) + HLG_B) / 12.0
def hlg_oetf(e):                     # scene light -> HLG signal (only for the test chart)
    e = min(max(e, 0.0), 1.0)
    return math.sqrt(3 * e) if e <= 1 / 12 else HLG_A * math.log(12 * e - HLG_B) + HLG_C
E_WHITE = hlg_inv(0.75)              # 0.2650, BT.2408 diffuse white
def apple_log(r):                    # reflectance -> Apple Log code value 0..1 (Apple Log Profile white paper)
    if r >= AL["Rt"]: p = AL["gamma"] * math.log2(r + AL["beta"]) + AL["delta"]
    elif r >= AL["R0"]: p = AL["c"] * (r - AL["R0"]) ** 2
    else: p = 0.0
    return min(max(p, 0.0), 1.0)
def hlg_to_log(v): return apple_log(hlg_inv(v) / E_WHITE)
def pq_eotf(v):                      # PQ signal -> display light, 1.0 = 10000 nits
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    p = min(max(v, 0.0), 1.0) ** (1 / m2)
    return (max(p - c1, 0.0) / (c2 - c3 * p)) ** (1 / m1)

def write_luts(d):
    os.makedirs(d, exist_ok=True)
    one = os.path.join(d, "hlg_to_applelog.cube")
    if not os.path.exists(one):
        n = 16384
        with open(one, "w") as f:
            f.write("TITLE \"HLG Rec.2020 to Apple Log Rec.2020 (BT.2408 white)\"\nLUT_1D_SIZE %d\n" % n)
            for i in range(n):
                p = hlg_to_log(i / (n - 1)); f.write("%.7f %.7f %.7f\n" % (p, p, p))
    three = os.path.join(d, "pq_to_applelog.cube")
    if not os.path.exists(three):
        n = 65
        with open(three, "w") as f:
            f.write("TITLE \"PQ Rec.2020 to Apple Log Rec.2020 (BT.2100 inverse OOTF, 1000 nit)\"\nLUT_3D_SIZE %d\n" % n)
            for b in range(n):
                for g in range(n):
                    for r in range(n):
                        fd = [pq_eotf(x / (n - 1)) * 10 for x in (r, g, b)]          # 1.0 = 1000 nits
                        yd = 0.2627 * fd[0] + 0.6780 * fd[1] + 0.0593 * fd[2]
                        k = yd ** (1 / 1.2 - 1) if yd > 0 else 0.0
                        f.write("%.7f %.7f %.7f\n" % tuple(apple_log(min(x * k, 1.0) / E_WHITE) for x in fd))
    return one, three

def probe(p, entries, stream="v:0"):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", entries, "-of", "csv=p=0", p], capture_output=True, text=True)
    return r.stdout.strip().split("\n")[0].split(",") if r.stdout.strip() else [""]
def frames(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", p], capture_output=True, text=True)
    return int((r.stdout.split() or ["0"])[0].split(",")[0] or 0)
def takes(paths):
    for p in paths:
        if os.path.isfile(p): yield p
        else:
            for f in sorted(os.listdir(p)):
                if not f.startswith("._") and f.lower().endswith((".mov", ".mp4")): yield os.path.join(p, f)

def hevc_rate(src):
    """40 Mb/s for 1080p at 30 fps, scaled by pixels and frame rate. Measured on a real 1080p iPhone HLG take: against
    Apple's formula 20 Mb/s left a median error of 2.2 of 1023, 40 Mb/s 1.05, 80 Mb/s 0.96 (ProRes 0.67)."""
    w, hgt, fr = (probe(src, "stream=" + k)[0] for k in ("width", "height", "r_frame_rate"))
    try: n, d = fr.split("/"); fps = float(n) / float(d)
    except Exception: fps = 30.0
    px = (int(w or 1920) * int(hgt or 1080)) / (1920 * 1080)
    return int(40_000_000 * max(px, 1.0) * max(fps / 30.0, 1.0))

def encode(src, out, lut, prores, is3d):
    chain = ("scale=in_color_matrix=bt2020:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+bitexact,format=gbrp16le,"
             + ("lut3d=file='%s':interp=tetrahedral" if is3d else "lut1d=file='%s':interp=linear") % lut
             + ",scale=out_color_matrix=bt2020:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int+bitexact,format="
             + ("yuv422p10le" if prores else "p010le")
             + ",setparams=range=tv:color_primaries=bt2020:color_trc=unknown:colorspace=bt2020nc")   # the frames' own tags win over -color_* options
    v = (["-c:v", "prores_ks", "-profile:v", "3", "-vendor", "apl0"] if prores else
         ["-c:v", "hevc_videotoolbox", "-profile:v", "main10", "-tag:v", "hvc1",
          "-b:v", str(hevc_rate(src))])
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a?", "-map_metadata", "0",
           "-fps_mode", "passthrough", "-vf", chain, *v,
           "-color_primaries", "bt2020", "-colorspace", "bt2020nc", "-color_trc", "unknown", "-color_range", "tv",
           "-c:a", "copy", "-movflags", "+use_metadata_tags+faststart", out]
    return subprocess.run(cmd, capture_output=True, text=True)

def png16(path, w, h, px):           # px: list of rows of (r,g,b) 0..65535, written as a 16-bit RGB PNG
    raw = b"".join(b"\x00" + b"".join(struct.pack(">HHH", *c) for c in row) for row in px)
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))

def chart(a, lut1):
    """Known HLG values in, measured Apple Log values out, through the same pipe as a real take."""
    d = os.path.join(a.out, "chart"); os.makedirs(d, exist_ok=True)
    grey = [i / 16 for i in range(17)] + [0.38, 0.75]                       # 0 to 100% HLG, plus grey card and white
    cols = [(0.75, 0.2, 0.2), (0.2, 0.75, 0.2), (0.2, 0.2, 0.75), (0.6, 0.45, 0.3)]
    patches = [(g, g, g) for g in grey] + cols
    S = 64; w = S * len(patches); h = S
    row = [tuple(int(round(c * 65535)) for c in p) for p in patches for _ in range(S)]
    png16(os.path.join(d, "chart.png"), w, h, [row] * h)
    hlg = os.path.join(d, "chart_hlg.mov")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-loop", "1", "-i", os.path.join(d, "chart.png"), "-t", "1", "-r", "30",
                    "-vf", "scale=out_color_matrix=bt2020:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int+bitexact,format=yuv422p10le,"
                    "setparams=range=tv:color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc",
                    "-c:v", "prores_ks", "-profile:v", "3", "-color_primaries", "bt2020", "-colorspace", "bt2020nc", "-color_trc", "arib-std-b67", hlg], check=True)
    if probe(hlg, "stream=color_transfer")[0] != "arib-std-b67": sys.exit("chart: the HLG chart lost its HLG label")
    out = os.path.join(d, "chart_applelog.mov")
    r = encode(hlg, out, lut1, a.prores, False)
    if r.returncode: sys.exit(r.stderr)
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", out, "-frames:v", "1", "-vf",
                          "scale=in_color_matrix=bt2020:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+bitexact,format=gbrp16le",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    plane = w * h * 2
    def at(ch, x): return struct.unpack_from("<H", raw, ch * plane + (h // 2 * w + x) * 2)[0] / 65535
    worst, rows = 0.0, []
    for i, p in enumerate(patches):
        x = i * S + S // 2
        got = (at(2, x), at(0, x), at(1, x))                                   # gbrp planes are G, B, R
        want = tuple(hlg_to_log(c) for c in p)
        err = max(abs(g - wv) for g, wv in zip(got, want)) * 1023
        worst = max(worst, err); rows.append({"hlg": p, "apple_log_want": [round(x, 4) for x in want], "got": [round(x, 4) for x in got], "err_10bit_codes": round(err, 2)})
    for rr in rows: print(rr)
    tags = [probe(out, "stream=" + k)[0] for k in ("color_primaries", "color_space", "color_transfer")]   # one at a time: ffprobe keeps its own field order
    print("chart tags:", tags)
    ok = worst <= 3 and tags[:2] == ["bt2020", "bt2020nc"] and tags[2] in ("", "unknown")
    print(f"chart: worst error {worst:.2f} of 1023 codes -> {'PASS' if ok else 'FAIL'} (grey card 0.38 HLG -> {hlg_to_log(0.38):.3f}, white 0.75 -> {hlg_to_log(0.75):.3f})")
    return ok

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("step", choices=("convert", "chart")); ap.add_argument("paths", nargs="*")
    ap.add_argument("--out", required=True); ap.add_argument("--prores", action="store_true")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    lut1, lut3 = write_luts(os.path.join(HERE, "luts"))
    if a.step == "chart": sys.exit(0 if chart(a, lut1) else 1)
    logp = os.path.join(a.out, "hdr_to_applelog_log.json"); log = json.load(open(logp)) if os.path.exists(logp) else []
    def note(row): log.append(row); print(row, flush=True); json.dump(log, open(logp, "w"), indent=1)
    for src in takes(a.paths):
        tr = probe(src, "stream=color_transfer")[0]
        if tr not in ("arib-std-b67", "smpte2084"): note({"take": src, "result": f"skip, not HDR ({tr or 'no tag'})"}); continue
        out = os.path.join(a.out, os.path.basename(os.path.dirname(src)), os.path.splitext(os.path.basename(src))[0] + ".mov")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if not os.path.exists(out):
            r = encode(src, out + ".part.mov", lut3 if tr == "smpte2084" else lut1, a.prores, tr == "smpte2084")
            if r.returncode: note({"take": src, "result": "FAILED " + r.stderr[-300:]}); continue
            os.replace(out + ".part.mov", out)
        fa, fb = frames(src), frames(out)
        pf, pr, mx, ot = (probe(out, "stream=" + k)[0] for k in ("pix_fmt", "color_primaries", "color_space", "color_transfer"))
        au_in, au_out = probe(src, "stream=codec_name", "a:0")[0], probe(out, "stream=codec_name", "a:0")[0]
        good = (abs(fa - fb) <= 1 and "10" in pf and pr == "bt2020" and mx == "bt2020nc"
                and ot in ("", "unknown") and (au_out or not au_in))      # an HLG or PQ tag left on the file makes Premiere read it as HDR again
        note({"take": src, "out": out, "from": tr, "frames": [fa, fb], "pix_fmt": pf, "primaries": pr, "transfer_tag": ot or "unknown", "audio": au_out, "result": "ok" if good else "CHECK"})
    bad = [r for r in log if r["result"] != "ok" and not r["result"].startswith("skip")]
    print("done |", len(log), "rows | needing a look:", len(bad))

if __name__ == "__main__": main()
