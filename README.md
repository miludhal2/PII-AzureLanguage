# PII Detection from Images — Build Instructions

This document provides step-by-step instructions for building an application that:

1. Extracts text from images using OCR and saves each result as a text file.
2. Detects PII (Personally Identifiable Information) in the extracted text using Azure Language Service.
3. Identifies and marks (redacts/highlights) the detected PII entities.

---

## Prerequisites

| Requirement | Details |
|---|---|
| **Python** | 3.10 or later |
| **Azure subscription** | With access to **Azure AI Language** (PII detection) and **Azure AI Vision** (OCR) |
| **Azure RBAC** | Your identity needs **Cognitive Services User** role on both resources |
| **Sample images** | Six reference images are in `assets/reference-images/` |

### Azure resources to provision

1. **Azure AI Language** — provides the PII detection API.
2. **Azure AI Vision** (Computer Vision Read API) — provides OCR for extracting text from images.

### Authentication

Both services use **Microsoft Entra ID** via `DefaultAzureCredential`. No API keys are needed in the application — ensure you are logged in via `az login` or have a managed identity configured with the **Cognitive Services User** role on each resource.

### Python packages

- `azure-cognitiveservices-vision-computervision` (≥ 0.9.0) — Computer Vision SDK for OCR.
- `azure-ai-textanalytics` (≥ 5.3.0) — Text Analytics SDK for PII detection.
- `azure-identity` (≥ 1.15.0) — Entra ID authentication (DefaultAzureCredential).
- `msrest` (≥ 0.7.0) — Authentication support for Cognitive Services clients.
- `pyyaml` (≥ 6.0) — YAML config loading.

---

## Project Structure

```
kt-amore-pii/
├── config/
│   └── config_cloud.yaml          # Azure endpoints, thresholds, whitelist
├── assets/
│   └── reference-images/          # Input images (img1.jpg … img6.jpg)
├── output/
│   ├── extracted_text/            # Step 1 output — one .txt per image
│   └── pii_results/              # Step 3 output — marked/redacted text
├── src/
│   ├── ocr_extractor.py          # Step 1 — image-to-text extraction
│   ├── pii_detector.py           # Step 2 — PII detection via Azure Language
│   ├── pii_marker.py             # Step 3 — identify and mark PII spans
│   └── main.py                   # Orchestrator — runs the full pipeline
├── tests/
│   ├── test_ocr_extractor.py
│   ├── test_pii_detector.py
│   └── test_pii_marker.py
├── requirements.txt
└── README.md
```

---

## Step 1 — Extract Text from Images (`src/ocr_extractor.py`)

### Goal

Read every image in `assets/reference-images/`, call Azure AI Vision (Read API) to perform OCR, and save the extracted text to `output/extracted_text/` with the same base name as the image (e.g., `img1.jpg` → `img1.txt`).

### What the module should do

1. **Create a Vision client** — accept an endpoint, authenticate via Entra ID using a credential adapter that bridges `DefaultAzureCredential` with the older msrest-based SDK.
2. **Extract text from a single image** — open the image file, submit it to the Read API (`read_in_stream`), poll until the operation completes, then collect all recognized lines into a single string.
3. **Batch-process a directory** — iterate over all supported image files (`.jpg`, `.jpeg`, `.png`, `.bmp`, `.tiff`) in the input directory, extract text from each, and write the result to a `.txt` file in the output directory with the same base name. Create the output directory if it doesn't exist.



## Step 2 — Detect PII Using Azure Language Service (`src/pii_detector.py`)

### Goal

Read each text file from `output/extracted_text/`, send the content to the Azure AI Language PII detection endpoint, and return structured PII results (entity text, category, confidence score, offset).

### What the module should do

1. **Create a Language client** — accept an endpoint, authenticate via Entra ID (`DefaultAzureCredential`).
2. **Detect PII in text** — call `recognize_pii_entities` with the input text. Language is auto-detected by default (supports multilingual documents including Korean and English).
3. **Filter by exclusion list** — accept an optional `exclude_categories` list (e.g., `["PersonType", "Organization"]`) and skip any entities whose category appears in that list.
4. **Filter by confidence threshold** — accept a `confidence_threshold` (0.0–1.0) and skip entities below it.
5. **Filter by whitelist** — accept a whitelist dict with `exact` (case-insensitive strings) and `patterns` (regex). Entities matching any entry are skipped. Handles multi-line OCR text by also checking each individual line against the whitelist.
6. **Return structured results** — for each detected entity, return a dict with: `text`, `category`, `subcategory`, `confidence_score`, `offset`, `length`.
7. **Raise on error** — if the API response indicates an error, raise with the error message.

