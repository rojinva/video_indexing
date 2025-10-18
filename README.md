# Content Understanding Service

This project provides a FastAPI-based REST service for extracting structured data from engineering drawings, work instructions, and similar documents using Azure Content Understanding.

---

## 1. Project Structure

- `app/main.py` – FastAPI entrypoint and REST API.
- `app/services/processor.py` – PDF processing and Azure analyzer orchestration.
- `app/template_map.py` – Maps usecase names to analyzer template files.
- `app/analyzer_templates/` – JSON templates defining extraction schemas.
- `app/utils/` – Utility modules for PDF splitting, Azure client, and environment setup.
- `.env.template` – Example environment variables.
- `requirements.txt` – Python dependencies.

---

## 2. Solution Design & Code Flow

**High-Level Flow:**

1. **API Request**: User sends a POST request to `/extract/` with the PDF file path and usecase.
2. **Template Resolution**: The API looks up the correct analyzer template for the usecase from `template_map.py`.
3. **PDF Processing**: The PDF is split (optionally by page) using `pdf_utils.py`.
4. **Analyzer Creation**: An Azure Content Understanding analyzer is created using the selected template (`cu_utils.py`).
5. **Analysis**: Each PDF part/page is sent to Azure for analysis via `content_understanding_client.py`.
6. **Result Handling**: Results are saved as JSON in an `output_json` folder and returned in the API response.
7. **Cleanup**: Temporary files and analyzers are deleted.

**Key Modules:**
- `main.py`: Handles API requests, input validation, and orchestrates the flow.
- `processor.py`: Manages PDF splitting, Azure analyzer lifecycle, and parallel processing.
- `cu_utils.py` & `content_understanding_client.py`: Handle Azure authentication and API calls.
- `template_map.py`: Maps usecase names to template files.
- `analyzer_templates/`: Contains JSON schemas for extraction.

**Sequence Diagram:**

```
Client --> FastAPI (/extract/) --> Template Map
    --> Processor (split PDF, create analyzer)
        --> Azure Content Understanding (analyze)
    <-- Results (output_json, API response)
```

---

## 3. Setup Instructions

### a. Clone the Repository

```sh
git clone https://dev.azure.com/LamCollection1/DS%20Hub/_git/ent-openai-dt-p2f
cd ent-openai-dt-p2f
```

### b. Create and Activate a Virtual Environment

```sh
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On Linux/Mac:
source .venv/bin/activate
```

### c. Install Dependencies

```sh
pip install -r requirements.txt
```

### d. Configure Environment Variables

1. Copy `.env.template` to `.env` and fill in your Azure details:
    ```
    AZURE_AI_ENDPOINT=your-azure-endpoint
    AZURE_AI_API_KEY=your-azure-api-key
    AZURE_AI_API_VERSION=2025-05-01-preview
    ```
2. The service supports both API key and token-based authentication.

---

## 4. Analyzer Template Creation

- Templates are JSON files in `app/analyzer_templates/`.
- Each template defines a `fieldSchema` describing the structure to extract.
- Example: See `engineering_drawing.json` for a detailed schema.

**Guidelines:**

  - Use `"type"`, `"method"`, and `"description"` for each field.
  - Arrays should define an `"items"` schema.
  - There are three valid `"method"` values:
    - **extract**: Extract specific data, e.g., transaction dates from receipts or line items from invoices, for precise and focused information capture.
    - **classify**: Categorize document content into predefined categories, such as classifying sentiment in customer call transcripts or classifying hotel receipt items.
    - **generate**: Produce new insights or summaries from your documents, including document summaries and chapter overviews, enhancing content accessibility and comprehension.
  - Use clear, descriptive field names and document all fields.
  - For new usecases, create a new template file in this directory.

**Reference:** [Azure Content Understanding Documentation](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/document/overview)

---

## 5. Updating the Template Map

