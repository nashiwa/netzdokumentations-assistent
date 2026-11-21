# Netzdokumentations-Assistent

A document assistant for retrieving and reviewing information about network assets. Built with Python and Streamlit, the application combines station selection, document search, and source-referenced answers in a single interface.

The project uses fictional data to explore how retrieval-augmented generation (RAG) can support asset-specific documentation queries.

## Features

- Select an asset from a catalogue of 10 fictional stations.
- View station locations on a map, with the selected asset highlighted.
- Search documents explicitly linked to the selected asset.
- Filter out superseded documents using lifecycle metadata.
- Generate answers with document and page references.
- Inspect retrieved excerpts, including document titles and versions.
- Handle empty questions, missing evidence, and API errors.
- Display search and answer generation times.

The interface accepts questions in German and currently generates answers in English.

## Example queries

| Asset | Question | Expected information |
| --- | --- | --- |
| S-140 | Welche Zeichnungsreferenz ist eingetragen? | Drawing reference DEMO-Z-140-B, supported by D07, page 1 |
| S-104 | Welche Angaben fehlen noch in den Unterlagen? | Missing drawing reference, supported by D06, page 1 |
| S-104 | Welche Dokumentationsstelle ist aktuell zuständig? | Demo Team Nord, supported by D04, page 1 |

Retrieved passages are available under **Gefundene Quellen**, allowing users to compare the answer with its source text.

## Implementation

Document preparation and question handling run separately.

During preparation, the application validates the asset catalogue and document manifest, extracts PDF text page by page, and writes the resulting chunks to a JSONL file. Each chunk retains its asset associations, document ID, version, and page number.

For each question, the application filters chunks by asset and current document status. Keyword matching ranks the eligible passages. Up to three excerpts are sent to `gpt-5-mini` with instructions to answer from the supplied evidence.

Detected document citations are checked against the references included in those excerpts. Search data is cached and reloaded when the underlying files change.

| Component | Responsibility |
| --- | --- |
| `app.py` | Streamlit interface, map, caching, source display, and timings |
| `src/ingest.py` | Metadata validation, PDF extraction, and chunk creation |
| `src/retrieve.py` | Asset filtering, document status filtering, and keyword ranking |
| `src/answer.py` | Prompt construction, model request, and citation checks |
| `evaluate.py` | Evaluation runner and result export |

## Demo dataset

The dataset contains 10 fictional assets and eight document records. It includes shared rules, superseded notes, incomplete documentation, and conflicting statements.

Seven document records pass validation. D08 intentionally omits the required `language` field to demonstrate how the importer handles incomplete metadata.

All asset records, coordinates, organisations, and document contents are synthetic.

## Setup

### Requirements

The application was tested on Windows with Python 3.14.5 and the following direct dependencies:

```text
openai==3.49.0
pypdf==7.0.0
streamlit==1.67.0
```

An OpenAI API key with available credits is required for answer generation.

### Installation

Open PowerShell in the project root. Create a virtual environment and install the dependencies:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If the project already has a virtual environment, use the existing `.venv`.

### API configuration

Enter the API key at the hidden prompt:

```powershell
$apiKey = Read-Host "OpenAI API key" -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new("", $apiKey).Password
Remove-Variable apiKey
```

The environment variable is available to applications started from the current PowerShell session.

### Prepare the documents

```powershell
.\.venv\Scripts\python.exe .\src\ingest.py
```

This creates `data/processed/chunks.jsonl`. A validation message for D08’s missing `language` field is expected.

Run ingestion again after updating the source documents or metadata.

### Start the application

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the **Local URL** shown in the terminal. Select a station, enter a question, and click **Frage stellen**.

The map uses Leaflet and OpenStreetMap. Internet access is required for map resources and OpenAI requests.

## Evaluation

The evaluation covers 12 questions about direct facts, asset separation, document versions, conflicting statements, and unavailable information.

Results from the recorded evaluation run:

| Metric | Result |
| --- | --- |
| Answers generated | 12/12 |
| Cases with all required sources in the top three | 11/11 applicable cases |
| Answer review | 11 passes, 1 partial pass |
| Median answer generation time | 6.98 seconds |
| Slowest answer generation time | 18.61 seconds |

The partial pass concerned conflicting retention periods. The answer correctly reported five years from D04 and ten years from D06, with both citations. It did not explicitly conclude that the excerpts could not establish which period applied.

The missing-answer case correctly reported that the documents gave no date for the next inspection. That case had no required supporting source and was excluded from the retrieval score.

Run the evaluation from the project root:

```powershell
.\.venv\Scripts\python.exe .\evaluate.py
```

Results are written to a timestamped `evaluation-*.jsonl` file containing the question, retrieved references, answer, timings, and execution status. A full run can make up to 12 OpenAI requests.

These figures describe one run on the demo dataset. Response wording and generation times may vary.

## Limitations

- Retrieval uses keyword matching. English questions may fail to retrieve relevant German passages.
- Search currently covers documents marked as current. Historical queries require additional version-selection logic.
- Citation checks verify references against retrieved evidence. Assessing whether each passage supports a claim requires answer review.
- The question and retrieved excerpts are sent to the OpenAI API.
- Installation in a fresh Windows environment remains to be verified.
- The dataset is limited to short, text-based PDFs. Scanned documents require an additional text-extraction step.

## Further development

Planned improvements include semantic retrieval for alternative wording, explicit support for historical documents, and a broader evaluation dataset.