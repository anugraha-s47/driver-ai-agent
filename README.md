# TailorTalk Drive Discovery Agent

Conversational AI agent for searching, filtering, and discovering files inside a designated Google Drive folder.

The project matches the assignment requirements:

- FastAPI backend
- Streamlit chat frontend
- LangChain tool/function calling style agent
- Google Drive Service Account integration
- Uses `files.list` with the Drive API `q` parameter for name, type, content, and date searches

## Project Structure

```text
backend/
  app/
    agent.py          # Conversational orchestration and query planning
    config.py         # Environment settings
    drive_service.py  # Google Drive files.list integration
    main.py           # FastAPI app
    models.py         # Pydantic request/response models
frontend/
  streamlit_app.py    # Chat UI
tests/
  test_query_builder.py
```

## Setup

1. Copy the sample Google Drive folder into your own Google Drive:

   [Sample Folder](https://drive.google.com/drive/folders/1qkx58doSeYrcLjHPDysJyVJ36PsSqqlt)

2. Create a Google Cloud service account and enable the Google Drive API.

3. Share your copied Drive folder with the service account email.

4. Download the service account JSON key.

5. Create a `.env` file:

```bash
cp .env.example .env
```

6. Fill in:

```env
GOOGLE_SERVICE_ACCOUNT_FILE=./service-account.json
GOOGLE_DRIVE_FOLDER_ID=your_copied_folder_id
OPENAI_API_KEY=optional_openai_key
GROQ_API_KEY=optional_groq_key
GOOGLE_API_KEY=optional_gemini_key
```

At least one LLM key is recommended. Without an LLM key, the app uses a deterministic fallback query planner so the Drive search flow still works locally.

`GOOGLE_DRIVE_FOLDER_ID` can be either the raw folder ID or the full folder URL. For example, both of these work:

```env
GOOGLE_DRIVE_FOLDER_ID=1qkx58doSeYrcLjHPDysJyVJ36PsSqqlt
GOOGLE_DRIVE_FOLDER_ID=https://drive.google.com/drive/folders/1qkx58doSeYrcLjHPDysJyVJ36PsSqqlt
```

## Run Locally

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the backend:

```bash
uvicorn backend.app.main:app --reload --port 8000
```

Start the frontend in another terminal:

```bash
streamlit run frontend/streamlit_app.py
```

Open the Streamlit URL shown in the terminal.

## Example Prompts

- Find PDFs about invoices.
- Show me spreadsheets modified last week.
- Search for files containing financial report.
- Find images in the folder.
- Locate documents with "project plan" in the text.

## API

Health check:

```http
GET /health
```

Chat:

```http
POST /chat
Content-Type: application/json

{
  "message": "Find PDFs about revenue from last month",
  "history": []
}
```

## Deployment Notes

Deploy the FastAPI backend and Streamlit frontend separately on Render, Railway, Fly.io, or similar.

Recommended environment variables for production:

- `GOOGLE_SERVICE_ACCOUNT_JSON`: full JSON content of the service account key
- `GOOGLE_DRIVE_FOLDER_ID`: copied folder ID
- one of `OPENAI_API_KEY`, `GROQ_API_KEY`, or `GOOGLE_API_KEY`
- `BACKEND_URL`: backend URL for Streamlit

For Streamlit Cloud, set `BACKEND_URL` to the deployed FastAPI URL.

## Tests

```bash
pytest
```
