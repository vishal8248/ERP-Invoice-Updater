def make_decision(result):
    validation = result.get("validation", {})

    errors = validation.get("errors", [])

    if not validation.get("valid", False):
        return {
            "status": "NEEDS_REVIEW",
            "reasons": errors
        }

    review_reasons = []

    supplier = result.get("supplier", {})

    if supplier.get("name") and not supplier.get("supplier_id"):
        review_reasons.append(
            "Supplier not found in master data"
        )

    for tax in result.get("taxes", []):
        if tax.get("tax_type") and not tax.get("tax_type_code"):
            review_reasons.append(
                "Tax code not found in master data"
            )

    if review_reasons:
        return {
            "status": "NEEDS_REVIEW",
            "reasons": review_reasons
        }

    return {
        "status": "READY_FOR_DRAFT",
        "reasons": []
    }