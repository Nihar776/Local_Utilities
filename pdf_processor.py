#!/usr/bin/env python3
import os
import sys
import re
import shlex
from pathlib import Path
from pypdf import PdfReader, PdfWriter

# --- CORE LOGIC FUNCTIONS ---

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

def extract_pages(reader, start, end):
    return [reader.pages[i] for i in range(start - 1, end)]

# --- OPERATION FUNCTIONS ---

def merge_multiple_files(file_paths, output_dir, output_name):
    writer = PdfWriter()
    total_pages = 0
    for path in file_paths:
        if not os.path.isfile(path): continue
        reader = PdfReader(path)
        for page in reader.pages:
            writer.add_page(page)
            total_pages += 1

    out_name = output_name or "combined_result.pdf"
    if not out_name.lower().endswith(".pdf"): out_name += ".pdf"
    out_path = os.path.join(output_dir, out_name)
    with open(out_path, "wb") as f:
        writer.write(f)
    print(f"  Successfully merged into {out_path} ({total_pages} total pages)")

def create_cross_pdf_subset(registered_files, sequence_str, output_dir, output_name):
    """
    registered_files: Dict { 'A': {'path': '...', 'offset': 0}, ... }
    sequence_str: String "A:1-5, B:10, A:20-25"
    """
    writer = PdfWriter()
    total_pages = 0
    
    # Split sequence by comma, but ignore commas inside range strings (if any)
    # Example: "A:1-5, 10, B:2-3" -> this is tricky. 
    # Better to split by the pattern 'Alias:'
    
    # We use a regex to find all occurrences of 'Alias:Ranges'
    # This allows users to enter: "A:1-5, 10; B:2-4; A:15" 
    # using semicolon as a clear separator for different files
    steps = [s.strip() for s in sequence_str.split(";") if s.strip()]
    
    for step in steps:
        if ":" not in step:
            print(f"  Warning: Invalid step format '{step}'. Use Alias:Range (e.g., A:1-5)")
            continue
        
        alias, range_part = step.split(":", 1)
        alias = alias.strip()
        
        if alias not in registered_files:
            print(f"  Warning: Alias '{alias}' not registered. Skipping.")
            continue
            
        file_info = registered_files[alias]
        reader = PdfReader(file_info['path'])
        offset = file_info['offset']
        
        try:
            user_ranges = parse_ranges(range_part)
            for start, end in user_ranges:
                # Apply the offset for printed page mode
                pdf_start = start + offset
                pdf_end = end + offset
                
                # Bound check
                if pdf_start < 1 or pdf_end > len(reader.pages):
                    print(f"  Error: Range {start}-{end} for {alias} is out of bounds.")
                    continue
                
                for page in extract_pages(reader, pdf_start, pdf_end):
                    writer.add_page(page)
                    total_pages += 1
        except Exception as e:
            print(f"  Error processing range '{range_part}' for {alias}: {e}")

    out_name = output_name or "cross_subset_result.pdf"
    if not out_name.lower().endswith(".pdf"): out_name += ".pdf"
    out_path = os.path.join(output_dir, out_name)
    with open(out_path, "wb") as f:
        writer.write(f)
    print(f"  Successfully created sequence PDF: {out_path} ({total_pages} pages)")

# --- INTERACTIVE UI ---

def get_paths_interactively():
    paths = []
    print("\n--- File Input ---")
    print("Drag and drop PDF files (one or many). Type 'done' or press Enter when finished.")
    while True:
        raw_input = input(f"Input paths (Count: {len(paths)}): ").strip()
        if raw_input.lower() == 'done' or not raw_input: break
        try:
            split_paths = shlex.split(raw_input)
            for p in split_paths:
                p = p.strip().strip('"').strip("'")
                if os.path.isfile(p):
                    paths.append(p)
                    print(f"  Added: {os.path.basename(p)}")
                else:
                    print(f"  Invalid path skipped: {p}")
        except ValueError as e:
            print(f"  Parsing error: {e}")
    return paths

