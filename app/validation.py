from decimal import Decimal, InvalidOperation


def to_decimal(value):
    if value is None or value == "":
        return None

    try:
        text = str(value).strip()

        text = (
            text.replace("€", "")
            .replace("$", "")
            .replace("£", "")
            .replace("₹", "")
            .replace("%", "")
            .strip()
        )

        return Decimal(text.replace(",", "."))

    except (InvalidOperation, ValueError, TypeError):
        return None


def money_equal(a, b, tolerance=Decimal("0.01")):
    if a is None or b is None:
        return False

    return abs(a - b) <= tolerance


def calculate_line_total(item):
    quantity = to_decimal(
        item.get("quantity")
    )

    unit_price = to_decimal(
        item.get("unit_price")
    )

    if quantity is None or unit_price is None:
        return None

    base = quantity * unit_price

    discount_percentage = to_decimal(
        item.get("discount_percentage")
    )

    discount = to_decimal(
        item.get("discount")
    )

    if (
        discount_percentage is not None
        and discount_percentage != 0
    ):
        base = base - (
            base
            * abs(discount_percentage)
            / Decimal("100")
        )

    elif (
        discount is not None
        and discount != 0
        and quantity != 0
    ):
        base = (
            unit_price
            - abs(discount) / abs(quantity)
        ) * quantity

    return base.quantize(
        Decimal("0.01")
    )


def calculate_line_items_total(result):
    total = Decimal("0")

    for item in result.get("line_items", []):
        declared_total = to_decimal(
            item.get("total")
        )

        if declared_total is not None:
            total += declared_total

        else:
            calculated = calculate_line_total(
                item
            )

            if calculated is not None:
                total += calculated

    return total.quantize(
        Decimal("0.01")
    )


def calculate_line_tax_total(result):
    total = Decimal("0")

    for item in result.get("line_items", []):
        tax_amount = to_decimal(
            item.get("tax_amount")
        )

        if tax_amount is not None:
            total += tax_amount
            continue

        taxes = item.get("taxes") or []

        for tax in taxes:
            amount = to_decimal(
                tax.get("tax_amount")
            )

            if amount is not None:
                total += amount

    return total.quantize(
        Decimal("0.01")
    )


def calculate_header_tax_total(result):
    total = Decimal("0")

    taxes = result.get("taxes") or []

    for tax in taxes:
        tax_amount = to_decimal(
            tax.get("tax_amount")
        )

        if tax_amount is not None:
            total += tax_amount

    return total.quantize(
        Decimal("0.01")
    )


def calculate_other_charges(result):
    total = Decimal("0")

    fields = [
        "freight_charges",
        "insurance_charges",
        "extra_charges",
        "excise_duties",
    ]

    for field in fields:
        value = to_decimal(
            result.get(field)
        )

        if value is not None:
            total += value

    return total.quantize(
        Decimal("0.01")
    )


def calculate_expected_gross(result):
    subtotal = to_decimal(
        result.get("subtotal")
    )

    tax = to_decimal(
        result.get("total_tax_amount")
    )

    discount = to_decimal(
        result.get("discount_amount")
    )

    if subtotal is None:
        subtotal = calculate_line_items_total(
            result
        )

    if subtotal is None:
        return None

    if tax is None:
        tax = Decimal("0")

    if discount is None:
        discount = Decimal("0")

    # Do not automatically add freight, insurance,
    # extra charges or excise duties here.
    #
    # The document subtotal may already include
    # those charges. Adding them again can double-count
    # the amount and produce an incorrect ERP total.
    expected_gross = (
        subtotal
        - abs(discount)
        + tax
    )

    return expected_gross.quantize(
        Decimal("0.01")
    )


def validate_line_items(result):
    errors = []

    for index, item in enumerate(
        result.get("line_items", []),
        start=1
    ):
        quantity = to_decimal(
            item.get("quantity")
        )

        unit_price = to_decimal(
            item.get("unit_price")
        )

        declared_total = to_decimal(
            item.get("total")
        )

        # Incomplete OCR/LLM extraction should not
        # automatically reject the invoice.
        if (
            quantity is None
            or unit_price is None
            or declared_total is None
        ):
            continue

        expected_total = calculate_line_total(
            item
        )

        if not money_equal(
            expected_total,
            declared_total
        ):
            errors.append(
                f"Line {index}: quantity x "
                f"unit_price does not match total"
            )

    return errors


def validate_subtotal(result):
    errors = []

    subtotal = to_decimal(
        result.get("subtotal")
    )

    if subtotal is None:
        return errors

    complete_line_total = Decimal("0")
    incomplete_lines = 0

    for item in result.get("line_items", []):
        quantity = to_decimal(
            item.get("quantity")
        )

        unit_price = to_decimal(
            item.get("unit_price")
        )

        total = to_decimal(
            item.get("total")
        )

        if (
            quantity is None
            or unit_price is None
            or total is None
        ):
            incomplete_lines += 1
            continue

        complete_line_total += total

    complete_line_total = (
        complete_line_total.quantize(
            Decimal("0.01")
        )
    )

    # Do not reject an invoice merely because
    # one or more line items could not be extracted.
    if incomplete_lines > 0:
        return errors

    if not money_equal(
        complete_line_total,
        subtotal
    ):
        errors.append(
            "Sum of line item totals does not "
            "match subtotal"
        )

    return errors


def validate_tax(result):
    errors = []

    declared_tax = to_decimal(
        result.get("total_tax_amount")
    )

    if declared_tax is None:
        return errors

    header_tax = calculate_header_tax_total(
        result
    )

    line_tax = calculate_line_tax_total(
        result
    )

    calculated_tax = (
        header_tax + line_tax
    ).quantize(
        Decimal("0.01")
    )

    # If no tax details were extracted,
    # don't invent a tax validation failure.
    if calculated_tax == Decimal("0"):
        return errors

    if not money_equal(
        calculated_tax,
        declared_tax
    ):
        errors.append(
            "Tax line amounts do not match "
            "total_tax_amount"
        )

    return errors


def validate_gross_total(result):
    errors = []

    gross_total = to_decimal(
        result.get("gross_total")
    )

    if gross_total is None:
        return errors

    expected_gross = calculate_expected_gross(
        result
    )

    if expected_gross is None:
        return errors

    if not money_equal(
        expected_gross,
        gross_total
    ):
        errors.append(
            "ERP recomputed gross does not "
            "match document gross total"
        )

    return errors


def validate_required_fields(result):
    errors = []

    required_fields = [
        "invoice_number",
        "invoice_date",
        "currency",
        "gross_total",
        "subtotal",
    ]

    for field in required_fields:
        value = result.get(field)

        if value is None or value == "":
            errors.append(
                f"Missing required field: {field}"
            )

    supplier = result.get(
        "supplier",
        {}
    )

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