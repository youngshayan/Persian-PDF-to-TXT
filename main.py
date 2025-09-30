# main.py
import argparse
from pathlib import Path
from src.pdf_extractor import process_pdf_folder as extract_pdfs
from src.fix_texts import process_folder as fix_texts

def parse_args():
    p = argparse.ArgumentParser(
        description="Extract Persian text from PDFs, then normalize/fix the extracted text files."
    )
    p.add_argument("--pdf-input", required=True, type=Path,
                   help="Folder containing PDF files (processed recursively).")
    p.add_argument("--pdf-output", required=True, type=Path,
                   help="Folder to write raw extracted .txt files (mirrors input structure).")
    p.add_argument("--fixed-output", type=Path, default=None,
                   help="Folder to write normalized/fixed text files. "
                        "Default: <pdf-output>_fixed_text_output")
    p.add_argument("--no-debug", action="store_true",
                   help="Disable PDF structure debug logs.")
    p.add_argument("--ext", nargs="*", default=[".txt", ".text", ".md"],
                   help="Text file extensions to normalize in phase 2 (default: .txt .text .md)")
    return p.parse_args()

def main():
    args = parse_args()

    pdf_input: Path = args.pdf_input
    pdf_output: Path = args.pdf_output
    fixed_output: Path = args.fixed_output or Path(str(pdf_output) + "_fixed_text_output")

    # Phase 1: PDF → raw text
    print("🚀 Phase 1: Extracting text from PDFs...")
    extract_pdfs(str(pdf_input), str(pdf_output), debug=not args.no_debug)

    # Phase 2: Raw text → normalized/fixed text
    print("🚀 Phase 2: Normalizing extracted text files...")
    exts = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in args.ext}
    fix_texts(pdf_output, fixed_output, extensions=exts)

    print("✅ Pipeline complete.")
    print(f" - Raw extracted text: {pdf_output}")
    print(f" - Fixed/normalized text: {fixed_output}")

if __name__ == "__main__":
    main()
