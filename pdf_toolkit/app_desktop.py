#!/usr/bin/env python3
"""
app_desktop.py
PDF Studio Pro - Minimalist Native Desktop Application
Built with Python's standard tkinter & ttk with modern dark styling.
Zero external GUI dependencies required.
"""

import os
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import List, Dict

# Ensure local pdf_engine is importable
CURRENT_DIR = Path(__file__).parent.resolve()
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from pdf_engine import PDFEngine, SubsetConfig, parse_ranges, natural_sort_key

# --- OPTIONAL DRAG & DROP SUPPORT (tkinterdnd2) ---
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    HAS_DND = True
    BaseAppClass = TkinterDnD.Tk
except Exception:
    HAS_DND = False
    DND_FILES = None
    BaseAppClass = tk.Tk

# --- MODERN DARK THEME PALETTE ---
COLOR_BG = "#0f111a"          # Deep Slate Canvas
COLOR_CARD = "#171926"        # Surface Card
COLOR_BORDER = "#25283b"      # Muted Border
COLOR_TEXT = "#f3f4f6"        # Main White Text
COLOR_MUTED = "#9ca3af"       # Subtitle Text
COLOR_ACCENT = "#6366f1"      # Indigo Accent
COLOR_ACCENT_HOVER = "#4f46e5"# Darker Indigo
COLOR_SUCCESS = "#10b981"     # Emerald Green
COLOR_ERROR = "#ef4444"       # Red

