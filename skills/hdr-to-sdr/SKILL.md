---
name: hdr-to-sdr
description: Converts iPhone HDR video (HLG, or Dolby Vision / PQ) into normal SDR Rec.709 files using Apple's own conversion, so clips look exactly as they do on the phone, then can swap them in place and remake DaVinci Resolve proxies. Use when iPhone clips look washed out, grey, too bright or blown out in Resolve, Premiere or another editor, or someone says "fix the HDR", "convert the HDR to SDR", "the iPhone clips look washed out". Runs on a Mac (AVFoundation, Xcode command line tools, ffmpeg). Not for grading (use hdr-to-apple-log), for footage already in SDR, or for edited exports.
license: MIT
---

# iPhone HDR to SDR

**The fix happens to the file, once, when the footage comes in, not in the editor.** An iPhone films HDR: a picture with far more brightness range than normal video. Editors that read it as-is show it too bright and grey. Apple can convert it to normal video exactly the way the phone displays it. This skill runs Apple's conversion on every HDR clip, checks each one, and (optionally, with a verified backup) puts the converted file in the original's place under the same name, so every project that uses the folder gets the right picture.

Scripts (in `${CLAUDE_SKILL_DIR}/scripts/`, run with `python3`; need `ffmpeg`, `ffprobe` and Xcode's `swiftc`):
- `hdr_to_sdr.py`: the three steps below.
- `sdr.swift`: Apple's conversion (AVFoundation export through a Rec.709 video composition; the phone's rotation is baked in). Built by the script on first use.
- `grab.swift`: one frame of a clip exactly as Apple shows it, for a look check (`swiftc -O -o grab grab.swift; ./grab CLIP SECONDS OUT.png`). Its frames carry a BT.2020 profile: match them to sRGB (`sips -m "/System/Library/ColorSync/Profiles/sRGB Profile.icc" OUT.png`) before measuring, or the reference reads grey and a wrong fix passes.
- `label.swift`: a labelled side-by-side comparison sheet (`label OUT.jpg IMG1 "label 1" IMG2 "label 2" ...`).

What the conversion keeps: every frame, the length, the sound (re-encoded to AAC), Apple's creation date. It drops `creation_time` in the file header. The HEVC preset gives about the source's size; ProRes 422 is about 16 times bigger.

## The steps

1. **Convert** (nothing in the source folder changes):
   `python3 ${CLAUDE_SKILL_DIR}/scripts/hdr_to_sdr.py convert FOLDER... --stage ~/Movies/SDR-stage`
   Every clip whose transfer is HLG (`arib-std-b67`) or PQ (`smpte2084`) is converted into the stage folder; SDR clips are skipped. Each result is checked: same frame count (one frame of slack), Rec.709 transfer, sound kept. A row that says CHECK is looked at before going on. About 10 seconds per minute of footage on Apple Silicon. Stage on a disk with room.
2. **Swap** (optional, only with a verified copy of every original):
   `python3 ${CLAUDE_SKILL_DIR}/scripts/hdr_to_sdr.py swap FOLDER... --stage DIR --backup <folder with the originals>`
   It refuses unless every original has a copy with the same name, size and MD5 under a `--backup` folder. The original is removed first and the converted file copied in and compared byte for byte, so a nearly full drive still works. Same path, same name: editing projects relink by themselves. Skip this step to keep the SDR files beside the originals instead.
3. **Proxies** (DaVinci Resolve users whose old proxies were made from the HDR files):
   `python3 ${CLAUDE_SKILL_DIR}/scripts/hdr_to_sdr.py proxies FOLDER... --stage DIR`, then the same with `--swap`.
   Made with ffmpeg in Resolve's own proxy format (H.264 Main, about 6 Mb/s, Rec.709, AAC 320k, same name `.mov` in `Proxy/`), checked frame for frame, then put over the old ones.

Every step writes `hdr_to_sdr_log.json` in the stage folder.

## Then, in DaVinci Resolve (scripting needs Resolve Studio)

1. Every swapped clip in the media pool: `UnlinkProxyMedia()`, then `ReplaceClip(<same path>)`. Resolve reads the new file: Input Color Space goes from Rec.2100 HLG to Rec.709.
2. Remove any earlier HDR colour fix on the timelines (a CDL or LUT added to tame the HDR clips). No colour correction goes on: the files are already right.
3. `LinkProxyMedia(<Proxy/name.mov>)` on every clip, then save.
4. Check: Resolve's own frame (`ExportCurrentFrameAsStill`) beside the file's frame read by ffmpeg, both as Rec.709. They should match.

In Premiere or Final Cut, nothing more is needed: import the files, or let the project relink after a swap.

## Why not fix it inside the editor

Tested in DaVinci Resolve:
- A per-clip CDL (slope 0.92, power 1.3, saturation 1.05) fixed the brightness but left the colours grey: BT.2020 colours shown as Rec.709, saturation 18 against Apple's 27. A check had passed only because the reference frames were read without their BT.2020 profile. Always read a reference with its colour profile (`grab.swift` keeps it).
- Resolve's own colour management (automatic, DaVinci and Simple tone mapping, SDR 100 and HDR 1000) left the clips about 26% brighter and greyer than Apple's look; automatic blew them out.
- A LUT on media pool clips cannot be set by script.

## Rules

1. Never swap without a verified copy of every original. The script refuses; never work around it.
2. Convert when footage comes in, for the whole shoot, before anyone edits.
3. Never apply a CDL, LUT or colour management for HDR on converted clips.
4. Check free space on the footage drive before each step.
5. Report in one plain sentence: what was converted, how many were skipped as SDR, where the originals are, and whether proxies were remade.
