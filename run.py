import json
import sys
from pathlib import Path

from app.ingestion import ingest_pdf
from app.extraction import extract_content
from app.understanding import extract_fields
from app.normalization import normalize
from app.master_data import (
    match_supplier,
    resolve_tax,
    resolve_payment_term,
    resolve_po,
    resolve_buyer
)
from app.validation import validate_autodraft
from app.decision import make_decision


DOCUMENTS_DIR = Path("documents")
OUTPUT_DIR = Path("outputs")


def resolve_master_data(result):
    # Resolve supplier
    result["supplier"]["supplier_id"] = match_supplier(
        result["supplier"]
    )

    # Resolve buyer
    result["buyer"] = resolve_buyer(
        result.get("buyer", {})
    )

    # Resolve payment term
    result["payment_term_id"] = resolve_payment_term(
        result.get("invoice_date", ""),
        result.get("due_date", "")
    )

    # Resolve PO
    result["po_id"] = resolve_po(
        result.get("po_number", "")
    )

    # Resolve taxes
    supplier_vat = result["supplier"].get("vat_id", "")
    supplier_country = ""

    if supplier_vat:
        supplier_country = supplier_vat[:2].upper()

    for tax in result.get("taxes", []):
        tax_type = tax.get("tax_type", "")
        tax_rate = tax.get("tax_rate", "")

        # Normalize German VAT wording
        if tax_type.upper() == "MWST":
            tax_type = "VAT"

        tax["tax_type"] = tax_type

        tax["tax_type_code"] = resolve_tax(
            tax_type,
            tax_rate,
            supplier_country
        )

    return result


def process_pdf(pdf_path):
    document = ingest_pdf(str(pdf_path))

    extracted = extract_content(document)

    understood = extract_fields(extracted)

    result = normalize(understood)

    result = resolve_master_data(result)

    validation_errors = validate_autodraft(result)

    result["validation"] = {
        "valid": len(validation_errors) == 0,
        "errors": validation_errors
    }

    result["decision"] = make_decision(result)

    result["source_document"] = pdf_path.name

    return result


def process_single(pdf_path):
    print()
    print(f"Processing: {pdf_path.name}")
    print()

    result = process_pdf(pdf_path)

    print("--- ZYCUS AUTODRAFT ---")
    print()
    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False
    ))

    return result


def process_all():
    pdf_files = sorted(DOCUMENTS_DIR.glob("*.pdf"))

    if not pdf_files:
        print("No PDF documents found.")
        return

    OUTPUT_DIR.mkdir(exist_ok=True)

    results = []

    print()
    print(f"Found {len(pdf_files)} PDF documents.")
    print()

    for index, pdf_path in enumerate(pdf_files, start=1):
        print(
            f"[{index}/{len(pdf_files)}] "
            f"Processing {pdf_path.name}"
        )

        try:
            result = process_pdf(pdf_path)

            results.append(result)

            status = result.get(
                "decision",
                {}
            ).get(
                "status",
                "UNKNOWN"
            )

            print(f"Status: {status}")
            print()

        except Exception as error:
            print(
                f"ERROR: {type(error).__name__}: {error}"
            )
            print()

            results.append({
                "source_document": pdf_path.name,
                "processing_error": str(error),
                "decision": {
                    "status": "PROCESSING_ERROR",
                    "reasons": [
                        str(error)
                    ]
                }
            })

    output_file = OUTPUT_DIR / "batch_results.json"

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            results,
            file,
            indent=2,
            ensure_ascii=False
        )

    ready = 0
    review = 0
    errors = 0

    for result in results:
        status = result.get(
            "decision",
            {}
        ).get(
            "status",
            ""
        )

        if status == "READY_FOR_DRAFT":
            ready += 1
        elif status == "NEEDS_REVIEW":
            review += 1
        elif status == "PROCESSING_ERROR":
            errors += 1

    print()
    print("--- BATCH SUMMARY ---")
    print()
    print(f"Total documents: {len(results)}")
    print(f"Ready for draft: {ready}")
    print(f"Needs review: {review}")
    print(f"Processing errors: {errors}")
    print()
    print(f"Results saved to: {output_file}")


def main():
    if len(sys.argv) == 1:
        pdf_path = DOCUMENTS_DIR / "INV-01.pdf"
        process_single(pdf_path)
        return

    argument = sys.argv[1]

    if argument == "--all":
        process_all()
        return

    pdf_path = Path(argument)

    if not pdf_path.exists():
        print(f"File not found: {pdf_path}")
        return

    process_single(pdf_path)


if __name__ == "__main__":
    main()