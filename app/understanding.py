import json
import os
import re

from dotenv import load_dotenv
from groq import Groq


load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "qwen/qwen3.8-27b"

# Keep comfortably below Groq's 7k input-token limit.
MAX_INPUT_CHARS = 22000

# Keep requested output below the 1000-token output limit.
MAX_OUTPUT_TOKENS = 900


def clean_text(text: str) -> str:
    """
    Reduce unnecessary whitespace while preserving document content.
    """
    text = text.replace("\x00", " ")

    lines = []

    for line in text.splitlines():
        line = line.strip()

        if line:
            lines.append(line)

    return "\n".join(lines)


def limit_text(text: str, max_chars: int = MAX_INPUT_CHARS) -> str:
    """
    Prevent oversized LLM requests.

    We keep the beginning and end because invoice headers are usually
    near the beginning and totals/payment information is often near
    the end.
    """

    if len(text) <= max_chars:
        return text

    half = max_chars // 2

    return (
        text[:half]
        + "\n\n[...MIDDLE OF DOCUMENT TRIMMED...]\n\n"
        + text[-half:]
    )


def build_prompt(text: str) -> str:

    return f"""
Extract structured invoice data from the document text below.

Return ONLY valid JSON.

IMPORTANT RULES:
- Extract only information explicitly present in the document.
- Never invent values.
- Use "" for missing values.
- Keep numeric values as strings.
- Convert dates to YYYY-MM-DD.
- Convert decimal values to dot-decimal format.
- Extract supplier VAT ID exactly as printed.
- Extract every invoice line that is visible.
- Preserve tax information from the document.
- Do not add explanations.
- Do not add markdown.
- Keep the response compact.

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

DOCUMENT:

{text}
"""


def extract_json(content: str) -> dict:
    """
    Safely parse JSON returned by the model.
    """

    content = content.strip()

    # Normal JSON response
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    # Remove accidental markdown fences
    content = re.sub(
        r"^```(?:json)?\s*",
        "",
        content,
        flags=re.IGNORECASE
    )

    content = re.sub(
        r"\s*```$",
        "",
        content
    )

    try:
        return json.loads(content.strip())
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Model returned invalid JSON: {error}"
        ) from error


def extract_fields(text: str) -> dict:

    text = clean_text(text)
    text = limit_text(text)

    prompt = build_prompt(text)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        max_tokens=MAX_OUTPUT_TOKENS,
        response_format={
            "type": "json_object"
        }
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("LLM returned empty response")

    return extract_json(content)