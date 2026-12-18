# Media Checks

Twelve agent skills and a local MCP server for checking media before printing, uploading or sharing. Built by [Space Sheep Studio](https://justcompress.online/tools/). No account or API key is needed.

**Try it.** A 2400 × 3600 photo has enough pixels for an 8 × 10 inch print at 300 PPI. Filling the frame still cuts 300 pixels from the top and 300 from the bottom. Fitting the entire photo leaves a ⅔ inch border at each side. The print tool reports both outcomes.

## Install an agent skill

Pick a skill from the table. Use the Skills CLI with a compatible agent, or copy that skill folder into your agent's skills directory after reviewing it.

```sh
npx skills add SpaceSheepBoy/media-checks --skill check-print-size
```

| What you want to check | Agent skill | Example workflow |
| --- | --- | --- |
| Will the lab crop a group photo? | [check-print-size](skills/check-print-size/SKILL.md) | [DPI Photo Print Prep](https://justcompress.online/apps/dpi/) |
| Why does a video still look pale after conversion? | [check-hdr-export](skills/check-hdr-export/SKILL.md) | [VideoFix test clips and hashes](https://justcompress.online/hdr-video-checker/#tag-test) |
| What bitrate fits a 10 MB limit? | [plan-audio-size](skills/plan-audio-size/SKILL.md) | [Audio Compressor](https://justcompress.online/apps/audio-compressor/) |
| Why does an external mic drift after the first beat? | [check-audio-sync](skills/check-audio-sync/SKILL.md) | [Audio Sync for Video](https://justcompress.online/apps/audio-sync/) |
| Did the received PNG lose transparency? | [check-png-alpha](skills/check-png-alpha/SKILL.md) | [Cutout](https://justcompress.online/apps/cutout/) |
| Does the test recording contain audio during both test windows? | [check-recording-audio](skills/check-recording-audio/SKILL.md) | [CamRecorder](https://justcompress.online/apps/camrecorder/) |
| Will scan 10 appear before scan 2? | [check-scan-order](skills/check-scan-order/SKILL.md) | [PDF Compressor](https://justcompress.online/apps/pdf-compressor/) |
| Did a HEIC conversion produce a decodable JPEG? | [verify-jpeg-copy](skills/verify-jpeg-copy/SKILL.md) | [PhotoFix](https://justcompress.online/apps/photofix/) |
| Where will each screenshot land in a vertical strip? | [plan-photo-strip](skills/plan-photo-strip/SKILL.md) | [Combine Photos](https://justcompress.online/apps/collage-maker/) |
| Does every numbered PDF copy have the expected page count? | [check-watermark-batch](skills/check-watermark-batch/SKILL.md) | [PDF Watermark](https://justcompress.online/apps/pdf-watermarker/) |
| Is the chosen time inside a Live Photo companion video? | [check-live-photo-frame](skills/check-live-photo-frame/SKILL.md) | [Live Photo to Video](https://justcompress.online/apps/livephoto/) |
| Are the selected video files byte-for-byte copies? | [check-exact-duplicates](skills/check-exact-duplicates/SKILL.md) | [Phone Cleaner](https://justcompress.online/apps/vidkit/) |

The skills include Python scripts. Use Python 3.11 or newer. For the video skills, install FFmpeg with FFprobe. The PNG skill requires Pillow. Use pypdf to count pages in the optional PDF batch check. The JPEG verifier uses Pillow. The Live Photo timing check uses FFprobe. Other calculations use the Python standard library. The apps are optional.

## Install as a Claude Code plugin

Run these commands in Claude Code to add the studio's marketplace and its skill collection.

```text
/plugin marketplace add SpaceSheepBoy/media-checks
/plugin install media-checks@space-sheep-studio
```

This installs the skills. Connect the local server separately if you need the five structured tools.

## Install the local MCP server

Download [media-checks.mcpb](https://github.com/SpaceSheepBoy/media-checks/releases/download/v1.0.0/media-checks.mcpb) and check its [SHA-256](https://github.com/SpaceSheepBoy/media-checks/releases/download/v1.0.0/SHA256SUMS). Import it into an MCP host that supports the MCPB 0.4 uv runtime. The bundle is unsigned.

For other stdio hosts, install [uv](https://docs.astral.sh/uv/), clone the release and try the included smoke test.

```sh
git clone --branch v1.0.0 --depth 1 https://github.com/SpaceSheepBoy/media-checks.git
cd media-checks
uv run --frozen tools/smoke.py
```

Set the absolute directory in your MCP client configuration.

```json
{
  "mcpServers": {
    "media-checks": {
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/media-checks", "--frozen", "server.py"]
    }
  }
}
```

### Five read-only tools

| Tool | Example arguments | What to verify |
| --- | --- | --- |
| `check_print_size` | `{"width_px":2400,"height_px":3600,"width":8,"height":10,"unit":"in","ppi":300}` | Check the subject against the predicted crop. |
| `compare_hdr_tags` | `{"original_transfer":"HLG","export_transfer":"bt709"}` | Tags alone cannot verify tone mapping. |
| `plan_audio_size` | `{"duration_seconds":600,"max_mb":10}` | Try 112 kbps. Check the actual byte count. |
| `check_audio_sync` | `{"video_start":2,"audio_start":1.8,"video_end":602,"audio_end":602.1}` | After aligning the first hit the last one is 300 ms late. Check a third hit. |
| `check_scan_order` | `{"names":["scan10.pdf","scan2.pdf","scan1.pdf"]}` | Review the missing range before merging. |

## Privacy and limits

The MCP server accepts measurements, tags and bare PDF names. It has no tool for opening files, fetching URLs or executing commands. Use generic names if filenames contain private information. The individual media and PDF scripts read only the local file paths you provide. They never upload media. Your agent host may process the inputs and results under its own settings. The initial dependency install needs network access.

For development, run `python3 -m unittest discover -s tests` with Pillow and FFmpeg available. Run `python3 tools/bundle.py` to rebuild the bundle and its registry entry.
