#!/usr/bin/env python3
#!/usr/bin/env python3
"""
pdf_range_splitter.py

Extract page ranges from any PDF - either as separate PDFs (one file per
range) or merged into a single combined PDF.

Supports two ways of specifying ranges:
  - PDF page numbers  : the actual page position in the file (page 1 = first
                         page of the PDF, no matter what's printed on it).
  - Printed page numbers : the page number printed on the page itself (what
                         a book's table of contents refers to). Since a book's
                         printed numbering usually starts after an unnumbered
                         preface, this is usually offset from the PDF page
                         number by a constant amount. You give the script one
                         known pair (e.g. "PDF page 9 is printed page 1") and
                         it works out the rest.

Command-line usage (PDF page numbers):
    python pdf_range_splitter.py input.pdf -r "5-10,15,20-25" -m separate

Command-line usage (printed page numbers, with a calibration anchor):
    python pdf_range_splitter.py input.pdf -r "45-52" -m merge \
        --page-mode printed --anchor-pdf 9 --anchor-printed 1

Interactive usage (just run it with no arguments and answer the prompts):
    python pdf_range_splitter.py

Notes:
- All page numbers you type are 1-indexed and inclusive.
- Ranges are comma-separated. A single page and a range can be mixed freely,
  e.g. "3,5-10,42".
- The printed-page-number mode assumes ONE constant offset. If your ranges
  cross a boundary where the numbering scheme changes (e.g. from roman
  numerals in the preface into arabic numerals in the body), pick an anchor
  page from the same section as the range you're extracting.
- Requires pypdf: pip install pypdf --break-system-packages
"""

import argparse
import os
import sys

from pypdf import PdfReader, PdfWriter


def parse_ranges(range_str):
    """Parse '5-10,15,20-25' into [(5,10), (15,15), (20,25)]. No bounds check."""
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

        ranges.append((start, end))

    return ranges


def convert_to_pdf_ranges(user_ranges, offset):
    """Shift printed-page ranges into PDF-page ranges using a constant offset."""
    return [(start + offset, end + offset) for start, end in user_ranges]


def validate_pdf_ranges(pdf_ranges, max_pages, original_ranges, page_mode):
    for (pdf_start, pdf_end), (orig_start, orig_end) in zip(pdf_ranges, original_ranges):
        label = f"{orig_start}-{orig_end}" if orig_start != orig_end else f"{orig_start}"
        if pdf_start < 1 or pdf_end > max_pages:
            where = f"printed page(s) {label}" if page_mode == "printed" else f"page(s) {label}"
            raise ValueError(
                f"{where} maps to PDF pages {pdf_start}-{pdf_end}, which falls "
                f"outside this PDF's actual range (1-{max_pages}). "
                f"Double-check your anchor pair or the range itself."
            )


def extract_pages(reader, start, end):
    """Pages for a 1-indexed inclusive PDF-page range."""
    return [reader.pages[i] for i in range(start - 1, end)]


def make_separate_pdfs(reader, pdf_ranges, labels, input_path, output_dir):
    base = os.path.splitext(os.path.basename(input_path))[0]
    written = []
    for (start, end), label in zip(pdf_ranges, labels):
        writer = PdfWriter()
        for page in extract_pages(reader, start, end):
            writer.add_page(page)
        out_path = os.path.join(output_dir, f"{base}_pages_{label}.pdf")
        with open(out_path, "wb") as f:
            writer.write(f)
        written.append(out_path)
        print(f"  wrote {out_path}  ({end - start + 1} pages)")
    return written


def make_merged_pdf(reader, pdf_ranges, input_path, output_dir, output_name):
    writer = PdfWriter()
    total = 0
    for start, end in pdf_ranges:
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

    page_mode = ""
    while page_mode not in ("pdf", "printed"):
        page_mode = input(
            "Are your ranges in PDF page numbers or printed page numbers? [pdf/printed]: "
        ).strip().lower()

    anchor_pdf = anchor_printed = None
    if page_mode == "printed":
        print(
            "Give one page you can identify both ways, e.g. the page whose "
            "printed number is '1' - what's its actual PDF page position?"
        )
        anchor_pdf = int(input("  PDF page number of that page: ").strip())
        anchor_printed = int(input("  Printed page number of that same page: ").strip())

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

    out_dir_input = input("Output folder (leave blank for current directory): ").strip()
    if out_dir_input:
        output_dir = out_dir_input

    return pdf_path, range_str, mode, output_name, output_dir, page_mode, anchor_pdf, anchor_printed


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
    parser.add_argument(
        "--page-mode", choices=["pdf", "printed"], default="pdf",
        help="Whether -r ranges are PDF page numbers or printed page numbers (default: pdf)",
    )
    parser.add_argument(
        "--anchor-pdf", type=int,
        help="PDF page number of a reference page (required with --page-mode printed)",
    )
    parser.add_argument(
        "--anchor-printed", type=int,
        help="Printed page number of that same reference page (required with --page-mode printed)",
    )
    args = parser.parse_args()

    if args.pdf and args.ranges and args.mode:
        pdf_path = args.pdf
        range_str = args.ranges
        mode = args.mode
        output_name = args.output
        output_dir = args.output_dir
        page_mode = args.page_mode
        anchor_pdf = args.anchor_pdf
        anchor_printed = args.anchor_printed
        if page_mode == "printed" and (anchor_pdf is None or anchor_printed is None):
            sys.exit("Error: --page-mode printed requires both --anchor-pdf and --anchor-printed.")
    else:
        (pdf_path, range_str, mode, output_name, output_dir,
         page_mode, anchor_pdf, anchor_printed) = run_interactive()

    if not os.path.isfile(pdf_path):
        sys.exit(f"Error: file not found: {pdf_path}")

    os.makedirs(output_dir, exist_ok=True)

    reader = PdfReader(pdf_path)
    max_pages = len(reader.pages)
    print(f"'{pdf_path}' has {max_pages} pages.")

    try:
        user_ranges = parse_ranges(range_str)

        if page_mode == "printed":
            offset = anchor_pdf - anchor_printed
            print(f"Calibration: PDF page {anchor_pdf} = printed page {anchor_printed}  (offset {offset:+d})")
            pdf_ranges = convert_to_pdf_ranges(user_ranges, offset)
            for (u_start, u_end), (p_start, p_end) in zip(user_ranges, pdf_ranges):
                u_label = f"{u_start}-{u_end}" if u_start != u_end else f"{u_start}"
                p_label = f"{p_start}-{p_end}" if p_start != p_end else f"{p_start}"
                print(f"  printed {u_label}  ->  PDF {p_label}")
        else:
            pdf_ranges = user_ranges

        validate_pdf_ranges(pdf_ranges, max_pages, user_ranges, page_mode)
    except ValueError as e:
        sys.exit(f"Error: {e}")

    if mode == "separate":
        labels = [
            f"{s}-{e}" if s != e else f"{s}"
            for s, e in user_ranges
        ]
        make_separate_pdfs(reader, pdf_ranges, labels, pdf_path, output_dir)
    else:
        make_merged_pdf(reader, pdf_ranges, pdf_path, output_dir, output_name)

    print("Done.")


if __name__ == "__main__":
    main()
