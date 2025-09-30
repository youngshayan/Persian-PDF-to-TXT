# src/fix_texts.py
# Reads text files under input_root, normalizes Arabic/Persian forms and spacing, writes to output_root.

import os
import io
import sys
from pathlib import Path
import unicodedata
import re

try:
    import chardet  # optional
except Exception:
    chardet = None

ARABIC_RANGES = (
    "\u0600-\u06FF"   # Arabic
    "\u0750-\u077F"   # Arabic Supplement
    "\u08A0-\u08FF"   # Arabic Extended-A
    "\uFB50-\uFDFF"   # Arabic Presentation Forms-A
    "\uFE70-\uFEFF"   # Arabic Presentation Forms-B
)

LETTER_WITH_SPACES_PATTERN = re.compile(
    rf"(?:(?<=\s)|^)(?:[{ARABIC_RANGES}]\s+)(?:[{ARABIC_RANGES}]\s+)*(?:[{ARABIC_RANGES}])(?=(?:\s|$))",
    flags=re.UNICODE
)
SINGLE_ARABIC_CHAR = re.compile(rf"^[{ARABIC_RANGES}]$")

def detect_encoding_bytes(b: bytes):
    if not chardet:
        return None
    try:
        r = chardet.detect(b)
        return r.get("encoding")
    except Exception:
        return None

def read_text_file(path: Path) -> str:
    with open(path, "rb") as f:
        raw = f.read()
    enc = detect_encoding_bytes(raw)
    tried = []
    if enc:
        tried.append(enc)
        try:
            return raw.decode(enc)
        except Exception:
            pass
    for enc in ["utf-8", "utf-16", "utf-16-le", "utf-16-be", "cp1256", "cp1252", "iso-8859-1"]:
        if enc in tried:
            continue
        try:
            return raw.decode(enc)
        except Exception:
            pass
    return raw.decode("utf-8", errors="replace")

def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    # remove control chars except newline, tab, ZWNJ
    text = "".join(ch for ch in text if (ch in {"\n", "\r", "\t", "\u200C"} or ord(ch) >= 32))
    lines = text.splitlines()
    new_lines = []
    for line in lines:
        l = re.sub(r"[ \t]+", " ", line).strip()
        tokens = l.split(" ")
        out_tokens = []
        buffer = []
        for tok in tokens:
            if SINGLE_ARABIC_CHAR.match(tok):
                buffer.append(tok)
            else:
                if len(buffer) >= 2:
                    out_tokens.append("".join(buffer))
                    buffer = []
                elif len(buffer) == 1:
                    out_tokens.append(buffer[0])
                    buffer = []
                out_tokens.append(tok)
        if buffer:
            out_tokens.append("".join(buffer) if len(buffer) >= 2 else buffer[0])
        reconstructed = " ".join(t for t in out_tokens if t != "")
        new_lines.append(reconstructed)
    text = "\n".join(new_lines)

    def _collapse_match(m):
        s = m.group(0)
        return re.sub(r"\s+", "", s)
    text = LETTER_WITH_SPACES_PATTERN.sub(_collapse_match, text)

    text = re.sub(r"\s+([,،:؛\.\?!)])", r"\1", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text

def process_folder(input_root: Path, output_root: Path, extensions=None):
    if extensions is None:
        extensions = {".txt", ".text", ".md"}

    input_root = Path(input_root).resolve()
    output_root = Path(output_root).resolve()
    output_root.mkdir(parents=True, exist_ok=True)

    total = 0
    for root, dirs, files in os.walk(input_root):
        rel_dir = Path(root).relative_to(input_root)
        target_dir = output_root.joinpath(rel_dir)
        target_dir.mkdir(parents=True, exist_ok=True)

        for fname in files:
            fpath = Path(root) / fname
            if fpath.suffix.lower() not in extensions:
                continue
            total += 1
            try:
                src_text = read_text_file(fpath)
            except Exception as e:
                print(f"Error reading {fpath}: {e}", file=sys.stderr)
                continue

            fixed = normalize_text(src_text)
            out_path = target_dir / fname
            try:
                with open(out_path, "w", encoding="utf-8") as wf:
                    wf.write(fixed)
                print(f"Processed and wrote: {out_path}")
            except Exception as e:
                print(f"Error writing {out_path}: {e}", file=sys.stderr)
    print(f"Processing complete. {total} files attempted. Output root: {output_root}")
