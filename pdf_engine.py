#!/usr/bin/env python3
"""
pdf_engine.py
Core PDF processing engine shared across CLI, Web App, and Desktop App.
Pure business logic: zero interactive I/O prompts, fully typed, robust Windows path safety.
"""

import os
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple, Dict, Optional, Any
from pypdf import PdfReader, PdfWriter

@dataclass
class SubsetConfig:
    name: str
    seq: str
    filename: str

def natural_sort_key(path: Path):
    """Sort filenames in human order: page1, page2, page10 instead of page1, page10, page2."""
    return [int(text) if text.isdigit() else text.lower() for text in re.split(r'(\d+)', path.name)]

def sanitize_filename(filename: str, fallback: str = "output_result.pdf") -> str:
    """Strip Windows illegal characters and prevent directory traversal."""
    if not filename or not filename.strip():
        name = fallback
    else:
        name = os.path.basename(filename.strip())
    
    # Strip illegal Windows filename characters: \ / : * ? " < > |
    name = re.sub(r'[\\/*?:"<>|]', '_', name).strip()
    
    # Guard against Windows reserved names (CON, PRN, AUX, NUL, COM1-9, LPT1-9)
    stem = Path(name).stem.upper()
    if stem in {"CON", "PRN", "AUX", "NUL"} or re.match(r'^(COM|LPT)[1-9]$', stem):
        name = f"_{name}"
        
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    return name

def get_unique_path(target_path: Path) -> Path:
    """If target_path exists, append (1), (2), etc. to prevent accidental overwrites."""
    if not target_path.exists():
        return target_path
    parent = target_path.parent
    stem = target_path.stem
    counter = 1
    while (parent / f"{stem} ({counter}).pdf").exists():
        counter += 1
    return parent / f"{stem} ({counter}).pdf"

def parse_ranges(range_str: str, max_pages: Optional[int] = None) -> List[Tuple[int, int]]:
    """
    Parse page specifications supporting:
    - '5-10, 15, 20-25'
    - '5-' (from page 5 to max_pages)
    - '-10' (from page 1 to 10)
    - 'all' or '*' (all pages)
    """
    range_str = range_str.strip().lower()
    if range_str in ("all", "*"):
        if max_pages is None:
            raise ValueError("Document page count unknown; cannot evaluate 'all'.")
        return [(1, max_pages)]

    ranges = []
    parts = [p.strip() for p in range_str.split(",") if p.strip()]
    if not parts:
        raise ValueError("No page ranges provided.")

    for part in parts:
        if "-" in part:
            start_str, end_str = part.split("-", 1)
            start_str, end_str = start_str.strip(), end_str.strip()

            if not start_str and not end_str:
                raise ValueError(f"Invalid range: '{part}'")
            start = int(start_str) if start_str else 1
            if not end_str:
                if max_pages is None:
                    raise ValueError(f"Open-ended range '{part}' requires known max pages.")
                end = max_pages
            else:
                end = int(end_str)
        else:
            try:
                start = end = int(part.strip())
            except ValueError:
                raise ValueError(f"Invalid page number: '{part}'")

        if start < 1 or end < 1:
            raise ValueError(f"Page numbers must be 1 or greater: '{part}'")
        if start > end:
            raise ValueError(f"Range start ({start}) is after its end ({end}): '{part}'")
        ranges.append((start, end))

    return ranges