- Edit `app/template_map.py`.
- Add your usecase and template path to `USECASE_TEMPLATE_MAP`:
    ```python
    USECASE_TEMPLATE_MAP = {
        "work_instructions": os.path.join(TEMPLATE_DIR, "work_instructions.json"),
        "engineering_drawing": os.path.join(TEMPLATE_DIR, "engineering_drawing.json"),
        "your_new_usecase": os.path.join(TEMPLATE_DIR, "your_new_template.json"),
    }
    ```

---

## 6. Running the Service Locally

```sh
uvicorn app.main:app --reload
```

- The API will be available at `http://127.0.0.1:8000`.

---

## 7. REST API Usage

### PDF Extraction Endpoint

```
POST /extract/
```

### Request Body

```json
{
  "files": [
    "absolute/path/to/your/file1.pdf",
    "absolute/path/to/your/file2.pdf"
  ],
  "usecase": "engineering_drawing",
  "mode": "page",           // Optional: "page" (default, one page at a time) or "document" (up to 200 pages)
  "pages": "1-5,10,15"       // Optional: Comma-separated list of pages and/or ranges (e.g., "1-5,10,15")
}
```

### Video Extraction Request Body

```json
{
  "files": [
    "absolute/path/to/your/video1.mp4",
    "absolute/path/to/your/video2.mp4"
  ],
  "usecase": "video_plasma"
}
```

- Only .mp4 files are supported for video extraction.
- The output for each video will be saved in an `output_json_video` folder next to the input file.
- Videos larger than 1GB will be automatically split into smaller segments.

### Video Extraction Response

The video extraction endpoint returns a comprehensive knowledge base structure:

```json
{
  "video_analysis_summary": {
    "total_segments": 25,
    "total_keyframes": 15,
    "total_duration_ms": 1065360,
    "total_duration_seconds": 1065.36
  },
  "segments": [
    {
      "segmentId": "7",
      "startTimeMs": 401280,
      "endTimeMs": 463815,
      "description": "Discussion about effects of isolated surfaces in plasma...",
      "duration_seconds": 62.54,
      "related_keyframes": ["keyFrame.450000"]
    }
  ],
  "keyframes": {
    "all_keyframes": ["keyFrame.450000", "keyFrame.500000"],
    "keyframe_to_segment_mapping": {
      "keyFrame.450000": "7",
      "keyFrame.500000": "8"
    }
  },
  "knowledge_base": {
    "timeline_summary": [
      {
        "time_range": "401280ms - 463815ms",
        "duration": "62.54s",
        "topic": "Discussion about effects of isolated surfaces in plasma..."
      }
    ]
  }
}
```

- `usecase` must match a key in `USECASE_TEMPLATE_MAP`.
- `files` must contain accessible file paths to the server.
- `mode` controls how many pages are processed at once: "page" (default, one page at a time) or "document" (up to 200 pages at once).
- `pages` allows you to specify individual pages and/or ranges (e.g., "1-5,10,15"). If omitted, all pages are processed according to the mode.

### Video Extraction Endpoint

```
POST /extract_video/
```

### Example cURL

```sh
# Example: Process pages 1 through 5, 10, and 15 in 'page' mode (default)
---

## 8. Notes

# Example: Process the entire document in 'document' mode (up to 200 pages at once)

- Output JSON files are saved in an `output_json` folder next to the input file.
- Analyzer templates must be highly accurate for automated migration.
```

### Response

- On success: `{ "result": [ ...extracted data... ] }`
- On error: HTTP 400 with details, e.g. `{ "detail": { "error": "Invalid pages format: ..." } }` or `{ "detail": { "error": "None of the requested pages exist in the document. Invalid pages: [...]" } }`
- For Azure authentication, either API key or token-based auth is supported (see `app/utils/cu_utils.py`).

---

## 9. Developer Tips

- Use debug prints in `main.py` and `cu_utils.py` to troubleshoot template resolution and Azure authentication.
- To add new extraction logic, create a new template and update the map.
- For parallel PDF processing, see the ThreadPoolExecutor usage in `processor.py`.
- Clean up temporary files and analyzers to avoid Azure resource leaks.


https://github.com/Azure-Samples/azure-ai-content-understanding-python/tree/main/analyzer_templates
---
