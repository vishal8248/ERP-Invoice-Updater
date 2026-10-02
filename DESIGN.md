# Zycus ERP Updater - Design

## 1. What I learned about the problem

The main challenge is not only extracting invoice fields from a PDF.

The system must convert an unseen invoice into the exact autodraft schema expected by the ERP while preserving values as they appear on the document.

The pipeline is:

PDF ingestion -> text/OCR extraction -> LLM structured extraction -> normalization -> master-data resolution -> validation -> ERP recomputation -> final decision.

The LLM is responsible for understanding the document and extracting structured values.

Deterministic Python logic is responsible for normalization, master-data matching, validation, and final processing decisions.

The ERP recomputation is treated as the source of truth for determining whether the submitted raw components produce the gross amount stated on the document.

## 2. How the system handles unseen invoice layouts

The extraction layer does not depend on fixed coordinates or a single invoice template.

For digitally generated PDFs, PyMuPDF extracts the page text.

For pages where useful text cannot be extracted, the system renders the page and uses OCR.

The resulting document text is passed to the LLM with an explicit schema and rules:

- extract only information present in the document
- do not invent missing values
- preserve numeric values
- preserve tax information
- extract every invoice line
- normalize dates to ISO format

This allows the same pipeline to process invoices with different layouts and languages without creating a separate parser for every vendor.

## 3. Can a document be impossible to solve from the page alone?

Yes.

Some fields may genuinely not be present on the invoice.

Examples include a missing master-data code, an unavailable supplier identifier, or a value that cannot be reliably determined from the document.

The system therefore does not invent values.

Master-data-backed fields are resolved only when a genuine match exists. Otherwise the corresponding code remains empty.

If the extracted information cannot satisfy the ERP accounting contract, the invoice is sent to `NEEDS_REVIEW` instead of being forced into a payable.

This keeps the system grounded in the source document and avoids fabricating accounting values.