#!/usr/bin/env python3
"""
pdf_processor_pro_v2.py
Enterprise-grade PDF manipulation tool.
Enhanced Mode 4: Multiple Sources -> Multiple Subset Files.
"""

import os
import sys
import re
import shlex
from pathlib import Path
from pypdf import PdfReader, PdfWriter

# --- UTILITIES & VALIDATION ---

def parse_ranges(range_str):
    """Parse '5-10,15,20-25' into [(5,10), (15,15), (20,25)]."""
    ranges = []
    parts = [p.strip() for p in range_str.split(",") if p.strip()]
    if not parts:
        raise ValueError("No page ranges provided.")

    for part in parts:
        if "-" in part:
            try:
                start_str, end_str = part.split("-", 1)
                start, end = int(start_str.strip()), int(end_str.strip())
            except ValueError:
                raise ValueError(f"Invalid range format: '{part}'")
        else:
            try:
                start = end = int(part.strip())
            except ValueError:
                raise ValueError(f"Invalid page number: '{part}'")

        if start < 1 or end < 1:
            raise ValueError(f"Page numbers must be 1 or greater: '{part}'")
        if start > end:
            raise ValueError(f"Range start is after its end: '{part}'")
        ranges.append((start, end))
    return ranges

def get_paths_interactively():
    """Safe path collection using shlex for bulk drag-and-drop."""
    paths = []
    print("\n--- File Input ---")
    print("Drag and drop your PDF files. Type 'done' or press Enter to finish.")
    
    while True:
        raw_input = input(f"Input paths (Current count: {len(paths)}): ").strip()
        if raw_input.lower() == 'done' or not raw_input:
            break
        try:
            split_paths = shlex.split(raw_input)
            for p in split_paths:
                clean_path = Path(p.strip().strip('"').strip("'")).resolve()
                if clean_path.is_file() and clean_path.suffix.lower() == '.pdf':
                    paths.append(clean_path)
                    print(f"  [OK] Added: {clean_path.name}")
                else:
                    print(f"  [SKIP] Invalid PDF file: {p}")
        except ValueError as e:
            print(f"  [ERROR] Parsing failure: {e}")
    return paths

# --- ENGINE CORE ---

