import json
import os
import re

from dotenv import load_dotenv
from groq import Groq


load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "qwen/qwen3.8-27b"

MAX_INPUT_CHARS = 24000


def clean_text(text: str) -> str:
    if not text:
        return ""

    text = str(text)

    # Remove excessive whitespace
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n\s*\n+", "\n", text)

    return text.strip()


def limit_text(text: str, max_chars: int = MAX_INPUT_CHARS) -> str:
    text = clean_text(text)

    if len(text) <= max_chars:
        return text

    # Keep beginning and ending because invoice headers
    # are usually near the beginning and totals near the end.
    half = max_chars // 2

    return (
        text[:half]
        + "\n\n[DOCUMENT TEXT TRUNCATED]\n\n"
        + text[-half:]
    )


def build_prompt(text: str) -> str:
    return f"""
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
- Extract every invoice line that is present in the supplied text.
- Preserve tax information exactly as printed.
- Do not calculate or invent totals.
- Do not change values to make mathematical totals match.
- Keep the document's actual declared subtotal, tax and gross total.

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


def extract_fields(text: str) -> dict:
    if not text or not str(text).strip():
        raise ValueError("No document text available for extraction")

    prepared_text = limit_text(text)

    prompt = build_prompt(prepared_text)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        max_tokens=1000,
        response_format={"type": "json_object"}
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("Qwen returned an empty response")

    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Qwen returned invalid JSON: {content}"
        ) from exc