def make_decision(result):
    """
    Decide whether the normalized payable is ready for ERP draft.

    Important:
    - An unmatched supplier is allowed.
      suppliers.json explicitly states that not every supplier
      will be present in the master data.
    - An unmatched tax code is also not automatically treated
      as a validation failure here.
    - Actual structural/accounting validation errors remain
      blocking and produce NEEDS_REVIEW.
    """

    validation = result.get("validation", {})

    errors = validation.get("errors", [])

    # Hard validation failures always require review.
    if not validation.get("valid", False):
        return {
            "status": "NEEDS_REVIEW",
            "reasons": errors
        }

    # Supplier master-data matching is optional.
    #
    # If supplier_id is empty, keep the supplier information
    # but do not reject the invoice.
    #
    # This follows the supplied suppliers.json rule:
    # an unmatched supplier is a legitimate empty supplier_id.
    
    # Tax master-data matching is also treated as enrichment.
    # Missing tax_type_code should not by itself block the
    # payable when the extracted tax information is otherwise
    # valid.

    return {
        "status": "READY_FOR_DRAFT",
        "reasons": []
    }