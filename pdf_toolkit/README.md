# PDF Studio Pro & PDF Engine 📑

A high-performance, privacy-first desktop utility and headless Python engine for splitting, merging, and cross-compiling PDF documents locally without external cloud dependencies.

---

## 🌟 Highlights

- **Native Windows Desktop App**: Modern dark slate UI with crisp Per-Monitor High-DPI scaling and independent Windows Taskbar branding (`AppUserModelID`).
- **Interactive Drag & Drop**: Drop single PDFs, multiple PDFs, or folders straight into the workspace using native OS drag-and-drop.
- **Pure Python PDF Engine**: Standalone, typed core logic (`pdf_engine.py`) with Windows-safe path sanitization and automatic collision incrementing (`file (1).pdf`).
- **Zero Console Flashing**: Launches silently with `pythonw.exe`.

---

## 🛠️ Modes of Operation

### 1. Split & Extract
- **Flexible Range Syntax**:
  - `1-5, 8, 12-15`: Extracts distinct pages and spans.
  - `5-`: Extracts from page 5 to the end of the document.
  - `-10`: Extracts pages 1 through 10.
  - `all`: Extracts every page into individual single-page files.
- **Extraction Modes**:
  - *Separate*: Outputs each specified range into its own PDF file.
  - *Merge Ranges*: Combines all selected ranges into a single consolidated PDF.
- **Printed Page Offset**: Automatically aligns printed document numbers with zero-indexed PDF page numbers.

### 2. Merge Files
- **Multi-File Queue**: Add files via the file dialog or simply drag and drop multiple PDFs into the list.
- **Natural Number Sorting**: Sorts filenames intuitively (`page1, page2, page10` instead of `page1, page10, page2`).
- **Visual Reordering**: Reorder files up/down or remove individual items.
- **Table of Contents (Bookmarks)**: Automatically generates bookmarks pointing to each merged document.

### 3. Folder Merge
- Merge an entire directory of PDF files in one step.
- Supports dragging a folder or any file inside the folder directly into the window.

### 4. Cross-PDF Studio
- Load multiple source PDFs into a named library with automatic aliases (`[A]`, `[B]`, `[C]`).
- Define multi-source subset recipes (e.g. `A:1-5; B:10-15; A:20`).
- Process batch subsets in one unified export pass.

---

## 🚀 Launching & Usage

### 1. Quick Launch
- **Desktop**: Double-click **PDF Studio Pro** on your Windows Desktop.
- **Start Menu**: Search for `PDF Studio Pro`.
- **Silent Script**: Double-click `launch_pdf_studio.bat`.
- **Command Line**:
  ```bash
  python pdf_toolkit/app_desktop.py
  ```

### 2. Desktop Shortcut & Icon Setup
To generate or re-install the Windows desktop shortcut and custom application icon:
```bash
python pdf_toolkit/create_shortcut.py
```

### 3. Using as a Python Library
You can import `pdf_engine.py` directly into any custom script:

```python
from pathlib import Path
from pdf_toolkit.pdf_engine import PDFEngine, parse_ranges

# 1. Inspect PDF metadata
info = PDFEngine.inspect_pdf(Path("sample.pdf"))
print(f"Total pages: {info['pages']}, File size: {info['size_formatted']}")

# 2. Split ranges
ranges = parse_ranges("1-5, 10-12", max_pages=info['pages'])
created = PDFEngine.split_single_pdf(
    pdf_path=Path("sample.pdf"),
    user_ranges=ranges,
    output_dir=Path("./output"),
    sub_mode="separate"
)
print(f"Created: {created}")

# 3. Merge files
merged_file = PDFEngine.merge_files(
    pdf_paths=[Path("part1.pdf"), Path("part2.pdf")],
    output_path=Path("./output/combined.pdf"),
    generate_bookmarks=True
)
```

---

## 📦 Module Structure

```text
pdf_toolkit/
├── assets/
│   ├── icon.ico              # Multi-resolution application icon
│   └── icon.png              # High-resolution 512x512 logo
├── app_desktop.py            # Desktop GUI application (TkinterDnD + Dark Theme)
├── pdf_engine.py             # Pure PDF manipulation engine (pypdf backend)
├── create_shortcut.py        # Windows Desktop & Start Menu shortcut installer
├── generate_icon.py          # Icon generation script (Pillow)
├── launch_pdf_studio.bat     # Windows silent launcher
└── README.md                 # Module documentation
```