class PDFEngine:
    @staticmethod
    def sanitize_filename(filename):
        """Prevent path traversal attacks."""
        if not filename:
            return "output_result.pdf"
        name = os.path.basename(filename)
        if not name.lower().endswith(".pdf"):
            name += ".pdf"
        return name

    @staticmethod
    def extract_pages(reader, start, end):
        """Safely extract a range of pages."""
        return [reader.pages[i] for i in range(start - 1, end)]

    @classmethod
    def merge_full_files(cls, file_paths, output_dir, output_name):
        writer = PdfWriter()
        total_pages = 0
        for path in file_paths:
            try:
                print(f"  Processing {path.name}...")
                reader = PdfReader(path)
                for page in reader.pages:
                    writer.add_page(page)
                    total_pages += 1
            except Exception as e:
                print(f"  [ERROR] Failed to read {path.name}: {e}. Skipping.")

        out_path = Path(output_dir) / cls.sanitize_filename(output_name)
        with open(out_path, "wb") as f:
            writer.write(f)
        print(f"\nSuccessfully merged {total_pages} pages into: {out_path}")

    @classmethod
    def process_batch_subsets(cls, library, subset_configs, output_dir):
        """
        Processes multiple subset definitions into multiple files.
        subset_configs: [{'name': 'Sub1', 'seq': 'A:1-2; B:3-4'}, ...]
        """
        # 1. Batch Manifest Generation
        all_manifests = [] # List of (filename, [page_objects])
        
        print("\n--- Generating Batch Manifest ---")
        for i, config in enumerate(subset_configs):
            subset_name = config['name'] or f"Subset_{i+1}"
            filename = config['filename'] or f"{subset_name}.pdf"
            safe_filename = cls.sanitize_filename(filename)
            
            current_subset_pages = []
            segments = [s.strip() for s in re.split(r'[;\n]+', config['seq']) if s.strip()]
            
            print(f"\n Planning [{subset_name}] -> {safe_filename}:")
            for segment in segments:
                if ":" not in segment:
                    print(f"  [!] Skipping invalid segment: {segment}")
                    continue
                
                alias, range_part = segment.split(":", 1)
                alias = alias.strip()
                
                if alias not in library:
                    print(f"  [!] Alias '{alias}' not found. Skipping.")
                    continue
                
                try:
                    user_ranges = parse_ranges(range_part)
                    lib_item = library[alias]
                    reader = lib_item['reader']
                    offset = lib_item['offset']
                    
                    for start, end in user_ranges:
                        p_start, p_end = start + offset, end + offset
                        if p_start < 1 or p_end > len(reader.pages):
                            print(f"  [!] {alias}: Range {start}-{end} out of bounds. Skipping.")
                            continue
                        
                        current_subset_pages.append({'reader': reader, 'start': p_start, 'end': p_end, 'alias': alias})
                        print(f"    + {alias} (pages {start}-{end})")
                except Exception as e:
                    print(f"  [!] Error in {alias} range: {e}")
            
            all_manifests.append({'filename': safe_filename, 'pages': current_subset_pages})

        if not all_manifests:
            print("\nNo valid subset data found. Aborting.")
            return

        print("\n" + "="*30)
        print(f"BATCH SUMMARY: {len(all_manifests)} files to be created.")
        print("="*30)
        confirm = input("Proceed with batch writing? (y/n): ").strip().lower()
        if confirm != 'y':
            print("Operation cancelled.")
            return

        # 2. Batch Execution
        for item in all_manifests:
            try:
                print(f"Writing {item['filename']}...")
                writer = PdfWriter()
                page_count = 0
                for page_info in item['pages']:
                    for page in cls.extract_pages(page_info['reader'], page_info['start'], page_info['end']):
                        writer.add_page(page)
                        page_count += 1
                
                out_path = Path(output_dir) / item['filename']
                with open(out_path, "wb") as f:
                    writer.write(f)
                print(f"  [DONE] Saved {page_count} pages.")
            except Exception as e:
                print(f"  [ERROR] Critical failure writing {item['filename']}: {e}")

# --- INTERACTIVE INTERFACE ---

