import json
from pathlib import Path
from datetime import datetime


MASTER_DATA_DIR = Path("master_data")


def load_json(filename):
    path = MASTER_DATA_DIR / filename

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_text(value):
    if value is None:
        return ""

    return " ".join(str(value).strip().lower().split())


def match_supplier(supplier):
    data = load_json("suppliers.json")

    supplier_name = normalize_text(supplier.get("name"))
    supplier_vat = normalize_text(supplier.get("vat_id"))

    for item in data.get("suppliers", []):
        master_name = normalize_text(item.get("name"))
        master_vat = normalize_text(item.get("vat_id"))

        if supplier_vat and master_vat:
            if supplier_vat == master_vat:
                return item["supplier_id"]

        if supplier_name and supplier_name == master_name:
            return item["supplier_id"]

    return ""


def resolve_tax(tax_type, tax_rate, supplier_country=""):
    data = load_json("tax_master.json")

    try:
        rate = float(str(tax_rate).replace("%", "").replace(",", "."))
    except (ValueError, TypeError):
        return ""

    tax_type_normalized = normalize_text(tax_type)
    country_normalized = normalize_text(supplier_country)

    candidates = []

    for tax in data.get("taxes", []):
        master_type = normalize_text(tax.get("tax_type"))
        master_country = normalize_text(tax.get("country"))

        try:
            master_rate = float(tax.get("rate"))
        except (ValueError, TypeError):
            continue

        if master_type != tax_type_normalized:
            continue

        if master_rate != rate:
            continue

        candidates.append(tax)

    if not candidates:
        return ""

    if country_normalized:
        for tax in candidates:
            if normalize_text(tax.get("country")) == country_normalized:
                return tax["code"]

    if len(candidates) == 1:
        return candidates[0]["code"]

    return ""


def resolve_payment_term(invoice_date, due_date, payment_text=""):
    data = load_json("payment_terms.json")

    payment_text_normalized = normalize_text(payment_text)

    # First try explicit payment-term text.
    if payment_text_normalized:
        for term in data.get("payment_terms", []):
            for alias in term.get("text_aliases", []):
                if normalize_text(alias) in payment_text_normalized:
                    return term["payment_term_id"]

    # If no explicit text exists, calculate the number of days
    # between invoice date and due date.
    if invoice_date and due_date:
        try:
            invoice_dt = datetime.strptime(invoice_date, "%Y-%m-%d")
            due_dt = datetime.strptime(due_date, "%Y-%m-%d")

            days = (due_dt - invoice_dt).days

            for term in data.get("payment_terms", []):
                if term.get("days") == days:
                    return term["payment_term_id"]

        except (ValueError, TypeError):
            pass

    return ""


def resolve_po(po_number):
    data = load_json("po_master.json")

    po_number_normalized = normalize_text(po_number)

    if not po_number_normalized:
        return ""

    for po in data.get("purchase_orders", []):
        master_po_number = normalize_text(po.get("po_number"))

        if po_number_normalized == master_po_number:
            return po["po_id"]

    return ""


def resolve_buyer(buyer):
    data = load_json("chart_of_books.json")

    company_code = normalize_text(buyer.get("company_code"))
    business_unit_code = normalize_text(buyer.get("business_unit_code"))
    location_code = normalize_text(buyer.get("location_code"))

    for company in data.get("companies", []):
        if company_code and normalize_text(
            company.get("company_code")
        ) != company_code:
            continue

        for business_unit in company.get("business_units", []):
            if business_unit_code and normalize_text(
                business_unit.get("business_unit_code")
            ) != business_unit_code:
                continue

            for location in business_unit.get("locations", []):
                if location_code and normalize_text(
                    location.get("location_code")
                ) != location_code:
                    continue

                return {
                    "company_code": company.get("company_code", ""),
                    "business_unit_code": business_unit.get(
                        "business_unit_code", ""
                    ),
                    "location_code": location.get(
                        "location_code", ""
                    )
                }

    return {
        "company_code": "",
        "business_unit_code": "",
        "location_code": ""
    }


if __name__ == "__main__":
    supplier_name = input("Supplier name: ")
    supplier_vat = input("Supplier VAT ID: ")
    supplier_country = input("Supplier Country: ")

    supplier = {
        "name": supplier_name,
        "vat_id": supplier_vat
    }

    print("Supplier ID:", match_supplier(supplier))

    tax_type = input("Tax type: ")
    tax_rate = input("Tax rate: ")

    print(
        "Tax code:",
        resolve_tax(
            tax_type,
            tax_rate,
            supplier_country
        )
    )

    invoice_date = input("Invoice date: ")
    due_date = input("Due date: ")

    print(
        "Payment term:",
        resolve_payment_term(
            invoice_date,
            due_date
        )
    )

    po_number = input("PO number: ")

    print(
        "PO ID:",
        resolve_po(po_number)
    )