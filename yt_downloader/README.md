# YouTube Downloader 📥

A command-line downloader built on top of `yt-dlp` designed for downloading full videos or extracting specific timestamped clips without downloading entire multi-gigabyte files.

---

## 🌟 Key Capabilities

- **Highest Quality Automatic Merge**: Downloads the best video stream and best audio stream, combining them cleanly into an MP4 container.
- **Precision Clip Slicing**: Provide start and end timestamps (either `HH:MM:SS` or total seconds). Uses `ffmpeg` section cutting to download only the specified segment, saving both bandwidth and storage.
- **Zero Config CLI**: Interactive prompts for URL, download mode (Full or Clip), and timestamps.

---

## 📋 Prerequisites

Install `yt-dlp`:
```bash
pip install yt-dlp
```

> **Note**: For precision section clipping and merging high-resolution video streams, ensure `ffmpeg` is installed and accessible in your system `PATH`.

---

## 🚀 Usage

Run the tool interactively:
```bash
python yt_downloader/YT_Download.py
```

### Walkthrough
1. **Enter URL**: Paste any YouTube video URL.
2. **Select Mode**:
   - `F` for Full Video
   - `C` for Clip
3. **Timestamps (Clip Mode)**:
   - Start time: e.g. `00:01:30` (or `90`)
   - End time: e.g. `00:02:15` (or `135`)
4. Output is saved directly in the execution directory with the video's original title.

---

## 📦 Module Structure

```text
yt_downloader/
├── YT_Download.py            # Precision YouTube download script
└── README.md                 # Module documentation
```
