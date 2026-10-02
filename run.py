from app.ingestion import ingest_pdf
from app.extraction import extract_content
from app.understanding import extract_fields
from app.normalization import normalize
from app.master_data import match_supplier, resolve_tax

import json


PDF_PATH = "documents/INV-01.pdf"


# 1. Ingest PDF
document = ingest_pdf(PDF_PATH)

# 2. Extract text / OCR
extracted = extract_content(document)

# 3. LLM structured extraction
understood = extract_fields(extracted)

# 4. Normalize into Zycus format
result = normalize(understood)


# MASTER DATA RESOLUTION

# Supplier
result["supplier"]["supplier_id"] = match_supplier(
    result["supplier"]
)


# Tax
#
# Supplier VAT ID starts with EE, therefore country = EE.
# We use the document's tax type + rate to resolve
# the ERP tax code from tax_master.json.

supplier_vat = result["supplier"].get("vat_id", "")

country = ""

if supplier_vat.startswith("EE"):
    country = "EE"
elif supplier_vat.startswith("DE"):
    country = "DE"
elif supplier_vat.startswith("GB"):
    country = "GB"
elif supplier_vat.startswith("PT"):
    country = "PT"
elif supplier_vat.startswith("ZA"):
    country = "ZA"
elif supplier_vat.startswith("MY"):
    country = "MY"
elif supplier_vat.startswith("GH"):
    country = "GH"
elif supplier_vat.startswith("KE"):
    country = "KE"


for tax in result.get("taxes", []):

    tax_type = tax.get("tax_type", "")
    tax_rate = tax.get("tax_rate", "")

    # "MwSt" is the document's wording for VAT.
    if tax_type.upper() == "MWST":
        tax_type = "VAT"

    tax["tax_type"] = tax_type

    # Resolve supplier country from VAT ID when available
supplier_vat = result["supplier"].get("vat_id", "")
supplier_country = ""

if supplier_vat:
    supplier_country = supplier_vat[:2].upper()

# Resolve tax master code
for tax in result.get("taxes", []):
    tax["tax_type_code"] = resolve_tax(
        tax.get("tax_type", ""),
        tax.get("tax_rate", ""),
        tax.get("tax_name", ""),
        supplier_country
    )


# --------------------------------------------------

print("\n--- ZYCUS AUTODRAFT ---\n")
print(json.dumps(result, indent=2, ensure_ascii=False))