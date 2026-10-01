from pathlib import Path
import pymupdf


def ingest_pdf(pdf_path: str) -> dict:
    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError("Input must be a PDF")

    pages = []

    with pymupdf.open(path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()

            pages.append({
                "page_number": page_number,
                "text": text,
                "needs_visual": len(text) < 20
            })

    return {
        "filename": path.name,
        "path": str(path),
        "page_count": len(pages),
        "pages": pages
    }