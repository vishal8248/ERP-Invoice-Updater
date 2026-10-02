def normalize(extracted: dict) -> dict:
    supplier = extracted.get("supplier") or {}

    buyer = extracted.get("buyer") or {}

    normalized = {
        "invoice_number": extracted.get("invoice_number", ""),
        "invoice_date": extracted.get("invoice_date", ""),
        "due_date": extracted.get("due_date", ""),
        "invoice_type": extracted.get("invoice_type", "INVOICE"),
        "currency": extracted.get("currency", ""),

        "supplier": {
            "name": supplier.get("name", ""),
            "supplier_id": "",
            "address": supplier.get("address", ""),
            "vat_id": supplier.get("vat_id", "")
        },

        "buyer": {
            "company_code": buyer.get("company_code", ""),
            "business_unit_code": buyer.get("business_unit_code", ""),
            "location_code": buyer.get("location_code", "")
        },

        "payment_term_id": extracted.get("payment_term_id", ""),
        "po_number": extracted.get("po_number", ""),
        "po_id": "",

        "gross_total": extracted.get("gross_total", ""),
        "subtotal": extracted.get("subtotal", ""),
        "total_tax_amount": extracted.get("total_tax_amount", ""),

        "discount_amount": extracted.get("discount_amount", ""),
        "freight_charges": extracted.get("freight_charges", ""),
        "insurance_charges": extracted.get("insurance_charges", ""),
        "extra_charges": extracted.get("extra_charges", ""),
        "excise_duties": extracted.get("excise_duties", ""),

        "taxes": [],
        "line_items": []
    }

    for tax in extracted.get("taxes", []):
        normalized["taxes"].append({
            "tax_type": tax.get("tax_type", ""),
            "tax_name": tax.get("tax_name", ""),
            "tax_rate": tax.get("tax_rate", ""),
            "tax_amount": tax.get("tax_amount", ""),
            "tax_type_code": ""
        })

    for item in extracted.get("line_items", []):
        normalized["line_items"].append({
            "line_number": item.get("line_number", ""),
            "description": item.get("description", ""),
            "item_type": "SERVICE",
            "uom": item.get(
                "unit_of_measure",
                item.get("uom", "")
            ),
            "quantity": item.get("quantity", ""),
            "unit_price": item.get("unit_price", ""),
            "total": item.get(
                "line_total",
                item.get("total", "")
            ),

            "discount": item.get("discount", ""),
            "discount_percentage": item.get(
                "discount_percentage",
                ""
            ),

            "tax_rate": item.get("tax_rate", ""),
            "tax_amount": item.get("tax_amount", ""),

            "taxes": item.get("taxes", []) or []
        })

    return normalized