def run_interactive():
    print("\n--- PDF Processor Mode Selection ---")
    print("[1] Split one PDF (separate files or merged ranges)")
    print("[2] Merge multiple PDFs (Full files)")
    print("[3] Merge entire folder (All PDFs)")
    print("[4] Create Custom Sequence Subset from multiple PDFs")
    
    choice = input("Select mode (1-4): ").strip()

    if choice == '1':
        pdf_path = input("Drag & Drop the PDF file: ").strip().strip('"').strip("'")
        page_mode = input("Are ranges PDF page numbers or printed numbers? [pdf/printed]: ").strip().lower()
        offset = 0
        if page_mode == "printed":
            anchor_pdf = int(input("  PDF page number of reference page: ").strip())
            anchor_printed = int(input("  Printed page number of same page: ").strip())
            offset = anchor_pdf - anchor_printed
        range_str = input("Page range(s) to extract (e.g. 5-10,15): ").strip()
        sub_mode = input("Sub-mode: 'separate' or 'merge_ranges'? ").strip().lower()
        return {"mode": sub_mode, "pdf_path": pdf_path, "range_str": range_str, "offset": offset}

    elif choice == '2':
        pdf_paths = get_paths_interactively()
        if not pdf_paths: sys.exit("No files provided.")
        return {"mode": "merge_files", "pdf_paths": pdf_paths}

    elif choice == '3':
        folder_path = input("Drag & Drop the folder: ").strip().strip('"').strip("'")
        if not os.path.isdir(folder_path): sys.exit("Invalid directory.")
        pdf_paths = sorted([str(f) for f in Path(folder_path).glob("*.pdf")])
        return {"mode": "merge_folder", "pdf_paths": pdf_paths}

    elif choice == '4':
        registered_files = {}
        print("\n--- Phase 1: File Registration ---")
        print("Register your files with a short alias (e.g., A, B, C).")
        while True:
            path = input("\nDrag & Drop PDF (or leave blank to finish): ").strip().strip('"').strip("'")
            if not path: break
            if not os.path.isfile(path):
                print("Invalid file. Try again.")
                continue
            
            alias = input(f"  Enter alias for this file (e.g. 'A'): ").strip()
            if not alias: alias = "Unknown"
            
            # Page mode for this specific file
            page_mode = input(f"  Is this file using printed page numbers? [y/n]: ").strip().lower()
            offset = 0
            if page_mode == 'y':
                try:
                    a_pdf = int(input(f"    PDF page number of reference page in {alias}: ").strip())
                    a_pri = int(input(f"    Printed page number of same page in {alias}: ").strip())
                    offset = a_pdf - a_pri
                except ValueError:
                    print("    Invalid numbers. Defaulting to PDF page numbers (offset 0).")
            
            registered_files[alias] = {'path': path, 'offset': offset}
            print(f"  Registered {alias} -> {os.path.basename(path)}")

        if not registered_files: sys.exit("No files registered.")
        
        print("\n--- Phase 2: Sequencing ---")
        print("Enter the sequence using the format: Alias:Range ; Alias:Range")
        print("Example: A:1-5, 10 ; B:22-30 ; A:15 ; C:1-2")
        print("Use a SEMICOLON (;) to separate different files.")
        sequence_str = input("Sequence: ").strip()
        
        return {"mode": "cross_subset", "registered_files": registered_files, "sequence_str": sequence_str}

    else:
        sys.exit("Invalid selection.")

def main():
    config = run_interactive()
    output_name = input("Output filename (leave blank for default): ").strip() or None
    out_dir_input = input("Output folder (leave blank for current directory): ").strip() or "."
    os.makedirs(out_dir_input, exist_ok=True)

    try:
        if config["mode"] in ("merge_files", "merge_folder"):
            merge_multiple_files(config["pdf_paths"], out_dir_input, output_name)

        elif config["mode"] == "cross_subset":
            create_cross_pdf_subset(config["registered_files"], config["sequence_str"], out_dir_input, output_name)

        elif config["mode"] in ("separate", "merge_ranges"):
            pdf_path = config["pdf_path"]
            reader = PdfReader(pdf_path)
            user_ranges = parse_ranges(config["range_str"])
            pdf_ranges = [(s + config["offset"], e + config["offset"]) for s, e in user_ranges]
            
            max_p = len(reader.pages)
            for s, e in pdf_ranges:
                if s < 1 or e > max_p:
                    raise ValueError(f"Range {s}-{e} out of bounds ({max_p} pages).")

            if config["mode"] == "separate":
                base = os.path.splitext(os.path.basename(pdf_path))[0]
                for (s, e), (os_s, os_e) in zip(pdf_ranges, user_ranges):
                    writer = PdfWriter()
                    for page in extract_pages(reader, s, e): writer.add_page(page)
                    label = f"{os_s}-{os_e}" if os_s != os_e else f"{os_s}"
                    out_p = os.path.join(out_dir_input, f"{base}_{label}.pdf")
                    with open(out_p, "wb") as f: writer.write(f)
                    print(f"  wrote {out_p}")
            else:
                writer = PdfWriter()
                for s, e in pdf_ranges:
                    for page in extract_pages(reader, s, e): writer.add_page(page)
                out_n = output_name or "merged_subset.pdf"
                if not out_n.lower().endswith(".pdf"): out_n += ".pdf"
                out_p = os.path.join(out_dir_input, out_n)
                with open(out_p, "wb") as f: writer.write(f)
                print(f"  wrote {out_p}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()