# AI-Powered Invoice Processing & ERP Automation

An AI-assisted invoice processing prototype built with Python. It extracts information from supplier invoice PDFs, converts it into structured data, validates it against reference records, and prepares an ERP-ready output.

The system handles both text-based and scanned PDF invoices using document extraction, OCR, and an LLM-based field extraction pipeline.

## Key Features

- **PDF Processing:** Extracts text from digital invoices using PyMuPDF.
- **OCR:** Uses EasyOCR to process scanned invoice pages.
- **AI-Based Extraction:** Uses the Groq API with Qwen to extract invoice fields into structured JSON.
- **Data Normalization:** Converts extracted values into a consistent format.
- **Master Data Matching:** Checks supplier, buyer, purchase order, tax, and payment-term details against reference data.
- **Validation:** Applies deterministic checks to identify missing or inconsistent information.
- **ERP Calculation:** Recalculates invoice totals and compares them with the extracted gross amount.
- **Decision Output:** Generates a structured result indicating whether an invoice is ready for draft preparation or requires manual review.

## Processing Workflow

```text
Supplier Invoice PDF
        |
        v
PDF Text Extraction
        |
        v
OCR for Scanned Pages
        |
        v
LLM-Based Field Extraction
        |
        v
Data Normalization
        |
        v
Master Data Matching
        |
        v
Validation & ERP Recalculation
        |
        v
Structured JSON Output
        |
        v
READY_FOR_DRAFT / NEEDS_REVIEW
```

## Tech Stack

- **Language:** Python
- **PDF Processing:** PyMuPDF
- **OCR:** EasyOCR
- **LLM Integration:** Groq API (Qwen)
- **Output:** Structured JSON
- **Validation:** Python-based business rules

## Running the Project

### 1. Install dependencies

```bash
pip install pymupdf easyocr groq python-dotenv
```

### 2. Configure API key

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

### 3. Add invoice PDFs

Place the invoice PDFs you are authorized to use in the `documents/` directory.

### 4. Run the pipeline

```bash
python run.py --all
```

Processed results are saved as structured JSON outputs.

## My Contribution

I developed the invoice processing workflow, integrating PDF extraction, OCR, LLM-based information extraction, data normalization, master-data matching, and validation logic.

I also implemented ERP-side total recalculation to identify discrepancies between extracted invoice values and calculated amounts.

## Project Status

This is an engineering prototype developed as part of an AI/ML assessment. It demonstrates an end-to-end invoice processing and validation workflow. It is not connected to a live ERP system and has not been deployed for production users.
