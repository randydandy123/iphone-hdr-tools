# iPhone HDR Tools

Two Claude Code skills that fix iPhone HDR footage for editing, on a Mac. They work for **DaVinci Resolve, Premiere Pro, Final Cut Pro and any other editor**.

iPhones film HDR (HLG) by default. Dropped into an editor as-is, the clips look washed out, grey or blown out. These skills fix the file once, on the Mac, before editing, instead of patching it inside the editor. The fixed files open in any editor.

## Which one do I need?

| You want | Skill | Editors |
|---|---|---|
| **Normal-looking clips**, exactly like on the phone, with nothing to grade | `hdr-to-sdr` | **DaVinci Resolve**, Premiere Pro, Final Cut Pro, CapCut, any editor |
| **Flat Log clips to colour grade**, or to use Apple Log LUTs on | `hdr-to-apple-log` | **Premiere Pro** (tagged for you). The files also work in DaVinci Resolve, where you set the colour space by hand (see below). |

Not sure? Use `hdr-to-sdr`. It is the one most people want.

## Install

You need a Mac and [Claude Code](https://claude.com/claude-code), in the terminal or in the Code tab of the Claude desktop app. It does not work in a normal claude.ai chat, because it has to reach the video files on your Mac.

**The easy way:** paste this page's link into Claude Code and say *"install this plugin"*. Claude runs the install for you.

**Or type the two lines yourself:**

```text
/plugin marketplace add randydandy123/iphone-hdr-tools
/plugin install iphone-hdr-tools@iphone-hdr-tools
```

Either way, it works from your next new session. To update later: `/plugin marketplace update iphone-hdr-tools`.

## What it looks like

Nothing new appears on your screen: no window, no button, no menu. The plugin teaches Claude a new skill, and you keep chatting as usual.

1. **Install once** (above).
2. **Ask in plain words**, for example:
   - *"fix the HDR clips in ~/Movies/shoot, make them SDR for DaVinci"*
   - *"convert the iPhone clips in ~/Movies/shoot to Apple Log for Premiere"*
3. **Claude works on your Mac.** In the chat you see it:
   - run a quick test on a made-up test picture first (a few seconds) and say it passed, which proves the conversion works on your Mac;
   - ask your permission before it runs a command, the same "Allow?" prompts you already know;
   - convert the clips and list each one, converted or skipped because it was already normal.
4. **Fixed clips land in a new folder.** Claude ends with one plain sentence, for example: *"12 clips converted, 3 skipped as already normal, the fixed copies are in ~/Movies/SDR-stage."* Your original clips are untouched. Import the new ones into your editor.

## Requirements

- macOS on Apple Silicon (tested on macOS 15).
- `ffmpeg` and `ffprobe`, a free video tool (`brew install ffmpeg`). If it is missing, Claude tells you and can install it for you.
- `python3` (comes with the Mac's developer tools; no extra packages).
- For `hdr-to-sdr`: Xcode command line tools (`xcode-select --install`), for Apple's conversion.

That is all. No editor plugin is needed for either skill.

## Using it with DaVinci Resolve

**`hdr-to-sdr` (recommended for Resolve).** Claude converts every HDR clip in the folder with Apple's own conversion, so the clips look exactly as they do on the phone. Then either:

- **Import the new SDR files** into Resolve. Works in the free Resolve and in Studio. Nothing to set: Resolve reads them as normal Rec.709.
- **Or swap them in place**, if you already started editing with the HDR files. The skill puts each SDR file where its original was, under the same name, but only after it has checked that every original has a backup copy (same size and MD5). Then relink in Resolve. If Resolve made proxies from the HDR files, the skill remakes them in Resolve's own proxy format. With Resolve **Studio**, Claude can also do the relink and proxy step inside Resolve by script.

Don't add any HDR fix in Resolve on top (no CDL, LUT or HDR colour management on these clips): the files are already right. We tested the fixes inside Resolve first: CDLs and Resolve's own tone mapping all came out greyer or brighter than Apple's look.

**`hdr-to-apple-log` in Resolve.** The converted files are standard Apple Log / Rec.2020, so Resolve can grade them like real Apple Log footage. The skill does not tag them inside Resolve for you yet: select the clips in the media pool, right-click, Input Color Space, Apple Log. (Automatic tagging is Premiere only for now.)

## Using it with Premiere Pro

**`hdr-to-sdr`.** Import the SDR files, or let the project relink after a swap. Nothing to set.

**`hdr-to-apple-log`.** Claude converts the clips to Apple Log, then tags them as Apple Log in your project so you don't click through every clip:

1. Import the converted folder into your project, save, and close the project.
2. Claude writes a **copy** of your project, `<project> - Apple Log.prproj`, with every converted clip set to "Apple Log / Rec. 2020". Your original project is never changed.
3. Open the copy. Turn on sequence colour management (Rec.709 output for social media) so the Log clips look normal, or put an Apple Log LUT on an adjustment layer. Not both.

Tested on Premiere Pro 2026 (26.5) and 2027 (27.0). If you already run a Premiere bridge (an MCP server such as [Adobe_Premiere_Pro_MCP](https://github.com/hetpatel-11/Adobe_Premiere_Pro_MCP)), the skill can also tag clips live in the open project instead. You don't need one.

## Using it with Final Cut Pro or anything else

Use `hdr-to-sdr` and import the SDR files. Nothing to set.

## How it works

**`hdr-to-sdr`** runs Apple's own AVFoundation conversion, the same one the phone uses to show the clip on a normal screen. Every result is checked: same number of frames, Rec.709, sound kept. HEVC output is about the original's size.

**`hdr-to-apple-log`** decodes each HLG pixel back to the light the camera saw (ITU-R BT.2100, with BT.2408's white and grey levels) and writes it again with Apple's published Apple Log curve, the same curve Premiere and Resolve use for Apple Log. Colours stay in Rec.2020. A 23-patch test chart proves the conversion on your Mac before any footage is touched (every patch within 3 of 1023 steps; typically 1.2). For Premiere, the tag is Premiere's own "Override Media Color Space: Apple Log / Rec. 2020" setting (internal code `9,1050`), written onto each converted clip in a copy of the project file.

Measured on a real 6-minute iPhone clip: the Apple Log pixels match Apple's formula within about 1 step of 1023, and Premiere's Rec.709 view of the tagged clip correlates 0.984 with the phone's own picture.

**Your originals are never changed**, unless you ask `hdr-to-sdr` to swap them in place, and it only does that after verifying a backup of every original.

Nothing else we found turns iPhone HLG into Apple Log, or tags clips as Apple Log in a Premiere project automatically.

## Test

```bash
./tests/run.sh
```

Runs both skills on a synthetic HLG chart in a temporary folder (the Apple Log chart check in HEVC and ProRes, and an SDR conversion) and tags a test Premiere project copy. Prints `all passed`.

## Contributing

Bug reports are welcome. Use the issue form and include the `ffprobe` line it asks for. Pull requests that fix a bug, add Resolve tagging for Apple Log, or add a camera's colour code are welcome; please run `./tests/run.sh` first and describe how you checked the result on real footage.

## License

MIT. See [LICENSE](LICENSE).
