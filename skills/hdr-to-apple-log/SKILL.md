---
name: hdr-to-apple-log
description: Converts iPhone HDR video (HLG, or Dolby Vision / PQ) into Apple Log / Rec.2020 files for colour grading in Adobe Premiere Pro, then tags the clips as Apple Log in Premiere, with no plugin or bridge needed. Use when someone wants to grade iPhone HDR footage like Apple Log, use an Apple Log LUT on HLG clips, or says "convert my iPhone HDR to Apple Log", "make it log for Premiere", "the HDR clips look washed out and I want to grade them". Runs on a Mac with ffmpeg. Not for clips already shot in Apple Log, SDR clips, or edited exports. For a finished normal-looking file with nothing to grade, use hdr-to-sdr instead.
license: MIT
---

# iPhone HDR to Apple Log (for Premiere Pro)

**What it does.** An iPhone films HDR by default: HLG, a bright, wide picture. Apple Log is the flat, grey "log" picture made for grading. This skill decodes each HDR clip back to the light the camera saw and writes it again with Apple's published Apple Log curve, so in Premiere the clip behaves like footage shot in Apple Log. It is not a look. With Premiere's colour management on, the clips look close to the phone's own picture until they are graded.

The conversion happens to the file, once, on the Mac. The originals are never changed: the Log copies are written to a separate folder under the same names.

Scripts (in `${CLAUDE_SKILL_DIR}/scripts/`, run with `python3`, need `ffmpeg` and `ffprobe` on the PATH, nothing else):
- `hdr_to_applelog.py`: the chart check and the conversion. It writes its two lookup tables into `scripts/luts/` on first run.
- `tag_premiere_project.py`: tags the converted clips as Apple Log in a copy of a Premiere project file. Nothing else needed.
- `premiere_tag_applelog.jsx`: the same, live inside an open Premiere, for people who already run a Premiere bridge.

## The steps

1. **Chart check** (a few seconds; proves the conversion on this Mac before any footage):
   `python3 ${CLAUDE_SKILL_DIR}/scripts/hdr_to_applelog.py chart --out ~/Movies/AppleLog`
   It builds a 23-patch HLG test chart with known values, converts it exactly like a real clip, reads every patch back and compares it with Apple's formula. PASS means every patch is within 3 of 1023 steps (typically about 1.2) and the file is labelled Rec.2020 with no HDR label left on it. A FAIL stops the run.
2. **Convert** (nothing in the source folder changes):
   `python3 ${CLAUDE_SKILL_DIR}/scripts/hdr_to_applelog.py convert FOLDER_OR_FILE... --out ~/Movies/AppleLog`
   Every HLG or PQ clip becomes `OUT/<its folder>/<same name>.mov`; SDR clips are skipped. HEVC 10-bit by default at 40 Mb/s for 1080p 30 fps (scaled up for 4K and 60 fps), about 4 to 5 times an iPhone file's size. `--prores` writes ProRes 422 HQ, closest to the formula and larger again. Check free disk space first. Each file is checked: same frame count, 10-bit, Rec.2020, no HLG or PQ label, sound kept. Any row marked CHECK is looked at before going on. The phone's rotation is baked in and the creation date kept. A 6-minute 1080p clip converts in about a minute and a half on an Apple Silicon Mac.
3. **In Premiere.** Pick one of three routes, best first:
   - **A. Project file, no bridge (works for everyone).** Import the `--out` folder into the project, save, and close the project in Premiere. Then:
     `python3 ${CLAUDE_SKILL_DIR}/scripts/tag_premiere_project.py PROJECT.prproj ~/Movies/AppleLog`
     It writes `PROJECT - Apple Log.prproj` beside the original with every clip from that folder set to Apple Log / Rec. 2020, and lists them. The original project is never written. Open the copy. `--dry` lists what it would tag without writing. Tested on Premiere 2026 and 2027 project formats.
   - **B. Live, through a Premiere bridge** (for people who already run a Premiere MCP server or similar that executes ExtendScript): import the folder, then run `premiere_tag_applelog.jsx` with `__FOLDER__` replaced by the `--out` folder and `__SEED__` by `${CLAUDE_SKILL_DIR}/assets`. It opens a temporary copy of `assets/applelog-seed.prproj` beside the open project, copies its one clip's Apple Log colour space onto every clip from that folder, closes and deletes the copy, and lists each clip's colour space. The copy matters: a newer Premiere upgrades a project's format and saves it on open, which would otherwise change the shipped seed. The seed's own video file does not need to be found. The script uses `return` because most bridges wrap code in a function; if yours runs it at top level, wrap the body in `(function(){ ... })()`.
   - **C. By hand:** select the clips, right-click, Modify, Interpret Footage, Color Management, Override Media Color Space: Apple Log / Rec. 2020.

   Every route must end with each clip reading `Apple Log/Rec. 2020`. Then turn on sequence colour management (Rec.709 output for social media) so Premiere shows the Log clips normally, or put a creative Apple Log LUT on an adjustment layer. Not both.

