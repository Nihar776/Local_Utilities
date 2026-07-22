#!/usr/bin/env python3
"""
pdf_range_splitter.py

Extract page ranges from any PDF - either as separate PDFs (one file per
range) or merged into a single combined PDF.

Command-line usage:
    python pdf_range_splitter.py input.pdf -r "5-10,15,20-25" -m separate
    python pdf_range_splitter.py input.pdf -r "5-10,15,20-25" -m merge -o canon.pdf

Interactive usage (just run it with no arguments and answer the prompts):
    python pdf_range_splitter.py

Notes:
- Page numbers are 1-indexed and inclusive, matching what you see in a PDF
  viewer (page 1 is the first page of the file, not the printed page number
  if the book has an unnumbered preface).
- Ranges are comma-separated. A single page and a range can be mixed freely,
  e.g. "3,5-10,42".
- Requires pypdf: pip install pypdf --break-system-packages
"""

import argparse
import os
import sys

from pypdf import PdfReader, PdfWriter


def parse_ranges(range_str, max_pages):
    """Parse '5-10,15,20-25' into [(5,10), (15,15), (20,25)], validated."""
    ranges = []
    parts = [p.strip() for p in range_str.split(",") if p.strip()]
    if not parts:
        raise ValueError("No page ranges provided.")

    for part in parts:
        if "-" in part:
            start_str, end_str = part.split("-", 1)
            start, end = int(start_str.strip()), int(end_str.strip())
        else:
            start = end = int(part.strip())

        if start < 1 or end < 1:
            raise ValueError(f"Page numbers must be 1 or greater: '{part}'")
        if start > end:
            raise ValueError(f"Range start is after its end: '{part}'")
        if end > max_pages:
            raise ValueError(f"Range '{part}' goes past the last page ({max_pages}).")

        ranges.append((start, end))

    return ranges


def extract_pages(reader, start, end):
    """Pages for a 1-indexed inclusive range."""
    return [reader.pages[i] for i in range(start - 1, end)]


def make_separate_pdfs(reader, ranges, input_path, output_dir):
    base = os.path.splitext(os.path.basename(input_path))[0]
    written = []
    for start, end in ranges:
        writer = PdfWriter()
        for page in extract_pages(reader, start, end):
            writer.add_page(page)
        label = f"{start}-{end}" if start != end else f"{start}"
        out_path = os.path.join(output_dir, f"{base}_pages_{label}.pdf")
        with open(out_path, "wb") as f:
            writer.write(f)
        written.append(out_path)
        print(f"  wrote {out_path}  ({end - start + 1} pages)")
    return written


def make_merged_pdf(reader, ranges, input_path, output_dir, output_name):
    writer = PdfWriter()
    total = 0
    for start, end in ranges:
        for page in extract_pages(reader, start, end):
            writer.add_page(page)
            total += 1

    base = os.path.splitext(os.path.basename(input_path))[0]
    out_name = output_name or f"{base}_merged.pdf"
    if not out_name.lower().endswith(".pdf"):
        out_name += ".pdf"
    out_path = os.path.join(output_dir, out_name)
    with open(out_path, "wb") as f:
        writer.write(f)
    print(f"  wrote {out_path}  ({total} pages total)")
    return out_path


def run_interactive():
    pdf_path = input("Path to the PDF file: ").strip().strip('"')
    range_str = input("Page range(s) to extract (e.g. 5-10,15,20-25): ").strip()

    mode = ""
    while mode not in ("separate", "merge"):
        mode = input(
            "Mode - 'separate' (one PDF per range) or 'merge' (one combined PDF)? "
        ).strip().lower()

    output_name = None
    output_dir = "."
    if mode == "merge":
        output_name = input(
            "Output filename for the merged PDF (leave blank for default): "
        ).strip() or None

    out_dir_input = input(
        "Output folder (leave blank for current directory): "
    ).strip()
    if out_dir_input:
        output_dir = out_dir_input

    return pdf_path, range_str, mode, output_name, output_dir


def main():
    parser = argparse.ArgumentParser(
        description="Extract page ranges from a PDF: as separate files, or merged into one."
    )
    parser.add_argument("pdf", nargs="?", help="Path to the input PDF")
    parser.add_argument(
        "-r", "--ranges",
        help="Page ranges, 1-indexed and inclusive, e.g. '5-10,15,20-25'",
    )
    parser.add_argument(
        "-m", "--mode", choices=["separate", "merge"],
        help="'separate' = one PDF per range, 'merge' = combine all ranges into one PDF",
    )
    parser.add_argument(
        "-o", "--output",
        help="Output filename for merged mode (ignored in separate mode)",
    )
    parser.add_argument(
        "-d", "--output-dir", default=".",
        help="Directory to write output file(s) into (default: current directory)",
    )
    args = parser.parse_args()

    if args.pdf and args.ranges and args.mode:
        pdf_path = args.pdf
        range_str = args.ranges
        mode = args.mode
        output_name = args.output
        output_dir = args.output_dir
    else:
        pdf_path, range_str, mode, output_name, output_dir = run_interactive()

    if not os.path.isfile(pdf_path):
        sys.exit(f"Error: file not found: {pdf_path}")

    os.makedirs(output_dir, exist_ok=True)

    reader = PdfReader(pdf_path)
    max_pages = len(reader.pages)
    print(f"'{pdf_path}' has {max_pages} pages.")

    try:
        ranges = parse_ranges(range_str, max_pages)
    except ValueError as e:
        sys.exit(f"Error: {e}")

    print(f"Requested ranges: {ranges}")

    if mode == "separate":
        make_separate_pdfs(reader, ranges, pdf_path, output_dir)
    else:
        make_merged_pdf(reader, ranges, pdf_path, output_dir, output_name)

    print("Done.")


if __name__ == "__main__":
    main()