def run_interactive():
    print("\n========================================")
    print("   PRO PDF PROCESSOR - ENTERPRISE v2.0  ")
    print("========================================")
    print("[1] Split one PDF")
    print("[2] Merge multiple PDFs (Full files)")
    print("[3] Merge entire folder")
    print("[4] Advanced Batch Cross-PDF Subsets")
    
    choice = input("\nSelect mode (1-4): ").strip()

    if choice == '1':
        pdf_path = Path(input("Drag & Drop PDF file: ").strip().strip('"').strip("'")).resolve()
        if not pdf_path.is_file(): sys.exit("Invalid file.")
        page_mode = input("Ranges PDF or printed? [pdf/printed]: ").strip().lower()
        offset = 0
        if page_mode == "printed":
            try:
                offset = int(input("  PDF page of reference: ")) - int(input("  Printed page of same page: "))
            except ValueError: print("  Using offset 0.")
        range_str = input("Ranges (e.g. 1-5, 10): ").strip()
        sub_mode = input("Sub-mode: 'separate' or 'merge_ranges'? ").strip().lower()
        return {"mode": sub_mode, "pdf_path": pdf_path, "range_str": range_str, "offset": offset}

    elif choice == '2':
        pdf_paths = get_paths_interactively()
        if not pdf_paths: sys.exit("No files provided.")
        return {"mode": "merge_files", "pdf_paths": pdf_paths}

    elif choice == '3':
        folder_path = Path(input("Drag & Drop folder: ").strip().strip('"').strip("'")).resolve()
        if not folder_path.is_dir(): sys.exit("Invalid directory.")
        pdf_paths = sorted(list(folder_path.glob("*.pdf")))
        return {"mode": "merge_folder", "pdf_paths": pdf_paths}

    elif choice == '4':
        pdf_paths = get_paths_interactively()
        if not pdf_paths: sys.exit("No files provided.")
        
        file_library = {}
        print("\n--- Building Cached Library ---")
        for i, path in enumerate(pdf_paths):
            alias = chr(65 + i) if i < 26 else f"F{i+1}"
            print(f"\nConfiguring [{alias}]: {path.name}")
            mode = input(f"  Mode for {alias}? [pdf/printed]: ").strip().lower()
            offset = 0
            if mode == "printed":
                try:
                    offset = int(input(f"    PDF page of reference: ")) - int(input(f"    Printed page of same page: "))
                except ValueError: print("    Defaulting to offset 0.")
            file_library[alias] = {'path': path, 'offset': offset, 'reader': PdfReader(path)}
        
        # Collect multiple subset definitions
        subset_configs = []
        print("\n--- Define your Subsets ---")
        print("You can define multiple output files. Type 'done' when finished.")
        
        while True:
            print(f"\nSubset #{len(subset_configs) + 1}:")
            name = input("  Name for this subset (e.g., 'Introduction' or leave blank): ").strip()
            seq = input("  Sequence (e.g., 'A:1-5; B:10-20; A:30'): ").strip()
            if not seq:
                print("  [!] Sequence cannot be empty. Skipping this subset.")
                continue
            fname = input("  Output filename (leave blank for default): ").strip()
            
            subset_configs.append({'name': name, 'seq': seq, 'filename': fname})
            
            cont = input("\nAdd another subset? (y/n): ").strip().lower()
            if cont != 'y':
                break
                
        return {"mode": "cross_subset_batch", "library": file_library, "subsets": subset_configs}

    sys.exit("Invalid selection.")

def main():
    try:
        config = run_interactive()
        out_dir_input = Path(input("\nOutput folder (blank for current): ").strip() or ".").resolve()
        out_dir_input.mkdir(parents=True, exist_ok=True)
        engine = PDFEngine()

        if config["mode"] in ("merge_files", "merge_folder"):
            output_name = input("Output filename (blank for default): ").strip()
            engine.merge_full_files(config["pdf_paths"], out_dir_input, output_name)

        elif config["mode"] == "cross_subset_batch":
            engine.process_batch_subsets(config["library"], config["subsets"], out_dir_input)

        elif config["mode"] in ("separate", "merge_ranges"):
            pdf_path = config["pdf_path"]
            reader = PdfReader(pdf_path)
            user_ranges = parse_ranges(config["range_str"])
            
            if config["mode"] == "separate":
                base_name = pdf_path.stem
                for (s, e), (us, ue) in zip([(rs + config["offset"], re + config["offset"]) for rs, re in user_ranges], user_ranges):
                    try:
                        writer = PdfWriter()
                        for page in engine.extract_pages(reader, s, e): writer.add_page(page)
                        label = f"{us}-{ue}" if us != ue else f"{us}"
                        with open(out_dir_input / f"{base_name}_{label}.pdf", "wb") as f: writer.write(f)
                    except Exception as e: print(f"  [ERROR] Range {us}-{ue} failed: {e}")
            else:
                output_name = input("Output filename (blank for default): ").strip()
                writer = PdfWriter()
                for rs, re in user_ranges:
                    try:
                        for page in engine.extract_pages(reader, rs + config["offset"], re + config["offset"]):
                            writer.add_page(page)
                    except Exception as e: print(f"  [ERROR] Range {rs}-{re} failed: {e}")
                with open(out_dir_input / engine.sanitize_filename(output_name), "wb") as f:
                    writer.write(f)

    except Exception as e:
        print(f"\n[CRITICAL SYSTEM ERROR]: {e}")

if __name__ == "__main__":
    main()