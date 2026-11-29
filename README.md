# Local Utilities 🛠️

A fast, lightweight, and privacy-first collection of local desktop and command-line utilities. All processing runs 100% locally on your machine with zero cloud dependencies or data uploads.

Each utility is organized into its own self-contained module directory with a dedicated documentation guide.

---

## 📦 Modules Index

| Module | Interface | Description | Documentation |
| :--- | :--- | :--- | :--- |
| **[`pdf_toolkit/`](file:///d:/_Programming/Local_Utilities/pdf_toolkit/README.md)** | Desktop GUI & Python Library | **PDF Studio Pro**: Split ranges, merge files, folder merge, and cross-PDF subset compiler with native Drag & Drop. | [Read Docs](file:///d:/_Programming/Local_Utilities/pdf_toolkit/README.md) |
| **[`mass_renaming/`](file:///d:/_Programming/Local_Utilities/mass_renaming/README.md)** | CLI / Python Script | Batch file renaming with Cartesian product variable expansions and multi-criteria sorting. | [Read Docs](file:///d:/_Programming/Local_Utilities/mass_renaming/README.md) |
| **[`yt_downloader/`](file:///d:/_Programming/Local_Utilities/yt_downloader/README.md)** | Interactive CLI | Precision YouTube video and timestamped clip downloader powered by `yt-dlp`. | [Read Docs](file:///d:/_Programming/Local_Utilities/yt_downloader/README.md) |

---

## 🚀 Quick Start

### 1. Requirements

- **Python 3.10+**
- Windows 10/11 (fully tested with Per-Monitor DPI scaling and taskbar branding)

Install all requirements:
```bash
pip install -r requirements.txt
```

### 2. PDF Studio Pro (Desktop Application)

Launch the native desktop application:
- **Desktop**: Double-click **PDF Studio Pro** on your Windows Desktop.
- **Start Menu**: Search for `PDF Studio Pro` in Windows Search.
- **Batch Launcher**: Double-click `launch_pdf_studio.bat` in the repository root.
- **Command Line**:
  ```bash
  python pdf_toolkit/app_desktop.py
  ```

#### Installing / Updating Desktop Shortcuts
To generate or re-install the desktop shortcut and start menu entry with the custom application icon:
```bash
python pdf_toolkit/create_shortcut.py
```

---

## 📂 Repository Layout

```text
Local_Utilities/
├── pdf_toolkit/              # PDF Studio Pro desktop app & core engine
│   ├── assets/               # Application icons (.ico, .png)
│   ├── app_desktop.py        # Desktop GUI application with Drag & Drop
│   ├── pdf_engine.py         # Headless core PDF processing engine
│   ├── create_shortcut.py    # Windows shortcut installer (.lnk)
│   ├── generate_icon.py      # App icon generator
│   ├── launch_pdf_studio.bat # Silent batch launcher
│   └── README.md             # PDF Toolkit documentation
├── mass_renaming/            # Batch file renamer
│   ├── mass_renaming.py      # Cartesian pattern renaming script
│   └── README.md             # Mass Renaming documentation
├── yt_downloader/            # YouTube video & clip downloader
│   ├── YT_Download.py        # yt-dlp downloader script
│   └── README.md             # YouTube Downloader documentation
├── launch_pdf_studio.bat     # Root silent launcher
├── requirements.txt          # Unified Python dependencies
└── README.md                 # Master repository index
```

---

## 🔒 Privacy & Local Processing

- **100% Offline**: All PDF transformations, file renames, and processing occur strictly on your local disk.
- **Collision Protection**: Safe auto-incrementing filenames (`file (1).pdf`) prevent accidental data loss.
- **Path Sanitization**: Windows-reserved characters (`\ / : * ? " < > |`) and device names (`CON`, `PRN`, `AUX`, `NUL`) are automatically neutralized.
