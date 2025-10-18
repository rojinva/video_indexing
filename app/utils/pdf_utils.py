from pypdf import PdfReader, PdfWriter
from typing import List

import os
import tempfile



def split_pdf(path: str, max_pages: int = 1, page_number: int = None) -> List[str]:
    """
    Splits a PDF into parts with up to max_pages per part.
    If page_number is provided, only split and return that page (1-based index).
    Returns a list of file paths to the split PDFs (in the system temp directory).
    """
    reader = PdfReader(path)
    total = len(reader.pages)
    parts = []
    base = os.path.splitext(os.path.basename(path))[0]
    if page_number is not None:
        # page_number is 1-based, so subtract 1 for 0-based index
        if 1 <= page_number <= total:
            writer = PdfWriter()
            writer.add_page(reader.pages[page_number - 1])
            fd, out_path = tempfile.mkstemp(suffix=f"_{base}_part_{page_number}.pdf")
            os.close(fd)
            with open(out_path, "wb") as o:
                writer.write(o)
            parts.append(out_path)
        else:
            raise ValueError(f"Page number {page_number} is out of range (1-{total})")
    else:
        for i in range(0, total, max_pages):
            writer = PdfWriter()
            for p in range(i, min(i + max_pages, total)):
                writer.add_page(reader.pages[p])
            fd, out_path = tempfile.mkstemp(suffix=f"_{base}_part_{i//max_pages + 1}.pdf")
            os.close(fd)
            with open(out_path, "wb") as o:
                writer.write(o)
            parts.append(out_path)
    return parts

def cleanup_split_files(file_paths: list):
    """Delete the temporary split PDF files."""
    for f in file_paths:
        try:
            os.remove(f)
        except Exception:
            pass
