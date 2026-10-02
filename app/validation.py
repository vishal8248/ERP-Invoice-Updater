from decimal import Decimal, InvalidOperation


def to_decimal(value):
    if value is None or value == "":
        return None

    try:
        return Decimal(str(value).replace(",", "."))
    except (InvalidOperation, ValueError, TypeError):
        return None


def validate_line_items(result):
    errors = []

    for index, item in enumerate(result.get("line_items", []), start=1):
        quantity = to_decimal(item.get("quantity"))
        unit_price = to_decimal(item.get("unit_price"))
        total = to_decimal(item.get("total"))

        if quantity is None or unit_price is None or total is None:
            continue

        expected_total = quantity * unit_price

        if abs(expected_total - total) > Decimal("0.01"):
            errors.append(
                f"Line {index}: quantity × unit_price "
                f"does not match total"
            )

    return errors


def validate_subtotal(result):
    errors = []

    subtotal = to_decimal(result.get("subtotal"))

    if subtotal is None:
        return errors

    line_total_sum = Decimal("0")

    for item in result.get("line_items", []):
        total = to_decimal(item.get("total"))

        if total is not None:
            line_total_sum += total

    if abs(line_total_sum - subtotal) > Decimal("0.01"):
        errors.append(
            "Sum of line item totals does not match subtotal"
        )

    return errors


def validate_gross_total(result):
    errors = []

    subtotal = to_decimal(result.get("subtotal"))
    tax_total = to_decimal(result.get("total_tax_amount"))
    gross_total = to_decimal(result.get("gross_total"))

    if subtotal is None or tax_total is None or gross_total is None:
        return errors

    expected_gross = subtotal + tax_total

    if abs(expected_gross - gross_total) > Decimal("0.01"):
        errors.append(
            "Subtotal + tax does not match gross total"
        )

    return errors


def validate_tax(result):
    errors = []

    total_tax = Decimal("0")

    for tax in result.get("taxes", []):
        tax_amount = to_decimal(tax.get("tax_amount"))

        if tax_amount is not None:
            total_tax += tax_amount

    declared_tax = to_decimal(
        result.get("total_tax_amount")
    )

    if declared_tax is not None:
        if abs(total_tax - declared_tax) > Decimal("0.01"):
            errors.append(
                "Tax line amounts do not match total_tax_amount"
            )

    return errors


def validate_required_fields(result):
    errors = []

    required_fields = [
        "invoice_number",
        "invoice_date",
        "currency",
        "gross_total",
        "subtotal"
    ]

    for field in required_fields:
        value = result.get(field)

        if value is None or value == "":
            errors.append(
                f"Missing required field: {field}"
            )

    supplier = result.get("supplier", {})

    if not supplier.get("name"):
        errors.append(
            "Missing supplier name"
        )

    return errors


def validate_autodraft(result):
    errors = []

    errors.extend(
        validate_required_fields(result)
    )

    errors.extend(
        validate_line_items(result)
    )

    errors.extend(
        validate_subtotal(result)
    )

    errors.extend(
        validate_gross_total(result)
    )

    errors.extend(
        validate_tax(result)
    )

    return errors