from backend.app.agent import build_fallback_plan
from backend.app.config import extract_drive_folder_id
from backend.app.drive_service import escape_drive_literal, folder_scope_query


def test_escape_drive_literal() -> None:
    assert escape_drive_literal("Bob's file") == "Bob\\'s file"


def test_folder_scope_query() -> None:
    assert folder_scope_query("abc123") == "'abc123' in parents and trashed = false"


def test_extract_drive_folder_id_from_url() -> None:
    url = "https://drive.google.com/drive/folders/1qkx58doSeYrcLjHPDysJyVJ36PsSqqlt"
    assert extract_drive_folder_id(url) == "1qkx58doSeYrcLjHPDysJyVJ36PsSqqlt"


def test_pdf_query() -> None:
    plan = build_fallback_plan("Find PDFs about invoice")
    assert "mimeType = 'application/pdf'" in plan.q
    assert "invoice" in plan.q


def test_image_query() -> None:
    plan = build_fallback_plan("show me images")
    assert "mimeType contains 'image/'" in plan.q


def test_last_week_query() -> None:
    plan = build_fallback_plan("spreadsheets modified last week")
    assert "mimeType = 'application/vnd.google-apps.spreadsheet'" in plan.q
    assert "modifiedTime >" in plan.q
