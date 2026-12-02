#!/usr/bin/env python3
"""Tag clips as Apple Log / Rec. 2020 inside a COPY of a Premiere Pro project. No Premiere bridge, no MCP.

Premiere keeps "Override Media Color Space" on each clip's VideoStream in the project file:
  <OverriddenColorSpace>{"baseColorProfile":{"colorProfileData":"AQAAAP////8=",
      "colorProfileName":"9,1050,0,Full,RGB,32f,Scene-Referred"},"baseProfileType":1}</OverriddenColorSpace>
  <IsColorSpacOverridden>true</IsColorSpacOverridden>
9,1050 is Premiere's code for Apple Log / Rec. 2020 (primaries 9 = Rec.2020, transfer 1050 = Apple Log).
Each <Media> block names its file (<FilePath>) and points at its VideoStream (<VideoStream ObjectRef="N"/>).
This script sets those two lines on every clip whose file is under one of the given folders (or is one of the
given files) and writes the result to "<project> - Apple Log.prproj" beside the original. The original is never
written. Everything else in the file is kept byte for byte.

Save and close the project in Premiere first (Premiere would overwrite the copy's source on its next save
otherwise), then open the new copy.

    python3 tag_premiere_project.py PROJECT.prproj FOLDER_OR_FILE... [--out NEW.prproj] [--dry]
"""
import argparse, gzip, html, os, re, sys

APPLE_LOG = ('{"baseColorProfile":{"colorProfileData":"AQAAAP////8=",'
             '"colorProfileName":"9,1050,0,Full,RGB,32f,Scene-Referred"},"baseProfileType":1}')

def load(path):
    raw = open(path, "rb").read()
    if raw[:2] == b"\x1f\x8b": return gzip.decompress(raw).decode("utf-8"), True
    return raw.decode("utf-8"), False

def wanted(path, targets):
    p = os.path.realpath(path)
    return any(p == t or p.startswith(t.rstrip("/") + "/") for t in targets)

def tag(text, targets):
    tagged, skipped = [], []
    for m in re.finditer(r"<Media [^>]*>(.*?)</Media>", text, re.S):
        body = m.group(1)
        fp = re.search(r"<FilePath>(.*?)</FilePath>", body)
        vs = re.search(r'<VideoStream ObjectRef="(\d+)"/>', body)
        if not fp or not vs: continue
        path = html.unescape(fp.group(1))
        if not wanted(path, targets): skipped.append(path); continue
        tagged.append((path, vs.group(1)))
    done = []
    for path, ref in tagged:
        m = re.search(r'(<VideoStream ObjectID="%s"[^>]*>)(.*?)(</VideoStream>)' % ref, text, re.S)
        if not m: sys.exit(f"no VideoStream {ref} for {path}: the project file is not in the expected shape, nothing written")
        head, body, tail = m.groups()
        indent = (re.search(r"\n(\s*)<", body) or re.search(r"(\s*)", "\t\t")).group(1)
        if "<OverriddenColorSpace>" in body:
            body = re.sub(r"<OverriddenColorSpace>.*?</OverriddenColorSpace>", "<OverriddenColorSpace>" + APPLE_LOG + "</OverriddenColorSpace>", body, flags=re.S)
        else:
            body = "\n" + indent + "<OverriddenColorSpace>" + APPLE_LOG + "</OverriddenColorSpace>" + body
        if "<IsColorSpacOverridden>" in body:
            body = re.sub(r"<IsColorSpacOverridden>.*?</IsColorSpacOverridden>", "<IsColorSpacOverridden>true</IsColorSpacOverridden>", body)
        else:
            body = "\n" + indent + "<IsColorSpacOverridden>true</IsColorSpacOverridden>" + body
        text = text[:m.start()] + head + body + tail + text[m.end():]
        done.append(os.path.basename(path))
    return text, done, skipped

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project"); ap.add_argument("targets", nargs="+")
    ap.add_argument("--out"); ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if not a.project.endswith(".prproj"): sys.exit("give a .prproj file")
    out = a.out or a.project[:-len(".prproj")] + " - Apple Log.prproj"
    if os.path.realpath(out) == os.path.realpath(a.project): sys.exit("refusing to write over the original project")
    targets = [os.path.realpath(os.path.expanduser(t)) for t in a.targets]
    text, gz = load(a.project)
    new, done, skipped = tag(text, targets)
    print(f"clips tagged Apple Log / Rec. 2020: {len(done)}")
    for n in done: print("  " + n)
    print(f"other clips left as they are: {len(skipped)}")
    if not done: sys.exit("nothing matched: check the folder you gave is where the converted Apple Log files are")
    # Read it back: every tagged stream must now carry the Apple Log override and the flag.
    check, _, _ = tag(new, targets)
    if check != new or new.count(APPLE_LOG) < len(done): sys.exit("read-back failed: not written")
    if a.dry: print("dry run: nothing written"); return
    data = new.encode("utf-8")
    open(out, "wb").write(gzip.compress(data) if gz else data)
    print("written:", out, "(the original is unchanged; open this copy in Premiere)")

if __name__ == "__main__": main()
