import json
import os

from dotenv import load_dotenv
from groq import Groq


load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "qwen/qwen3.8-27b"


def extract_fields(text: str) -> dict:
    prompt = f"""
Extract invoice data from the document text below.

Return ONLY valid JSON.

Rules:
- Extract only information present in the document.
- Never invent missing values.
- Use "" for missing values.
- Keep numeric values as strings.
- Convert dates to YYYY-MM-DD.
- Convert decimal values to dot-decimal format.
- Extract the supplier VAT ID exactly as printed.
- Extract every invoice line.
- Preserve tax information exactly as printed.

JSON structure:

{{
  "invoice_number": "",
  "invoice_date": "",
  "due_date": "",
  "invoice_type": "INVOICE",
  "currency": "",

  "supplier": {{
    "name": "",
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

  "gross_total": "",
  "subtotal": "",
  "total_tax_amount": "",

  "discount_amount": "",
  "freight_charges": "",
  "insurance_charges": "",
  "extra_charges": "",
  "excise_duties": "",

  "taxes": [
    {{
      "tax_type": "",
      "tax_name": "",
      "tax_rate": "",
      "tax_amount": ""
    }}
  ],

  "line_items": [
    {{
      "line_number": "",
      "description": "",
      "quantity": "",
      "unit_of_measure": "",
      "unit_price": "",
      "line_total": ""
    }}
  ]
}}

DOCUMENT TEXT:

{text}
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)