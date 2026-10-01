import json
import os

from dotenv import load_dotenv
from groq import Groq


load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "qwen/qwen3.8-27b"


def build_prompt(document_text: str) -> str:
    return f"""
Extract accounting information from this document.

Rules:
- Return JSON only.
- Ground every value in the document.
- Never invent values.
- Use "" when a scalar value is unknown.
- Use [] when a list is unknown.
- Dates must be YYYY-MM-DD.
- Numbers must use dot-decimal format.
- unit_price is NET and tax-exclusive.
- Preserve tax placement from the document.
- Do not calculate ERP totals.
- Credit documents use invoice_type "CREDIT_MEMO".

Document:
{document_text}

Return exactly this JSON structure:

{{
  "invoice_number": "",
  "invoice_date": "",
  "due_date": "",
  "invoice_type": "INVOICE",
  "currency": "",

  "supplier": {{
    "name": "",
    "supplier_id": "",
    "address": "",
    "vat_id": ""
  }},

  "buyer": {{
    "company_code": "",
    "business_unit_code": "",
    "location_code": ""
  }},

  "payment_term_id": "",
  "po_number": "",
  "po_id": "",

  "gross_total": "",
  "subtotal": "",
  "total_tax_amount": "",

  "discount_amount": "",
  "freight_charges": "",
  "insurance_charges": "",
  "extra_charges": "",
  "excise_duties": "",

  "taxes": [],

  "line_items": []
}}
"""


def extract_fields(extracted: dict) -> dict:
    text = "\n".join(
        page["text"]
        for page in extracted["pages"]
        if page["text"]
    )

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You extract structured accounting data from invoices. "
                    "Return valid JSON only."
                ),
            },
            {
                "role": "user",
                "content": build_prompt(text),
            },
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )

    return json.loads(response.choices[0].message.content)