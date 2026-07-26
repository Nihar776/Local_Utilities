#!/usr/bin/env python3
"""
pdf_processor.py
Updated version with Cross-PDF Subset extraction and improved Path handling.
"""

import os
import sys
import re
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
    # pypdf is 0-indexed, user input is 1-indexed
    return [reader.pages[i] for i in range(start - 1, end)]

# --- OPERATION FUNCTIONS ---

def merge_multiple_files(file_paths, output_dir, output_name):
    writer = PdfWriter()
    total_pages = 0
    for path in file_paths:
        if not os.path.isfile(path):
            print(f"  Warning: {path} is not a valid file. Skipping.")
            continue
        print(f"  adding {path}...")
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
    return out_path

def create_cross_pdf_subset(subset_requests, output_dir, output_name):
    """
    subset_requests: List of tuples [(path, range_str), ...]
    """
    writer = PdfWriter()
    total_pages = 0
    
    for path, range_str in subset_requests:
        if not os.path.isfile(path):
            print(f"  Warning: File {path} not found. Skipping.")
            continue
        
        print(f"  Extracting {range_str} from {os.path.basename(path)}...")
        reader = PdfReader(path)
        try:
            ranges = parse_ranges(range_str)
            for start, end in ranges:
                for page in extract_pages(reader, start, end):
                    writer.add_page(page)
                    total_pages += 1
        except Exception as e:
            print(f"  Error processing {path}: {e}")

    out_name = output_name or "cross_subset_result.pdf"
    if not out_name.lower().endswith(".pdf"): out_name += ".pdf"
    out_path = os.path.join(output_dir, out_name)
    
    with open(out_path, "wb") as f:
        writer.write(f)
    print(f"  Successfully created subset PDF: {out_path} ({total_pages} pages)")

# --- INTERACTIVE UI ---

def get_paths_interactively():
    """Allows user to drag and drop files one by one."""
    paths = []
    print("\n--- File Input ---")
    print("Drag and drop your PDF files into this window one by one.")
    print("Type 'done' or leave blank and press Enter when finished.")
    
    while True:
        p = input(f"File {len(paths)+1} path: ").strip().strip('"').strip("'")
        if p.lower() == 'done' or not p:
            break
        if os.path.isfile(p):
            paths.append(p)
        else:
            print("  Invalid file path. Please try again.")
    return paths

def run_interactive():
    print("\n--- PDF Processor Mode Selection ---")
    print("[1] Split one PDF (separate files or merged ranges)")
    print("[2] Merge multiple PDFs (Full files)")
    print("[3] Merge entire folder (All PDFs)")
    print("[4] Create Subset from multiple PDFs (Pick pages from different files)")
    
    choice = input("Select mode (1-4): ").strip()

    output_dir = "."
    output_name = None

    if choice == '1':
        # Splitting logic
        pdf_path = input("Drag & Drop the PDF file: ").strip().strip('"').strip("'")
        page_mode = input("Are ranges PDF page numbers or printed numbers? [pdf/printed]: ").strip().lower()
        offset = 0
        if page_mode == "printed":
            anchor_pdf = int(input("  PDF page number of reference page: ").strip())
            anchor_printed = int(input("  Printed page number of same page: ").strip())
            offset = anchor_pdf - anchor_printed
        
        range_str = input("Page range(s) to extract (e.g. 5-10,15): ").strip()
        sub_mode = input("Sub-mode: 'separate' or 'merge_ranges'? ").strip().lower()
        
        # For mode 1, we return a special structure
        return {"mode": sub_mode, "pdf_path": pdf_path, "range_str": range_str, "offset": offset, "page_mode": page_mode}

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
        subset_requests = []
        print("\n--- Cross-PDF Subset Extraction ---")
        print("You will now define which pages to take from which files.")
        while True:
            path = input("\nDrag & Drop PDF file (or leave blank to finish): ").strip().strip('"').strip("'")
            if not path: break
            if not os.path.isfile(path):
                print("Invalid file. Try again.")
                continue
            r_str = input(f"  Enter ranges to take from this file (e.g. 1-2, 5): ").strip()
            subset_requests.append((path, r_str))
        
        if not subset_requests: sys.exit("No ranges defined.")
        return {"mode": "cross_subset", "requests": subset_requests}

    else:
        sys.exit("Invalid selection.")

def main():
    config = run_interactive()
    
    output_name = input("Output filename (leave blank for default): ").strip() or None
    out_dir_input = input("Output folder (leave blank for current directory): ").strip() or "."
    os.makedirs(out_dir_input, exist_ok=True)

    try:
        if config["mode"] == "merge_files" or config["mode"] == "merge_folder":
            merge_multiple_files(config["pdf_paths"], out_dir_input, output_name)

        elif config["mode"] == "cross_subset":
            create_cross_pdf_subset(config["requests"], out_dir_input, output_name)

        elif config["mode"] in ("separate", "merge_ranges"):
            # Handle the single-file split logic from your original script
            pdf_path = config["pdf_path"]
            reader = PdfReader(pdf_path)
            user_ranges = parse_ranges(config["range_str"])
            
            # Apply offset if printed page mode was used
            pdf_ranges = [(s + config["offset"], e + config["offset"]) for s, e in user_ranges]
            
            # Validation
            max_p = len(reader.pages)
            for s, e in pdf_ranges:
                if s < 1 or e > max_p:
                    raise ValueError(f"Range {s}-{e} is out of bounds for {max_p} pages.")

            if config["mode"] == "separate":
                # Reuse the make_separate_pdfs logic
                base = os.path.splitext(os.path.basename(pdf_path))[0]
                for (s, e), (os_s, os_e) in zip(pdf_ranges, user_ranges):
                    writer = PdfWriter()
                    for page in extract_pages(reader, s, e):
                        writer.add_page(page)
                    label = f"{os_s}-{os_e}" if os_s != os_e else f"{os_s}"
                    out_p = os.path.join(out_dir_input, f"{base}_{label}.pdf")
                    with open(out_p, "wb") as f: writer.write(f)
                    print(f"  wrote {out_p}")
            else:
                # Merged ranges logic
                writer = PdfWriter()
                for s, e in pdf_ranges:
                    for page in extract_pages(reader, s, e):
                        writer.add_page(page)
                out_n = output_name or f"merged_subset.pdf"
                if not out_n.lower().endswith(".pdf"): out_n += ".pdf"
                out_p = os.path.join(out_dir_input, out_n)
                with open(out_p, "wb") as f: writer.write(f)
                print(f"  wrote {out_p}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()