### How the tag is written

Premiere's scripting can copy a colour space from one clip to another but cannot create one by name: `setOverrideColorSpace()` refuses a string or a number, and `getOverrideColorSpaceList()` fails in Premiere 26.5 and 27.0. In the project file an override is stored on the clip's VideoStream as `<OverriddenColorSpace>{"baseColorProfile":{"colorProfileData":"AQAAAP////8=","colorProfileName":"9,1050,0,Full,RGB,32f,Scene-Referred"},"baseProfileType":1}</OverriddenColorSpace>` plus `<IsColorSpacOverridden>true</IsColorSpacOverridden>`. The name is Premiere's code for primaries, transfer and matrix: 9 is Rec.2020 and 1050 is Apple Log. Route A writes exactly those two lines on each matching clip's VideoStream in a copy of the project. Route B cannot write a colour space by name from a script, so it copies one from the seed, a tiny project written that way once; if the seed ever reads anything other than Apple Log, it stops.

Other codes found the same way, for anyone adapting this to another camera: 1070,1050 Apple Log / Wide Gamut; 9,1001 Sony S-Log3 / Rec.2020; 9,1065 Fujifilm F-Log; 9,1070 Leica L-Log; 9,1075 Nikon N-Log; 1055,1055 DJI D-Log / D-Gamut; 1060,1060 RED Log3G10 / Wide Gamut; 1040,1040 ARRI LogC3; 1041,1041 ARRI LogC4.

## How the numbers are set

- HLG is decoded to scene light (ITU-R BT.2100). Diffuse white is HLG 75% and an 18% grey card HLG 38% (ITU-R BT.2408), so grey lands at Apple Log 0.489 and white at 0.695.
- PQ (HDR10, Dolby Vision) is decoded to nits and taken back to scene light through BT.2100's inverse OOTF for a 1000-nit display; 203 nits lands on the same white as HLG 75%. Most iPhone Dolby Vision files are HLG underneath and take the HLG route.
- The Apple Log curve constants are Apple's, from the Apple Log Profile white paper; Premiere carries the same curve (`CURVE - APPLE_LOG_to_LINEAR` in its OpenColorIO config).
- Black sits at Apple Log 0.15 and the brightest HLG value at 0.858, so nothing the phone kept is clipped.

## Measured on a real clip

A 5:46 1080p iPhone HLG clip, 10,407 frames:
- Pixels against Apple's formula, same frame, full resolution: ProRes median 0.67 of 1023; HEVC at 20 Mb/s 2.2, at 40 Mb/s 1.05, at 80 Mb/s 0.96 (hence the 40 Mb/s default).
- Premiere 26.5 and 27.0 read the tagged clip as `Apple Log/Rec. 2020`, with the seed opened from a different folder than it was made in. Its frame in a Rec.709 sequence, beside the phone's own picture (Apple's AVFoundation): correlation 0.984, Premiere about 20% brighter and slightly less saturated. Premiere's default Log to Rec.709 sits close to the phone; the grade takes it from there.

## Rules

1. Never overwrite or move the originals. Apple Log copies live in their own folder.
2. Run the chart check first on a new Mac or after an ffmpeg update. A FAIL stops the run.
3. No other HDR conversion, LUT or colour fix on these clips beyond the Apple Log interpretation and the grade.
4. Test in a throwaway Premiere project, never in someone's working project.
5. Report in one plain sentence: how many clips were converted, how many skipped as SDR, where the Log copies are, and whether the Premiere step is done.

## Not yet known

Whether Premiere detects a real iPhone Apple Log recording by itself through a marker Apple writes into the file. If you have one, compare its `ffprobe` colour labels with these files and open an issue.
