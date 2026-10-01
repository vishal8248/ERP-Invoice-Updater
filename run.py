from app.ingestion import ingest_pdf
from app.extraction import extract_content
from app.understanding import extract_fields
from app.normalization import normalize

import json


PDF_PATH = "documents/INV-01.pdf"

document = ingest_pdf(PDF_PATH)
extracted = extract_content(document)
understood = extract_fields(extracted)
result = normalize(understood)

print("\n--- ZYCUS AUTODRAFT ---\n")
print(json.dumps(result, indent=2, ensure_ascii=False))