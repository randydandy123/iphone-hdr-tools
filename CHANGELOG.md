# Changelog

Every release raises `version` in `.claude-plugin/plugin.json`. Installed copies only update when that number changes.

## 1.0.2 (2026-12-02)

- README: what using it looks like, step by step, and installing by asking Claude. No code changes.

## 1.0.1 (2026-12-02)

- README: which skill for which editor, and how to use each with DaVinci Resolve, Premiere Pro and Final Cut Pro. No code changes.

## 1.0.0 (2026-12-02)

- `hdr-to-apple-log`: iPhone HLG / PQ to Apple Log / Rec.2020 with Apple's published curve and BT.2408 light levels. 23-patch chart self-check. HEVC 10-bit (40 Mb/s per 1080p 30 fps) or ProRes 422 HQ. Premiere tagging with no bridge: `tag_premiere_project.py` writes Premiere's Apple Log override (code 9,1050) into a copy of the project. Optional live tagging through a Premiere bridge and a seed project, opened as a temporary copy. Tested on Premiere 26.5 and 27.0.
- `hdr-to-sdr`: iPhone HLG / PQ to SDR Rec.709 with Apple's own AVFoundation conversion. Checked swap in place against a verified backup, DaVinci Resolve proxies remade in Resolve's format.
