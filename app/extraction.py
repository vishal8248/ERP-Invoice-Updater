from pathlib import Path
import pymupdf
import easyocr


reader = easyocr.Reader(["en"], gpu=False)


def extract_content(document: dict, output_dir: str = "artifacts/pages") -> dict:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    pages = []

    with pymupdf.open(document["path"]) as pdf:
        for page in document["pages"]:
            text = page["text"]
            image_path = None

            if page["needs_visual"]:
                pdf_page = pdf[page["page_number"] - 1]

                image_path = output_dir / (
                    f"{Path(document['filename']).stem}_"
                    f"page_{page['page_number']}.png"
                )

                pix = pdf_page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
                pix.save(image_path)

                results = reader.readtext(str(image_path))
                text = "\n".join(item[1] for item in results)

            pages.append({
                "page_number": page["page_number"],
                "text": text,
                "image_path": str(image_path) if image_path else None
            })

    return {
        "filename": document["filename"],
        "page_count": document["page_count"],
        "pages": pages
    }