---

## Step 3 — Identify and Mark PII (`src/pii_marker.py`)

### Goal

Take the original text and the PII entity list from Step 2, then produce a marked version where each PII span is replaced or highlighted. Save the result to `output/pii_results/`.

### What the module should do

1. **Mark PII spans** — accept the original text, the list of entity dicts, and a `mode` parameter:
   - **`redact` mode** (default): replace each PII span with `[REDACTED:<CATEGORY>]`.
   - **`highlight` mode**: wrap each PII span with `<<CATEGORY: original_text>>`.
2. **Preserve offsets** — sort entities by offset descending before applying replacements so that earlier offsets are not shifted by prior substitutions.
3. **Save output** — write the marked text to a file, creating parent directories as needed.

---

## Orchestrator (`src/main.py`)

### Goal

Wire all three steps together into a single runnable pipeline.

### What the module should do

1. **Load configuration** — read `config/config_cloud.yaml` using PyYAML.
2. **Run Step 1 (OCR)** — create the Vision client from `azure_vision` config, process all images in `assets/reference-images/`, and write results to `output/extracted_text/`.
3. **Run Steps 2 & 3 (PII Detection + Marking)** — create the Language client from `azure_pii_detection` config, iterate over each `.txt` file in `output/extracted_text/`:
   - Detect PII entities (respecting `exclude_categories`, `confidence_threshold`, and `whitelist` from config).
   - Log the number of entities found and their details (category, text, confidence).
   - Mark PII in redact mode and save the result to `output/pii_results/` with the same filename.
4. **Skip empty files** — if a text file is blank after OCR, skip PII detection for it.

---

## Configuration

`config/config_cloud.yaml` contains two sections:

### `azure_vision`

- `endpoint` — the Azure AI Vision resource URL.

### `azure_pii_detection`

- `azure_endpoint` — the Azure AI Language resource URL.
- `confidence_threshold` — minimum confidence to keep a detection (0.0–1.0). Entities below this are filtered out.
- `exclude_categories` — list of PII categories to ignore entirely (e.g., `PersonType`, `Organization`).
- `whitelist` — terms that should not be treated as PII:
  - `exact` — case-insensitive exact strings (e.g., chemical names like `ISOVALERIC ALDEHYDE`).
  - `patterns` — regex patterns for structured identifiers (e.g., `^\d{2,6}-\d{2}-\d$` for CAS numbers, `^\d{4,5}$` for FEMA numbers).

---

## Installation

1. Create and activate a Python virtual environment.
2. Install dependencies via `pip install -r requirements.txt`.
3. Log in to Azure: `az login`.
4. Ensure your identity has **Cognitive Services User** role on both the Vision and Language resources.

---

## Running the Pipeline

Run the orchestrator from the project root:

```
python src/main.py
```

### Expected behavior

1. Each image in `assets/reference-images/` produces a corresponding `.txt` file in `output/extracted_text/`.
2. Each text file is analyzed for PII; detected entities are logged to the console with category, matched text, and confidence score.
3. A redacted version of each text file is saved to `output/pii_results/`.

### Output directories

| Directory | Contents |
|---|---|
| `output/extracted_text/` | Raw OCR text — one `.txt` per image |
| `output/pii_results/` | Marked text with PII redacted or highlighted |

---

## Testing

- Use `pytest` to run tests in the `tests/` directory.
- Write tests with fixture-based text samples rather than live API calls.
- Mock the Azure clients (`ComputerVisionClient`, `TextAnalyticsClient`) for unit tests.
- Focus on observable behavior: correct file output, proper entity filtering, accurate offset-based replacement.

---

## Notes on False Positives

The reference images contain chemical identifiers (`CAS NO.`, `FEMA NO.`) that Azure Language Service may misclassify as phone numbers, and chemical names (e.g., `ISOVALERIC ALDEHYDE`) misidentified as person names. Three strategies are applied:

- **`exclude_categories`** — skip entire PII categories prone to false positives (e.g., `PersonType`, `Organization`).
- **`confidence_threshold`** — filter out low-confidence detections (default: 0.7).
- **`whitelist`** — exact chemical names and regex patterns for CAS/FEMA number formats. Handles multi-line OCR text by checking each line individually against the whitelist.