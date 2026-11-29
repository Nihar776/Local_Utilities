# Local Utilities 🛠️

A fast, lightweight, and privacy-first collection of local desktop and command-line utilities. All processing runs 100% locally on your machine with zero cloud dependencies or data uploads.

---

## 📦 What's Inside

| Utility | Interface | Description |
| :--- | :--- | :--- |
| **PDF Studio Pro** | Desktop GUI (Native Dark) | Full-featured PDF toolkit: split ranges, merge files, extract subsets, and cross-compile multi-source PDFs. |
| **PDF Engine Core** | Python Library (`pdf_engine.py`) | Headless, typed, and robust PDF manipulation core with Windows path safety and collision guards. |
| **Mass Renaming** | CLI / Script (`mass_renaming.py`) | Cartesian pattern expansion renaming with sorting by name, date, or file size. |
| **YouTube Downloader** | CLI (`YT_Download.py`) | Precision downloader using `yt-dlp` supporting full-length video and timestamped section clips. |

---

## 🚀 Quick Start

### 1. Requirements

- **Python 3.10+**
- Windows 10/11 (fully tested with Per-Monitor DPI scaling and taskbar branding)

Install the required dependencies:

```bash
pip install -r requirements.txt
```

### 2. PDF Studio Pro (Desktop Application)

#### Launching the App
You can launch PDF Studio Pro in several ways:

1. **Desktop Shortcut**: Double-click **PDF Studio Pro** on your Windows Desktop.
2. **Windows Start Menu**: Search for `PDF Studio Pro` in the Windows Start Menu.
3. **Silent Batch Launcher**: Double-click `launch_pdf_studio.bat` in the repository root (launches without a console window).
4. **Command Line**:
   ```bash
   python app_desktop.py
   ```

#### Installing / Updating Desktop Shortcuts
To generate or re-install the desktop shortcut and start menu entry with the custom application icon:

```bash
python create_shortcut.py
```

#### Core PDF Features
- **Split PDF**: Extract custom page selections with flexible syntax (e.g., `1-5, 8, 12-15`, `5-` for end of document, `-10` for first 10 pages).
- **Merge PDFs**: Select multiple PDFs, reorder them via drag-and-drop or move buttons, sort by natural human order (`page1, page2, page10`), and combine them.
- **Extract Subsets**: Batch slice a single PDF into multiple named outputs in one pass.
- **Cross-PDF Batch Compiler**: Load multiple source PDFs with custom aliases and page offsets, then compile complex documents from combined sources (e.g. `BookA[1-10] + BookB[15-20]`).

---

### 3. Mass Renaming Utility (`mass_renaming.py`)

A flexible script for batch renaming files in a folder based on templates and Cartesian product variables.

**Example Use Case**:
Rename student or course lecture files with nested variables:
```python
template = "DAA.{year}-{term}_{lecture}"
variables = {
    "year": [2024, 2025],
    "term": ["Fall", "Spring"],
    "lecture": ["Lec01", "Lec02"]
}
```

Run directly:
```bash
python mass_renaming.py
```

---

### 4. YouTube Downloader (`YT_Download.py`)

A CLI wrapper over `yt-dlp` designed for rapid video or clip fetching:
- **Full Video**: Downloads highest quality video and audio merged as MP4.
- **Clip Mode**: Specify start and end timestamps (`HH:MM:SS` or seconds). It uses ffmpeg keyframe cutting so you only download the required segment instead of entire multi-gigabyte videos.

Run directly:
```bash
python YT_Download.py
```

---

## 📂 Project Structure

```text
Local_Utilities/
├── assets/
│   ├── icon.ico              # Multi-resolution Windows app icon (16x16 to 256x256)
│   └── icon.png              # High-res 512x512 application logo
├── app_desktop.py            # PDF Studio Pro desktop UI (Tkinter dark theme, DPI-aware)
├── pdf_engine.py             # Modular core PDF processing logic (pure backend)
├── create_shortcut.py        # Windows shortcut (.lnk) installer for Desktop & Start Menu
├── generate_icon.py          # Script to programmatically generate app icons
├── launch_pdf_studio.bat     # Windows silent launcher (no console window)
├── mass_renaming.py          # Cartesian pattern batch file renamer
├── YT_Download.py            # yt-dlp precision video & clip downloader
├── requirements.txt          # Python dependencies
└── README.md                 # Project documentation
```

---

## 🔒 Privacy & Security

- **100% Offline**: All PDF transformations, file renames, and processing occur strictly on your local disk.
- **Safe Overwrite Protection**: The PDF engine auto-increments filenames (`file (1).pdf`) to prevent accidental data loss.
- **Path Sanitization**: Filters Windows-reserved characters (`\ / : * ? " < > |`) and reserved device names (`CON`, `PRN`, `AUX`, `NUL`).
