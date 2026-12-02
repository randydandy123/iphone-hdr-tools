# iPhone HDR Tools

Two Claude Code skills that fix iPhone HDR footage for editing, on a Mac.

iPhones film HDR (HLG) by default. Dropped into an editor as-is, the clips look washed out, grey or blown out. These skills fix the file once, before editing, instead of patching it inside the editor:

| Skill | Turns iPhone HDR into | Use it when |
|---|---|---|
| `hdr-to-apple-log` | **Apple Log / Rec.2020**, tagged as Apple Log in your Premiere Pro project | You want to grade the footage, or use Apple Log LUTs, in Premiere |
| `hdr-to-sdr` | **SDR Rec.709** with Apple's own conversion, the exact look the phone shows | You want normal-looking clips with nothing to grade, in DaVinci Resolve or any editor |

Nothing else we found turns iPhone HLG into Apple Log, or tags clips as Apple Log in a Premiere project automatically.

## Install

In Claude Code:

```text
/plugin marketplace add randydandy123/iphone-hdr-tools
/plugin install iphone-hdr-tools@iphone-hdr-tools
```

Then ask in plain words: *"convert the iPhone clips in ~/Movies/shoot to Apple Log for Premiere"* or *"fix the HDR clips in this folder, make them SDR"*.

To update later: `/plugin marketplace update iphone-hdr-tools`.

## Requirements

- macOS on Apple Silicon (tested on macOS 15).
- `ffmpeg` and `ffprobe` (`brew install ffmpeg`).
- `python3` (no extra packages).
- For `hdr-to-sdr`: Xcode command line tools (`xcode-select --install`) for `swiftc`.
- For Premiere: Premiere Pro 2026 or 2027 (tested on 26.5 and 27.0). Nothing else: the clips are tagged in a copy of your project file. If you already run a Premiere bridge (an MCP server such as [Adobe_Premiere_Pro_MCP](https://github.com/hetpatel-11/Adobe_Premiere_Pro_MCP)), the skill can also tag clips live in the open project. Note that such bridges usually need Adobe's CEP debug mode, which relaxes Adobe's extension signature check; you don't need one for this plugin.
- For the Resolve proxy relink: DaVinci Resolve Studio (scripting).

## How it works

**`hdr-to-apple-log`** decodes each HLG pixel back to the light the camera saw (ITU-R BT.2100, with BT.2408's white and grey levels) and writes it again with Apple's published Apple Log curve, the same curve Premiere uses for its "Apple Log / Rec. 2020" colour space. Colours stay in Rec.2020. A 23-patch test chart proves the conversion on your Mac before any footage is touched (every patch within 3 of 1023 steps; typically 1.2).

To make Premiere treat the clips as Apple Log, the skill writes Premiere's own "Override Media Color Space: Apple Log / Rec. 2020" setting (internal code `9,1050`) onto each converted clip in a **copy** of your project file, `<project> - Apple Log.prproj`. Your original project is never written. Save and close the project first, then open the copy. People who already run a Premiere bridge can tag clips live instead, through a tiny seed project the skill ships.

Measured on a real 6-minute iPhone clip: the converted pixels match Apple's formula within about 1 step of 1023, and Premiere's Rec.709 view of the tagged clip correlates 0.984 with the phone's own picture.

**`hdr-to-sdr`** runs Apple's own AVFoundation conversion, so the result looks exactly like the phone. It can swap the converted files in place (only after verifying a backup of every original by MD5) and remake DaVinci Resolve proxies. We tried fixing HDR inside Resolve first (CDLs, Resolve's tone mapping); every route left the clips greyer or brighter than Apple's look.

Your originals are never modified unless you run the checked swap step of `hdr-to-sdr` with a verified backup.

## Test

```bash
./tests/run.sh
```

Runs both skills on a synthetic HLG chart in a temporary folder (the Apple Log chart check in HEVC and ProRes, and an SDR conversion) and tags a test Premiere project copy. Prints `all passed`.

## Contributing

Bug reports are welcome. Use the issue form and include the `ffprobe` line it asks for. Pull requests that fix a bug or add a camera's colour code are welcome; please run `./tests/run.sh` first and describe how you checked the result on real footage.

## License

MIT. See [LICENSE](LICENSE).
