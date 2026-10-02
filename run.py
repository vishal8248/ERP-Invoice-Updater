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
OUTPUT_DIR = Path("output")


def resolve_master_data(result):
    # Match supplier against master data.
    result["supplier"]["supplier_id"] = match_supplier(
        result["supplier"]
    )

    # Resolve buyer information.
    result["buyer"] = resolve_buyer(
        result.get("buyer", {})
    )

    # Resolve payment terms from invoice and due dates.
    result["payment_term_id"] = resolve_payment_term(
        result.get("invoice_date", ""),
        result.get("due_date", "")
    )

    # Resolve purchase order.
    result["po_id"] = resolve_po(
        result.get("po_number", "")
    )

    # Resolve tax type code.
    supplier_vat = result["supplier"].get("vat_id", "")
    supplier_country = ""

    if supplier_vat:
        supplier_country = supplier_vat[:2].upper()

    for tax in result.get("taxes", []):
        tax_type = tax.get("tax_type", "")
        tax_rate = tax.get("tax_rate", "")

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
    # Step 1: Ingest PDF.
    document = ingest_pdf(str(pdf_path))

    # Step 2: Extract text/OCR content.
    extracted = extract_content(document)

    # Step 3: Convert extracted content into plain text.
    document_text = "\n\n".join(
        page.get("text", "")
        for page in extracted.get("pages", [])
    )

    # Step 4: Extract structured fields using the LLM.
    understood = extract_fields(document_text)

    # Step 5: Normalize extracted fields to project schema.
    result = normalize(understood)

    # Step 6: Resolve master data.
    result = resolve_master_data(result)

    # Step 7: Validate the normalized invoice.
    validation_errors = validate_autodraft(result)

    result["validation"] = {
        "valid": len(validation_errors) == 0,
        "errors": validation_errors
    }

    # Step 8: Make final processing decision.
    result["decision"] = make_decision(result)

    return result


def build_output(pdf_path, result):
    # Get final decision status.
    status = result.get(
        "decision",
        {}
    ).get(
        "status",
        ""
    )

    # Handle processing errors.
    if status == "PROCESSING_ERROR":
        return {
            "file": pdf_path.name,
            "payables": [],
            "declined": [],
            "processing_error": result.get(
                "processing_error",
                ""
            )
        }

    # Invoice is ready for draft.
    if status == "READY_FOR_DRAFT":
        payable = dict(result)

        payable.pop("decision", None)
        payable.pop("validation", None)

        return {
            "file": pdf_path.name,
            "payables": [payable],
            "declined": []
        }

    # Invoice needs review.
    return {
        "file": pdf_path.name,
        "payables": [],
        "declined": [
            {
                "doc_type": "UNKNOWN",
                "reason": "; ".join(
                    result.get(
                        "decision",
                        {}
                    ).get(
                        "reasons",
                        ["Needs review"]
                    )
                )
            }
        ]
    }


def save_output(pdf_path, output_data):
    # Create output directory if needed.
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = OUTPUT_DIR / f"{pdf_path.stem}.json"

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            output_data,
            file,
            indent=2,
            ensure_ascii=False
        )

    return output_file


def print_debug_result(result):
    # Print the complete internal result.
    # This helps diagnose extraction and validation problems.
    print()
    print("# DEBUG RESULT")
    print()

    print(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False
        )
    )

    print()


def process_single(pdf_path):
    print()
    print(f"Processing: {pdf_path.name}")
    print()

    try:
        result = process_pdf(pdf_path)

        # Temporary diagnostic output.
        print_debug_result(result)

        output_data = build_output(
            pdf_path,
            result
        )

        output_file = save_output(
            pdf_path,
            output_data
        )

        print("RESULT")
        print()

        print(
            json.dumps(
                output_data,
                indent=2,
                ensure_ascii=False
            )
        )

        print()
        print(f"Saved: {output_file}")

    except Exception as error:
        output_data = {
            "file": pdf_path.name,
            "payables": [],
            "declined": [],
            "processing_error": str(error)
        }

        output_file = save_output(
            pdf_path,
            output_data
        )

        print()
        print(
            f"ERROR: {type(error).__name__}: {error}"
        )

        print(
            f"Saved error result: {output_file}"
        )


def process_all():
    # Find all PDFs.
    pdf_files = sorted(
        DOCUMENTS_DIR.glob("*.pdf")
    )

    if not pdf_files:
        print("No PDF documents found.")
        return

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    ready = 0
    review = 0
    errors = 0

    print()
    print(
        f"Found {len(pdf_files)} PDF documents."
    )
    print()

    for index, pdf_path in enumerate(
        pdf_files,
        start=1
    ):
        print(
            f"[{index}/{len(pdf_files)}] "
            f"Processing {pdf_path.name}"
        )

        try:
            result = process_pdf(pdf_path)

            output_data = build_output(
                pdf_path,
                result
            )

            output_file = save_output(
                pdf_path,
                output_data
            )

            status = result.get(
                "decision",
                {}
            ).get(
                "status",
                "UNKNOWN"
            )

            if status == "READY_FOR_DRAFT":
                ready += 1

            elif status == "NEEDS_REVIEW":
                review += 1

            elif status == "PROCESSING_ERROR":
                errors += 1

            print(
                f"Status: {status}"
            )

            print(
                f"Saved: {output_file}"
            )

            print()

        except Exception as error:
            errors += 1

            output_data = {
                "file": pdf_path.name,
                "payables": [],
                "declined": [],
                "processing_error": str(error)
            }

            output_file = save_output(
                pdf_path,
                output_data
            )

            print(
                f"ERROR: {type(error).__name__}: {error}"
            )

            print(
                f"Saved: {output_file}"
            )

            print()

    print()
    print("BATCH SUMMARY")
    print()
    print(
        f"Total documents: {len(pdf_files)}"
    )
    print(
        f"Ready for draft: {ready}"
    )
    print(
        f"Needs review: {review}"
    )
    print(
        f"Processing errors: {errors}"
    )
    print()
    print(
        f"Output directory: {OUTPUT_DIR}"
    )


def main():
    # No argument means process the default invoice.
    if len(sys.argv) == 1:
        pdf_path = DOCUMENTS_DIR / "INV-01.pdf"
        process_single(pdf_path)
        return

    argument = sys.argv[1]

    # Process all PDFs.
    if argument == "--all":
        process_all()
        return

    # Process one specific PDF.
    pdf_path = Path(argument)

    if not pdf_path.exists():
        print(
            f"File not found: {pdf_path}"
        )
        return

    process_single(pdf_path)


if __name__ == "__main__":
    main()