class ModernPDFApp(BaseAppClass):
    def __init__(self):
        super().__init__()
        self.title("PDF Studio Pro - Desktop")
        self.geometry("980x740")
        self.minsize(860, 640)
        self.configure(bg=COLOR_BG)

        # App Icon (Window titlebar & Taskbar)
        icon_ico = CURRENT_DIR / "assets" / "icon.ico"
        icon_png = CURRENT_DIR / "assets" / "icon.png"
        if icon_ico.exists():
            try:
                self.iconbitmap(str(icon_ico))
            except Exception:
                pass
        if icon_png.exists():
            try:
                self._icon_img = tk.PhotoImage(file=str(icon_png))
                self.iconphoto(True, self._icon_img)
            except Exception:
                pass

        # State
        self.split_pdf_path = None
        self.split_total_pages = 0
        self.merge_files_list: List[Path] = []
        self.cross_library: Dict[str, Dict] = {}
        self.cross_subsets: List[SubsetConfig] = []
        self.output_dir = CURRENT_DIR / "output"
        self.output_dir.mkdir(exist_ok=True)

        self._setup_styles()
        self._build_ui()
        self._setup_dnd()

    def _setup_styles(self):
        self.style = ttk.Style(self)
        self.style.theme_use("clam")

        # Configure TTK widget colors
        self.style.configure(".", background=COLOR_BG, foreground=COLOR_TEXT, font=("Segoe UI", 10))
        self.style.configure("TFrame", background=COLOR_BG)
        self.style.configure("Card.TFrame", background=COLOR_CARD, relief="flat")
        
        # Notebook / Tabs
        self.style.configure("TNotebook", background=COLOR_BG, borderwidth=0)
        self.style.configure("TNotebook.Tab", background=COLOR_CARD, foreground=COLOR_MUTED, 
                             padding=[18, 8], font=("Segoe UI", 10, "bold"), borderwidth=0)
        self.style.map("TNotebook.Tab",
                       background=[("selected", COLOR_ACCENT)],
                       foreground=[("selected", "#ffffff")])

        # Buttons
        self.style.configure("Primary.TButton", background=COLOR_ACCENT, foreground="#ffffff",
                             font=("Segoe UI", 10, "bold"), borderwidth=0, padding=[16, 8])
        self.style.map("Primary.TButton",
                       background=[("active", COLOR_ACCENT_HOVER), ("pressed", COLOR_ACCENT_HOVER)])

        self.style.configure("Secondary.TButton", background=COLOR_CARD, foreground=COLOR_TEXT,
                             font=("Segoe UI", 9), borderwidth=1, bordercolor=COLOR_BORDER, padding=[10, 6])
        self.style.map("Secondary.TButton",
                       background=[("active", COLOR_BORDER)])

        # Entry fields
        self.style.configure("TEntry", fieldbackground=COLOR_CARD, foreground=COLOR_TEXT,
                             bordercolor=COLOR_BORDER, lightcolor=COLOR_BORDER, darkcolor=COLOR_BORDER)

    def _build_ui(self):
        # 1. Header Bar
        header = tk.Frame(self, bg=COLOR_CARD, height=60, padx=24, pady=12)
        header.pack(fill="x", side="top")

        title_lbl = tk.Label(header, text="PDF Studio Pro", font=("Segoe UI", 14, "bold"), bg=COLOR_CARD, fg="#ffffff")
        title_lbl.pack(side="left")

        badge = tk.Label(header, text="Native v3.0", font=("Segoe UI", 8, "bold"), bg=COLOR_ACCENT, fg="#ffffff", padx=6, pady=2)
        badge.pack(side="left", padx=10)

        open_folder_btn = tk.Button(header, text="📂 Open Output Folder", command=self.open_output_folder,
                                    bg=COLOR_CARD, fg=COLOR_TEXT, activebackground=COLOR_BORDER, activeforeground="#ffffff",
                                    bd=1, relief="solid", font=("Segoe UI", 9), padx=10, pady=4, cursor="hand2")
        open_folder_btn.pack(side="right")

        # 2. Main Tabbed Notebook
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=24, pady=(16, 8))

        # Tabs
        self.tab_split = ttk.Frame(notebook)
        self.tab_merge = ttk.Frame(notebook)
        self.tab_folder = ttk.Frame(notebook)
        self.tab_cross = ttk.Frame(notebook)

        notebook.add(self.tab_split, text="  ✂️ Split & Extract  ")
        notebook.add(self.tab_merge, text="  📑 Merge Files  ")
        notebook.add(self.tab_folder, text="  📁 Folder Merge  ")
        notebook.add(self.tab_cross, text="  🎛️ Cross-PDF Studio  ")

        self._build_split_tab()
        self._build_merge_tab()
        self._build_folder_tab()
        self._build_cross_tab()

        # 3. Bottom Output Path & Log Console
        bottom_frame = tk.Frame(self, bg=COLOR_BG, padx=24, pady=8)
        bottom_frame.pack(fill="x", side="bottom")

        dest_frame = tk.Frame(bottom_frame, bg=COLOR_BG)
        dest_frame.pack(fill="x", pady=(0, 6))

        tk.Label(dest_frame, text="Output Directory:", font=("Segoe UI", 9, "bold"), bg=COLOR_BG, fg=COLOR_MUTED).pack(side="left")
        self.entry_out_dir = tk.Entry(dest_frame, font=("Segoe UI", 9), bg=COLOR_CARD, fg=COLOR_TEXT,
                                      insertbackground="#ffffff", relief="flat", bd=4)
        self.entry_out_dir.insert(0, str(self.output_dir))
        self.entry_out_dir.pack(side="left", fill="x", expand=True, padx=8)

        btn_browse_out = tk.Button(dest_frame, text="Change...", command=self.change_output_dir,
                                   bg=COLOR_CARD, fg=COLOR_TEXT, relief="flat", font=("Segoe UI", 8), padx=8, cursor="hand2")
        btn_browse_out.pack(side="right")

        # Activity Log Box
        self.log_box = tk.Text(bottom_frame, height=4, font=("Consolas", 9), bg=COLOR_CARD, fg=COLOR_MUTED,
                               relief="flat", bd=6, state="disabled")
        self.log_box.pack(fill="x")

    def log(self, message: str, is_success=False):
        self.log_box.config(state="normal")
        tag = "success" if is_success else "normal"
        self.log_box.insert("end", f"• {message}\n", tag)
        self.log_box.see("end")
        self.log_box.config(state="disabled")

    # --- TAB 1: SPLIT & EXTRACT ---
    def _build_split_tab(self):
        f = tk.Frame(self.tab_split, bg=COLOR_BG, padx=16, pady=16)
        f.pack(fill="both", expand=True)

        # File Chooser Box
        self.card1 = tk.Frame(f, bg=COLOR_CARD, padx=16, pady=14, relief="flat")
        self.card1.pack(fill="x", pady=(0, 12))

        header_split = tk.Frame(self.card1, bg=COLOR_CARD)
        header_split.pack(fill="x")
        tk.Label(header_split, text="SELECT SOURCE PDF", font=("Segoe UI", 9, "bold"), bg=COLOR_CARD, fg=COLOR_MUTED).pack(side="left")
        tk.Label(header_split, text="💡 Drag & drop any PDF file here", font=("Segoe UI", 8), bg=COLOR_CARD, fg=COLOR_ACCENT).pack(side="right")

        row1 = tk.Frame(self.card1, bg=COLOR_CARD)
        row1.pack(fill="x", pady=(8, 0))

        self.lbl_split_file = tk.Label(row1, text="No PDF selected yet (Drop file here or click Browse)", font=("Segoe UI", 10), bg=COLOR_CARD, fg=COLOR_TEXT)
        self.lbl_split_file.pack(side="left")

        btn_browse_split = tk.Button(row1, text="Browse PDF...", command=self.browse_split_file,
                                     bg=COLOR_ACCENT, fg="#ffffff", font=("Segoe UI", 9, "bold"),
                                     relief="flat", padx=12, pady=4, cursor="hand2")
        btn_browse_split.pack(side="right")

        # Ranges & Settings Card
        card2 = tk.Frame(f, bg=COLOR_CARD, padx=16, pady=14, relief="flat")
        card2.pack(fill="x", pady=(0, 12))

        tk.Label(card2, text="PAGE RANGES & OPTIONS", font=("Segoe UI", 9, "bold"), bg=COLOR_CARD, fg=COLOR_MUTED).pack(anchor="w")

        tk.Label(card2, text="Ranges (e.g. 1-5, 8, 12- or 'all'):", font=("Segoe UI", 9), bg=COLOR_CARD, fg=COLOR_TEXT).pack(anchor="w", pady=(8, 2))
        self.entry_split_ranges = tk.Entry(card2, font=("Segoe UI", 10), bg=COLOR_BG, fg="#ffffff",
                                           insertbackground="#ffffff", relief="flat", bd=6)
        self.entry_split_ranges.pack(fill="x")

        # Offset controls
        offset_frame = tk.Frame(card2, bg=COLOR_CARD)
        offset_frame.pack(fill="x", pady=(10, 0))

        tk.Label(offset_frame, text="Printed Page Offset (Optional):", font=("Segoe UI", 9), bg=COLOR_CARD, fg=COLOR_MUTED).pack(side="left")
        self.entry_ref_pdf = tk.Entry(offset_frame, width=6, font=("Segoe UI", 9), bg=COLOR_BG, fg="#ffffff", relief="flat", bd=3)
        self.entry_ref_pdf.pack(side="left", padx=(8, 4))
        tk.Label(offset_frame, text="PDF Page  -", font=("Segoe UI", 8), bg=COLOR_CARD, fg=COLOR_MUTED).pack(side="left")

        self.entry_ref_doc = tk.Entry(offset_frame, width=6, font=("Segoe UI", 9), bg=COLOR_BG, fg="#ffffff", relief="flat", bd=3)
        self.entry_ref_doc.pack(side="left", padx=4)
        tk.Label(offset_frame, text="Printed Page", font=("Segoe UI", 8), bg=COLOR_CARD, fg=COLOR_MUTED).pack(side="left")

        # Sub-mode selection
        self.split_mode_var = tk.StringVar(value="separate")
        mode_frame = tk.Frame(card2, bg=COLOR_CARD)
        mode_frame.pack(fill="x", pady=(12, 0))

        tk.Radiobutton(mode_frame, text="Extract each range into separate files", variable=self.split_mode_var,
                       value="separate", bg=COLOR_CARD, fg=COLOR_TEXT, selectcolor=COLOR_BG, font=("Segoe UI", 9)).pack(side="left")
        tk.Radiobutton(mode_frame, text="Merge all selected ranges into single file", variable=self.split_mode_var,
                       value="merge_ranges", bg=COLOR_CARD, fg=COLOR_TEXT, selectcolor=COLOR_BG, font=("Segoe UI", 9)).pack(side="left", padx=20)

        # Action Button
        btn_run_split = tk.Button(f, text="Execute Split / Extract", command=self.run_split,
                                  bg=COLOR_ACCENT, fg="#ffffff", font=("Segoe UI", 11, "bold"),
                                  relief="flat", pady=10, cursor="hand2")
        btn_run_split.pack(fill="x")

    def _load_split_pdf(self, pdf_path: Path):
        try:
            self.split_pdf_path = pdf_path.resolve()
            info = PDFEngine.inspect_pdf(self.split_pdf_path)
            self.split_total_pages = info["pages"]
            self.lbl_split_file.config(text=f"{self.split_pdf_path.name}  ({info['pages']} pages • {info['size_formatted']})")
            self.entry_split_ranges.delete(0, "end")
            self.entry_split_ranges.insert(0, f"1-{min(5, info['pages'])}")
            self.log(f"Loaded: {self.split_pdf_path.name} ({info['pages']} pages)", is_success=True)
        except Exception as e:
            self.log(f"Error inspecting PDF: {e}")
            messagebox.showerror("Error", f"Could not inspect PDF: {e}")

    def browse_split_file(self):
        f = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
        if f:
            self._load_split_pdf(Path(f))

    def run_split(self):
        if not self.split_pdf_path:
            messagebox.showwarning("Warning", "Please select a PDF file first.")
            return

        range_str = self.entry_split_ranges.get().strip()
        if not range_str:
            messagebox.showwarning("Warning", "Please enter page ranges.")
            return

        offset = 0
        p_ref = self.entry_ref_pdf.get().strip()
        d_ref = self.entry_ref_doc.get().strip()
        if p_ref and d_ref:
            try:
                offset = int(p_ref) - int(d_ref)
            except ValueError:
                pass

        try:
            user_ranges = parse_ranges(range_str, max_pages=self.split_total_pages)
            out_d = Path(self.entry_out_dir.get().strip()).resolve()
            sub_m = self.split_mode_var.get()

            created = PDFEngine.split_single_pdf(
                pdf_path=self.split_pdf_path,
                user_ranges=user_ranges,
                offset=offset,
                sub_mode=sub_m,
                output_dir=out_d
            )

            self.log(f"Split complete! Generated {len(created)} file(s).", is_success=True)
            messagebox.showinfo("Success", f"Split completed successfully!\nGenerated {len(created)} file(s) in output directory.")
        except Exception as e:
            self.log(f"Error: {e}")
            messagebox.showerror("Error", str(e))

    # --- TAB 2: MERGE FILES ---
    def _build_merge_tab(self):
        f = tk.Frame(self.tab_merge, bg=COLOR_BG, padx=16, pady=16)
        f.pack(fill="both", expand=True)

        # Toolbar
        tbar = tk.Frame(f, bg=COLOR_BG)
        tbar.pack(fill="x", pady=(0, 10))

        tk.Button(tbar, text="+ Add PDF Files...", command=self.add_merge_files,
                  bg=COLOR_ACCENT, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=4, cursor="hand2").pack(side="left", padx=(0, 6))

        tk.Button(tbar, text="Natural Sort (1, 2, 10)", command=self.natural_sort_merge,
                  bg=COLOR_CARD, fg=COLOR_TEXT, font=("Segoe UI", 9), relief="flat", padx=10, pady=4, cursor="hand2").pack(side="left", padx=4)

        tk.Label(tbar, text="💡 Tip: Drag & drop PDF files directly into the list", font=("Segoe UI", 8), bg=COLOR_BG, fg=COLOR_MUTED).pack(side="left", padx=10)

        tk.Button(tbar, text="Clear", command=self.clear_merge_files,
                  bg=COLOR_CARD, fg=COLOR_MUTED, font=("Segoe UI", 9), relief="flat", padx=8, pady=4, cursor="hand2").pack(side="right")

        # Listbox Frame
        self.merge_list_frame = tk.Frame(f, bg=COLOR_CARD, relief="flat", bd=1)
        self.merge_list_frame.pack(fill="both", expand=True, pady=(0, 10))

        self.merge_listbox = tk.Listbox(self.merge_list_frame, font=("Segoe UI", 10), bg=COLOR_CARD, fg=COLOR_TEXT,
                                        selectbackground=COLOR_ACCENT, selectforeground="#ffffff", relief="flat", bd=6)
        self.merge_listbox.pack(side="left", fill="both", expand=True)

        # Reorder buttons side strip
        side_strip = tk.Frame(self.merge_list_frame, bg=COLOR_CARD, padx=4)
        side_strip.pack(side="right", fill="y")
        tk.Button(side_strip, text="▲", command=lambda: self.move_merge_item(-1), bg=COLOR_BG, fg=COLOR_TEXT, relief="flat", width=3).pack(pady=(8, 4))
        tk.Button(side_strip, text="▼", command=lambda: self.move_merge_item(1), bg=COLOR_BG, fg=COLOR_TEXT, relief="flat", width=3).pack(pady=4)
        tk.Button(side_strip, text="✕", command=self.remove_merge_item, bg=COLOR_BG, fg=COLOR_ERROR, relief="flat", width=3).pack(pady=4)

        # Options Row
        opt_row = tk.Frame(f, bg=COLOR_CARD, padx=12, pady=10)
        opt_row.pack(fill="x", pady=(0, 10))

        tk.Label(opt_row, text="Output Filename:", font=("Segoe UI", 9), bg=COLOR_CARD, fg=COLOR_TEXT).pack(side="left")
        self.entry_merge_name = tk.Entry(opt_row, font=("Segoe UI", 9), bg=COLOR_BG, fg="#ffffff", relief="flat", bd=4, width=24)
        self.entry_merge_name.insert(0, "merged_output.pdf")
        self.entry_merge_name.pack(side="left", padx=8)

        self.merge_bookmarks_var = tk.BooleanVar(value=True)
        tk.Checkbutton(opt_row, text="Generate Table of Contents (Bookmarks)", variable=self.merge_bookmarks_var,
                       bg=COLOR_CARD, fg=COLOR_TEXT, selectcolor=COLOR_BG, font=("Segoe UI", 9)).pack(side="right")

        # Action Button
        btn_run_merge = tk.Button(f, text="Merge All PDF Files", command=self.run_merge,
                                  bg=COLOR_ACCENT, fg="#ffffff", font=("Segoe UI", 11, "bold"),
                                  relief="flat", pady=10, cursor="hand2")
        btn_run_merge.pack(fill="x")

    def add_merge_files(self):
        files = filedialog.askopenfilenames(filetypes=[("PDF Files", "*.pdf")])
        for f in files:
            p = Path(f).resolve()
            if p not in self.merge_files_list:
                self.merge_files_list.append(p)
                self.merge_listbox.insert("end", f" {p.name}")
        self.log(f"Merge queue: {len(self.merge_files_list)} files ready.")

    def move_merge_item(self, direction):
        sel = self.merge_listbox.curselection()
        if not sel: return
        idx = sel[0]
        target = idx + direction
        if 0 <= target < len(self.merge_files_list):
            item = self.merge_files_list.pop(idx)
            self.merge_files_list.insert(target, item)
            self.merge_listbox.delete(0, "end")
            for p in self.merge_files_list:
                self.merge_listbox.insert("end", f" {p.name}")
            self.merge_listbox.selection_set(target)

    def remove_merge_item(self):
        sel = self.merge_listbox.curselection()
        if not sel: return
        idx = sel[0]
        self.merge_files_list.pop(idx)
        self.merge_listbox.delete(idx)

    def natural_sort_merge(self):
        self.merge_files_list.sort(key=natural_sort_key)
        self.merge_listbox.delete(0, "end")
        for p in self.merge_files_list:
            self.merge_listbox.insert("end", f" {p.name}")
        self.log("Sorted merge list in natural numerical order.")

    def clear_merge_files(self):
        self.merge_files_list.clear()
        self.merge_listbox.delete(0, "end")

    def run_merge(self):
        if not self.merge_files_list:
            messagebox.showwarning("Warning", "Please add at least one PDF file to merge.")
            return

        out_name = self.entry_merge_name.get().strip() or "merged_output.pdf"
        out_d = Path(self.entry_out_dir.get().strip()).resolve()
        bookmarks = self.merge_bookmarks_var.get()

        try:
            res = PDFEngine.merge_full_files(self.merge_files_list, out_d, out_name, bookmarks)
            if res:
                self.log(f"Successfully merged into: {res.name}", is_success=True)
                messagebox.showinfo("Success", f"Merged {len(self.merge_files_list)} files into:\n{res.name}")
        except Exception as e:
            self.log(f"Merge Error: {e}")
            messagebox.showerror("Error", str(e))

    # --- TAB 3: FOLDER MERGE ---
    def _build_folder_tab(self):
        f = tk.Frame(self.tab_folder, bg=COLOR_BG, padx=16, pady=16)
        f.pack(fill="both", expand=True)

        self.folder_card = tk.Frame(f, bg=COLOR_CARD, padx=16, pady=16)
        self.folder_card.pack(fill="x", pady=(0, 16))

        h_folder = tk.Frame(self.folder_card, bg=COLOR_CARD)
        h_folder.pack(fill="x")
        tk.Label(h_folder, text="DIRECTORY TO MERGE", font=("Segoe UI", 9, "bold"), bg=COLOR_CARD, fg=COLOR_MUTED).pack(side="left")
        tk.Label(h_folder, text="💡 Drag & drop folder or PDF here", font=("Segoe UI", 8), bg=COLOR_CARD, fg=COLOR_ACCENT).pack(side="right")

        r1 = tk.Frame(self.folder_card, bg=COLOR_CARD)
        r1.pack(fill="x", pady=(8, 12))

        self.entry_folder = tk.Entry(r1, font=("Segoe UI", 10), bg=COLOR_BG, fg="#ffffff", relief="flat", bd=6)
        self.entry_folder.pack(side="left", fill="x", expand=True, padx=(0, 8))

        btn_browse_f = tk.Button(r1, text="Browse Folder...", command=self.browse_folder_merge,
                                 bg=COLOR_ACCENT, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=4, cursor="hand2")
        btn_browse_f.pack(side="right")

        tk.Label(self.folder_card, text="Output Filename:", font=("Segoe UI", 9), bg=COLOR_CARD, fg=COLOR_TEXT).pack(anchor="w")
        self.entry_folder_out = tk.Entry(self.folder_card, font=("Segoe UI", 10), bg=COLOR_BG, fg="#ffffff", relief="flat", bd=6)
        self.entry_folder_out.insert(0, "merged_folder.pdf")
        self.entry_folder_out.pack(fill="x", pady=(4, 8))

        btn_run_folder = tk.Button(f, text="Merge Entire Folder (Natural Sort)", command=self.run_folder_merge,
                                   bg=COLOR_ACCENT, fg="#ffffff", font=("Segoe UI", 11, "bold"),
                                   relief="flat", pady=10, cursor="hand2")
        btn_run_folder.pack(fill="x")

    def browse_folder_merge(self):
        d = filedialog.askdirectory()
        if d:
            self.entry_folder.delete(0, "end")
            self.entry_folder.insert(0, d)
            p = Path(d)
            pdfs = [x for x in p.iterdir() if x.is_file() and x.suffix.lower() == '.pdf']
            self.log(f"Detected {len(pdfs)} PDF file(s) in folder.")

    def run_folder_merge(self):
        d_str = self.entry_folder.get().strip()
        if not d_str or not Path(d_str).is_dir():
            messagebox.showwarning("Warning", "Please select a valid folder.")
            return

        out_name = self.entry_folder_out.get().strip() or "merged_folder.pdf"
        out_d = Path(self.entry_out_dir.get().strip()).resolve()

        try:
            res = PDFEngine.merge_folder(Path(d_str), out_d, out_name)
            if res:
                self.log(f"Folder merged into: {res.name}", is_success=True)
                messagebox.showinfo("Success", f"Merged folder into:\n{res.name}")
        except Exception as e:
            self.log(f"Error: {e}")
            messagebox.showerror("Error", str(e))

    # --- TAB 4: CROSS-PDF STUDIO ---
    def _build_cross_tab(self):
        f = tk.Frame(self.tab_cross, bg=COLOR_BG, padx=16, pady=16)
        f.pack(fill="both", expand=True)

        # Top library
        self.cross_lib_card = tk.Frame(f, bg=COLOR_CARD, padx=12, pady=10)
        self.cross_lib_card.pack(fill="x", pady=(0, 10))

        tk.Label(self.cross_lib_card, text="SOURCE LIBRARY (ALIASES)", font=("Segoe UI", 9, "bold"), bg=COLOR_CARD, fg=COLOR_MUTED).pack(side="left")
        tk.Label(self.cross_lib_card, text="💡 Drag & drop source PDFs directly here", font=("Segoe UI", 8), bg=COLOR_CARD, fg=COLOR_ACCENT).pack(side="left", padx=12)
        tk.Button(self.cross_lib_card, text="+ Add Source PDFs", command=self.add_cross_source,
                  bg=COLOR_ACCENT, fg="#ffffff", font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=2, cursor="hand2").pack(side="right")

        self.cross_listbox = tk.Listbox(f, height=4, font=("Segoe UI", 9), bg=COLOR_CARD, fg=COLOR_TEXT, relief="flat", bd=4)
        self.cross_listbox.pack(fill="x", pady=(0, 10))

        # Subsets editor
        sub_card = tk.Frame(f, bg=COLOR_CARD, padx=14, pady=12)
        sub_card.pack(fill="both", expand=True, pady=(0, 10))

        tk.Label(sub_card, text="SUBSET DEFINITIONS", font=("Segoe UI", 9, "bold"), bg=COLOR_CARD, fg=COLOR_MUTED).pack(anchor="w")

        add_row = tk.Frame(sub_card, bg=COLOR_CARD)
        add_row.pack(fill="x", pady=(8, 8))

        tk.Label(add_row, text="Name:", font=("Segoe UI", 8), bg=COLOR_CARD, fg=COLOR_MUTED).pack(side="left")
        self.entry_sub_name = tk.Entry(add_row, width=14, font=("Segoe UI", 9), bg=COLOR_BG, fg="#ffffff", relief="flat", bd=4)
        self.entry_sub_name.pack(side="left", padx=4)

        tk.Label(add_row, text="Seq (e.g. A:1-5; B:10):", font=("Segoe UI", 8), bg=COLOR_CARD, fg=COLOR_MUTED).pack(side="left", padx=(8, 0))
        self.entry_sub_seq = tk.Entry(add_row, font=("Segoe UI", 9), bg=COLOR_BG, fg="#ffffff", relief="flat", bd=4)
        self.entry_sub_seq.pack(side="left", fill="x", expand=True, padx=4)

        tk.Button(add_row, text="+ Add Subset", command=self.add_subset_entry,
                  bg=COLOR_ACCENT, fg="#ffffff", font=("Segoe UI", 8, "bold"), relief="flat", padx=8, cursor="hand2").pack(side="right")

        self.subsets_listbox = tk.Listbox(sub_card, font=("Segoe UI", 9), bg=COLOR_BG, fg=COLOR_TEXT, relief="flat", bd=4)
        self.subsets_listbox.pack(fill="both", expand=True)

        btn_run_cross = tk.Button(f, text="Export All Defined Subsets", command=self.run_cross_batch,
                                  bg=COLOR_ACCENT, fg="#ffffff", font=("Segoe UI", 11, "bold"),
                                  relief="flat", pady=10, cursor="hand2")
        btn_run_cross.pack(fill="x")

    def add_cross_source(self):
        files = filedialog.askopenfilenames(filetypes=[("PDF Files", "*.pdf")])
        for f in files:
            p = Path(f).resolve()
            idx = len(self.cross_library)
            alias = chr(65 + idx) if idx < 26 else f"F{idx+1}"
            info = PDFEngine.inspect_pdf(p)
            self.cross_library[alias] = {
                "path": p,
                "offset": 0,
                "reader": info
            }
            self.cross_listbox.insert("end", f" [{alias}] -> {p.name} ({info['pages']} pages)")
        self.log(f"Library updated with {len(files)} new source(s).")

    def add_subset_entry(self):
        name = self.entry_sub_name.get().strip() or f"Subset_{len(self.cross_subsets)+1}"
        seq = self.entry_sub_seq.get().strip()
        if not seq:
            messagebox.showwarning("Warning", "Sequence cannot be empty.")
            return

        cfg = SubsetConfig(name=name, seq=seq, filename=f"{name}.pdf")
        self.cross_subsets.append(cfg)
        self.subsets_listbox.insert("end", f" • [{name}] -> {seq}")
        self.entry_sub_name.delete(0, "end")
        self.entry_sub_seq.delete(0, "end")

    def run_cross_batch(self):
        if not self.cross_library:
            messagebox.showwarning("Warning", "No source PDFs loaded in library.")
            return
        if not self.cross_subsets:
            messagebox.showwarning("Warning", "No subsets defined.")
            return

        out_d = Path(self.entry_out_dir.get().strip()).resolve()
        
        # Load reader objects
        engine_lib = {}
        for alias, item in self.cross_library.items():
            from pypdf import PdfReader
            engine_lib[alias] = {
                "path": item["path"],
                "offset": item["offset"],
                "reader": PdfReader(item["path"])
            }

        try:
            created = PDFEngine.process_batch_subsets(engine_lib, self.cross_subsets, out_d)
            self.log(f"Batch completed! Created {len(created)} file(s).", is_success=True)
            messagebox.showinfo("Success", f"Created {len(created)} subset file(s) in output directory.")
        except Exception as e:
            self.log(f"Batch Error: {e}")
            messagebox.showerror("Error", str(e))

    # --- GLOBAL HELPERS ---
    def change_output_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.output_dir = Path(d).resolve()
            self.entry_out_dir.delete(0, "end")
            self.entry_out_dir.insert(0, str(self.output_dir))

    # --- DRAG AND DROP HANDLERS ---
    def _parse_dropped_paths(self, data: str) -> List[Path]:
        """Safely parse dropped files from TkinterDnD event data."""
        if not data:
            return []
        try:
            items = self.tk.splitlist(data)
        except Exception:
            items = [data]
        
        results = []
        for item in items:
            p_str = item.strip().strip('{}').strip('"').strip("'")
            if p_str:
                p = Path(p_str).resolve()
                if p.exists():
                    results.append(p)
        return results

    def _on_drag_enter(self, widget, color="#1e2238"):
        try:
            widget.config(bg=color)
        except Exception:
            pass

    def _on_drag_leave(self, widget, color=COLOR_CARD):
        try:
            widget.config(bg=color)
        except Exception:
            pass

    def _on_split_drop(self, event):
        self._on_drag_leave(self.card1, COLOR_CARD)
        paths = self._parse_dropped_paths(event.data)
        pdf_files = [p for p in paths if p.is_file() and p.suffix.lower() == ".pdf"]
        if not pdf_files:
            self.log("Dropped file is not a PDF.", is_success=False)
            return
        self._load_split_pdf(pdf_files[0])

    def _on_merge_drop(self, event):
        self._on_drag_leave(self.merge_listbox, COLOR_CARD)
        self._on_drag_leave(self.merge_list_frame, COLOR_CARD)
        paths = self._parse_dropped_paths(event.data)
        pdf_files = [p for p in paths if p.is_file() and p.suffix.lower() == ".pdf"]
        added = 0
        for p in pdf_files:
            if p not in self.merge_files_list:
                self.merge_files_list.append(p)
                self.merge_listbox.insert("end", f" {p.name}")
                added += 1
        if added > 0:
            self.log(f"Added {added} PDF(s) to merge queue. Total: {len(self.merge_files_list)} file(s).", is_success=True)
        else:
            self.log("No new PDF files were added (duplicates or non-PDFs).")

    def _on_folder_drop(self, event):
        self._on_drag_leave(self.folder_card, COLOR_CARD)
        paths = self._parse_dropped_paths(event.data)
        if not paths:
            return
        target = paths[0]
        target_dir = target if target.is_dir() else target.parent
        self.entry_folder.delete(0, "end")
        self.entry_folder.insert(0, str(target_dir))
        pdfs = [x for x in target_dir.iterdir() if x.is_file() and x.suffix.lower() == '.pdf']
        self.log(f"Selected folder via Drag & Drop: {target_dir.name} ({len(pdfs)} PDF(s) detected).", is_success=True)

    def _on_cross_drop(self, event):
        self._on_drag_leave(self.cross_listbox, COLOR_CARD)
        self._on_drag_leave(self.cross_lib_card, COLOR_CARD)
        paths = self._parse_dropped_paths(event.data)
        pdf_files = [p for p in paths if p.is_file() and p.suffix.lower() == ".pdf"]
        added = 0
        for p in pdf_files:
            alias = chr(ord('A') + len(self.cross_library))
            if alias not in self.cross_library:
                try:
                    info = PDFEngine.inspect_pdf(p)
                    self.cross_library[alias] = {
                        "path": p,
                        "offset": 0,
                        "pages": info["pages"]
                    }
                    self.cross_listbox.insert("end", f" [{alias}] {p.name} ({info['pages']} pages)")
                    added += 1
                except Exception as e:
                    self.log(f"Failed to inspect {p.name}: {e}")
        if added > 0:
            self.log(f"Added {added} source PDF(s) to Cross Library.", is_success=True)

    def _setup_dnd(self):
        if not HAS_DND:
            return

        # 1. Split Card Drop Target
        try:
            self.drop_target_register(self.card1, DND_FILES)
            self.dnd_bind(self.card1, '<<DropEnter>>', lambda e: self._on_drag_enter(self.card1, "#1e2238"))
            self.dnd_bind(self.card1, '<<DropLeave>>', lambda e: self._on_drag_leave(self.card1, COLOR_CARD))
            self.dnd_bind(self.card1, '<<Drop>>', self._on_split_drop)
        except Exception:
            pass

        # 2. Merge Listbox & Frame Drop Targets
        try:
            self.drop_target_register(self.merge_listbox, DND_FILES)
            self.dnd_bind(self.merge_listbox, '<<DropEnter>>', lambda e: self._on_drag_enter(self.merge_listbox, "#1e2238"))
            self.dnd_bind(self.merge_listbox, '<<DropLeave>>', lambda e: self._on_drag_leave(self.merge_listbox, COLOR_CARD))
            self.dnd_bind(self.merge_listbox, '<<Drop>>', self._on_merge_drop)

            self.drop_target_register(self.merge_list_frame, DND_FILES)
            self.dnd_bind(self.merge_list_frame, '<<DropEnter>>', lambda e: self._on_drag_enter(self.merge_list_frame, "#1e2238"))
            self.dnd_bind(self.merge_list_frame, '<<DropLeave>>', lambda e: self._on_drag_leave(self.merge_list_frame, COLOR_CARD))
            self.dnd_bind(self.merge_list_frame, '<<Drop>>', self._on_merge_drop)
        except Exception:
            pass

        # 3. Folder Card Drop Target
        try:
            self.drop_target_register(self.folder_card, DND_FILES)
            self.dnd_bind(self.folder_card, '<<DropEnter>>', lambda e: self._on_drag_enter(self.folder_card, "#1e2238"))
            self.dnd_bind(self.folder_card, '<<DropLeave>>', lambda e: self._on_drag_leave(self.folder_card, COLOR_CARD))
            self.dnd_bind(self.folder_card, '<<Drop>>', self._on_folder_drop)
        except Exception:
            pass

        # 4. Cross-PDF Studio Drop Targets
        try:
            self.drop_target_register(self.cross_listbox, DND_FILES)
            self.dnd_bind(self.cross_listbox, '<<DropEnter>>', lambda e: self._on_drag_enter(self.cross_listbox, "#1e2238"))
            self.dnd_bind(self.cross_listbox, '<<DropLeave>>', lambda e: self._on_drag_leave(self.cross_listbox, COLOR_CARD))
            self.dnd_bind(self.cross_listbox, '<<Drop>>', self._on_cross_drop)

            self.drop_target_register(self.cross_lib_card, DND_FILES)
            self.dnd_bind(self.cross_lib_card, '<<DropEnter>>', lambda e: self._on_drag_enter(self.cross_lib_card, "#1e2238"))
            self.dnd_bind(self.cross_lib_card, '<<DropLeave>>', lambda e: self._on_drag_leave(self.cross_lib_card, COLOR_CARD))
            self.dnd_bind(self.cross_lib_card, '<<Drop>>', self._on_cross_drop)
        except Exception:
            pass

    def open_output_folder(self):
        d = Path(self.entry_out_dir.get().strip()).resolve()
        if not d.exists():
            d.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(d)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open directory: {e}")

def main():
    if sys.platform == "win32":
        try:
            import ctypes
            # Distinct Windows Taskbar App ID (prevents generic python grouping)
            app_id = "LocalUtilities.PDFStudioPro.Desktop.3.0"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
            # High-DPI awareness for crisp rendering
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    app = ModernPDFApp()
    app.mainloop()

if __name__ == "__main__":
    main()
