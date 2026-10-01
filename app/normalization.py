
def normalize(extracted: dict) -> dict:
    normalized = {
        "invoice_number": extracted.get("invoice_number", ""),
        "invoice_date": extracted.get("invoice_date", ""),
        "due_date": extracted.get("due_date", ""),
        "invoice_type": extracted.get("invoice_type", "INVOICE"),
        "currency": extracted.get("currency", ""),

        "supplier": {
            "name": extracted.get("supplier", {}).get("name", ""),
            "supplier_id": "",
            "address": extracted.get("supplier", {}).get("address", ""),
            "vat_id": extracted.get("supplier", {}).get("vat_id", "")
        },

        "buyer": {
            "company_code": "",
            "business_unit_code": "",
            "location_code": ""
        },

        "payment_term_id": "",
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
            "description": item.get("description", ""),
            "item_type": "SERVICE",
            "uom": item.get("unit_of_measure", ""),
            "quantity": item.get("quantity", ""),
            "unit_price": item.get("unit_price", ""),
            "total": item.get("line_total", ""),
            "discount": "",
            "discount_percentage": "",
            "tax_rate": "",
            "tax_amount": "",
            "taxes": []
        })

    return normalized