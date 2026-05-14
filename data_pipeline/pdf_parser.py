"""
PDF Parser — minimal nougat wrapper.

Three jobs only:
  1. Call nougat via subprocess on the full PDF → get .mmd text
  2. Clean math: replace \( \) with $ so downstream LLMs / renderers handle it
  3. Split by Markdown headings into parent chunks
"""

import os
import re
import subprocess
import tempfile
from typing import List, Dict
import shutil
nougat_path = shutil.which("nougat")
if nougat_path is None:
    print("❌ 致命错误：当前环境中未找到 nougat，请确认是否已通过 pip install nougat-ocr 安装并激活了正确的 conda 环境！")
    exit(1)


# ── Step 2: clean math notation ──────────────────────────────────────────────

def _clean_math(text: str) -> str:
    text = re.sub(r'\\\[(.*?)\\\]', r'$$\1$$', text, flags=re.DOTALL)
    text = re.sub(r'\\\((.*?)\\\)', r'$\1$', text)
    return text


# ── Step 3: split by headings into parent chunks ──────────────────────────────

_HEADING_RE = re.compile(r"^#{1,6}\s", re.MULTILINE)

def _split_chunks(markdown: str) -> List[Dict]:
    """
    Every line starting with # … opens a new parent chunk.
    Returns list of {"title": str, "content": str}.
    Content is everything under that heading until the next heading.
    """
    chunks: List[Dict] = []
    current_title = ""
    current_body: List[str] = []

    for line in markdown.splitlines():
        if _HEADING_RE.match(line):
            # flush previous chunk
            if current_title or current_body:
                chunks.append({
                    "title": current_title,
                    "content": "\n".join(current_body).strip(),
                })
            current_title = line.strip()
            current_body = []
        else:
            current_body.append(line)

    # flush last chunk
    if current_title or current_body:
        chunks.append({
            "title": current_title,
            "content": "\n".join(current_body).strip(),
        })

    return chunks


# ── Public class (keeps existing interface) ───────────────────────────────────

class PDFParser:
    def __init__(self, config=None):
        self.nougat_exe = (
            config.get("data_pipeline.pdf_parser.nougat_path", NOUGAT_EXE)
            if config else NOUGAT_EXE
        )

    def parse(self, pdf_path: str) -> Dict:
        """
        Returns:
            {
                "markdown": str,          # cleaned full text
                "chunks":   List[Dict],   # parent chunks split by heading
                "success":  True,
                "method":   "nougat",
                "source":   pdf_path,
            }
            or {"error": str} on failure.
        """
        if not os.path.exists(pdf_path):
            return {"error": f"PDF not found: {pdf_path}"}

        # ── Step 1: call nougat ───────────────────────────────────────────────
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [self.nougat_exe, pdf_path, "--out", tmp, "--markdown", "--no-skipping"]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

            if proc.returncode != 0:
                return {"error": f"nougat failed (exit {proc.returncode}): {proc.stderr.strip()}"}

            out_files = [f for f in os.listdir(tmp) if f.endswith((".mmd", ".md"))]
            if not out_files:
                return {"error": "nougat produced no output file"}

            with open(os.path.join(tmp, out_files[0]), encoding="utf-8") as f:
                raw = f.read()

        # ── Step 2: clean math ────────────────────────────────────────────────
        cleaned = _clean_math(raw)

        # ── Step 3: split into parent chunks ──────────────────────────────────
        chunks = _split_chunks(cleaned)

        return {
            "markdown": cleaned,
            "chunks":   chunks,
            "success":  True,
            "method":   "nougat",
            "source":   pdf_path,
        }