class PDFEngine:
    @staticmethod
    def inspect_pdf(path: Path) -> Dict[str, Any]:
        """Inspects PDF metadata, total pages, and file size."""
        if not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")
        reader = PdfReader(path)
        size_bytes = path.stat().st_size
        return {
            "path": str(path),
            "name": path.name,
            "stem": path.stem,
            "pages": len(reader.pages),
            "size_bytes": size_bytes,
            "size_formatted": f"{size_bytes / 1024:.1f} KB" if size_bytes < 1024*1024 else f"{size_bytes / (1024*1024):.2f} MB",
            "is_encrypted": reader.is_encrypted
        }

    @staticmethod
    def extract_pages(reader: PdfReader, start: int, end: int):
        """Safely extract a range of pages with strict 1-based bounds clamping."""
        total = len(reader.pages)
        safe_start = max(1, start)
        safe_end = min(total, end)
        if safe_start > safe_end:
            return []
        return [reader.pages[i] for i in range(safe_start - 1, safe_end)]

    @classmethod
    def split_single_pdf(cls, pdf_path: Path, user_ranges: List[Tuple[int, int]], 
                         offset: int, sub_mode: str, output_dir: Path, 
                         custom_output_name: str = "") -> List[Path]:
        """
        Split single PDF:
        - sub_mode 'separate': creates one file per range.
        - sub_mode 'merge_ranges': merges selected ranges into a single file.
        """
        reader = PdfReader(pdf_path)
        total_doc_pages = len(reader.pages)
        base_name = pdf_path.stem
        output_dir.mkdir(parents=True, exist_ok=True)
        created_files = []

        if sub_mode == "separate":
            for start, end in user_ranges:
                p_start, p_end = start + offset, end + offset
                pages = cls.extract_pages(reader, p_start, p_end)
                if not pages:
                    continue

                writer = PdfWriter()
                for p in pages:
                    writer.add_page(p)

                label = f"{start}-{end}" if start != end else f"{start}"
                out_path = get_unique_path(output_dir / f"{base_name}_p{label}.pdf")
                with open(out_path, "wb") as f:
                    writer.write(f)
                created_files.append(out_path)

        else: # merge_ranges
            writer = PdfWriter()
            total_added = 0
            for start, end in user_ranges:
                p_start, p_end = start + offset, end + offset
                pages = cls.extract_pages(reader, p_start, p_end)
                for p in pages:
                    writer.add_page(p)
                    total_added += 1

            if total_added > 0:
                target_name = sanitize_filename(custom_output_name, fallback=f"{base_name}_selected.pdf")
                out_path = get_unique_path(output_dir / target_name)
                with open(out_path, "wb") as f:
                    writer.write(f)
                created_files.append(out_path)

        return created_files

    @classmethod
    def merge_full_files(cls, file_paths: List[Path], output_dir: Path, 
                         output_name: str = "merged_output.pdf", 
                         add_bookmarks: bool = True) -> Optional[Path]:
        """
        Merge multiple PDFs into a single file with natural bookmark support.
        """
        if not file_paths:
            return None

        output_dir.mkdir(parents=True, exist_ok=True)
        writer = PdfWriter()
        total_pages = 0

        for path in file_paths:
            try:
                reader = PdfReader(path)
                num_pages = len(reader.pages)
                outline_label = path.stem if add_bookmarks else None
                writer.append(reader, outline_item=outline_label)
                total_pages += num_pages
            except Exception as e:
                print(f"[ERROR] Failed to read {path.name}: {e}")

        if total_pages == 0:
            return None

        safe_name = sanitize_filename(output_name, fallback="merged_output.pdf")
        out_path = get_unique_path(output_dir / safe_name)
        with open(out_path, "wb") as f:
            writer.write(f)

        return out_path

    @classmethod
    def merge_folder(cls, folder_path: Path, output_dir: Path, 
                     output_name: str = "merged_folder.pdf", 
                     add_bookmarks: bool = True) -> Optional[Path]:
        """Finds all PDFs in a folder, sorts naturally, and merges them."""
        if not folder_path.is_dir():
            raise NotADirectoryError(f"Directory not found: {folder_path}")
        
        pdf_paths = [p for p in folder_path.iterdir() if p.is_file() and p.suffix.lower() == '.pdf']
        pdf_paths = sorted(pdf_paths, key=natural_sort_key)
        return cls.merge_full_files(pdf_paths, output_dir, output_name, add_bookmarks)

    @classmethod
    def process_batch_subsets(cls, library: Dict[str, Dict[str, Any]], 
                             subset_configs: List[SubsetConfig], 
                             output_dir: Path) -> List[Path]:
        """
        Processes multi-source cross-subset definitions into multiple output files.
        library format: { 'A': {'path': Path, 'offset': int, 'reader': PdfReader}, ... }
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        created_files = []

        for i, config in enumerate(subset_configs):
            subset_name = config.name or f"Subset_{i+1}"
            filename = config.filename or f"{subset_name}.pdf"
            safe_filename = sanitize_filename(filename, fallback=f"{subset_name}.pdf")

            # Split across semicolons, newlines, or commas followed by alias pattern
            raw_segments = re.split(r'[;\n]+|(?<=[0-9])\s*,\s*(?=[A-Za-z0-9_]+:)', config.seq)
            segments = [s.strip() for s in raw_segments if s.strip()]

            writer = PdfWriter()
            page_count = 0

            for segment in segments:
                if ":" not in segment:
                    continue

                alias, range_part = segment.split(":", 1)
                alias = alias.strip().upper()

                if alias not in library:
                    continue

                lib_item = library[alias]
                reader = lib_item['reader']
                offset = lib_item.get('offset', 0)
                max_doc_pages = len(reader.pages)

                try:
                    user_ranges = parse_ranges(range_part, max_pages=max_doc_pages)
                    for start, end in user_ranges:
                        p_start, p_end = start + offset, end + offset
                        pages = cls.extract_pages(reader, p_start, p_end)
                        for p in pages:
                            writer.add_page(p)
                            page_count += 1
                except Exception as e:
                    print(f"Error parsing segment '{segment}': {e}")

            if page_count > 0:
                out_path = get_unique_path(output_dir / safe_filename)
                with open(out_path, "wb") as f:
                    writer.write(f)
                created_files.append(out_path)

        return created_files
