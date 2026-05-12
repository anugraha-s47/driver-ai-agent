import json
from pathlib import Path
from functools import lru_cache

from google.oauth2 import service_account
from googleapiclient.discovery import build

from backend.app.config import get_settings
from backend.app.models import DriveFile


DRIVE_SCOPES = ["https://www.googleapis.com/auth/drive.metadata.readonly"]


MIME_ALIASES = {
    "pdf": "application/pdf",
    "pdfs": "application/pdf",
    "document": "application/vnd.google-apps.document",
    "documents": "application/vnd.google-apps.document",
    "doc": "application/vnd.google-apps.document",
    "docs": "application/vnd.google-apps.document",
    "spreadsheet": "application/vnd.google-apps.spreadsheet",
    "spreadsheets": "application/vnd.google-apps.spreadsheet",
    "sheet": "application/vnd.google-apps.spreadsheet",
    "sheets": "application/vnd.google-apps.spreadsheet",
    "presentation": "application/vnd.google-apps.presentation",
    "presentations": "application/vnd.google-apps.presentation",
    "slide": "application/vnd.google-apps.presentation",
    "slides": "application/vnd.google-apps.presentation",
    "image": "image/",
    "images": "image/",
}


def escape_drive_literal(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def folder_scope_query(folder_id: str) -> str:
    return f"'{escape_drive_literal(folder_id)}' in parents and trashed = false"


class DriveSearchService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.service = self._build_service()

    def _build_service(self):
        if not self.settings.drive_folder_id:
            raise RuntimeError("GOOGLE_DRIVE_FOLDER_ID is required.")

        if self.settings.google_service_account_json:
            payload = json.loads(self.settings.google_service_account_json)
            credentials = service_account.Credentials.from_service_account_info(
                payload,
                scopes=DRIVE_SCOPES,
            )
        elif self.settings.google_service_account_file:
            if not Path(self.settings.google_service_account_file).exists():
                raise RuntimeError(
                    f"Service account file not found: {self.settings.google_service_account_file}. "
                    "Download the JSON key and place it at this path, or set GOOGLE_SERVICE_ACCOUNT_JSON."
                )
            credentials = service_account.Credentials.from_service_account_file(
                self.settings.google_service_account_file,
                scopes=DRIVE_SCOPES,
            )
        else:
            raise RuntimeError("Set GOOGLE_SERVICE_ACCOUNT_FILE or GOOGLE_SERVICE_ACCOUNT_JSON.")

        return build("drive", "v3", credentials=credentials, cache_discovery=False)

    def search(self, q: str, page_size: int = 10) -> list[DriveFile]:
        scoped_q = self._scope_query(q)
        response = (
            self.service.files()
            .list(
                q=scoped_q,
                pageSize=page_size,
                corpora="user",
                includeItemsFromAllDrives=True,
                supportsAllDrives=True,
                fields=(
                    "files(id,name,mimeType,webViewLink,modifiedTime,createdTime,"
                    "size,owners(displayName,emailAddress))"
                ),
                orderBy="modifiedTime desc",
            )
            .execute()
        )
        return [self._to_drive_file(item) for item in response.get("files", [])]

    def _scope_query(self, q: str) -> str:
        base = folder_scope_query(self.settings.drive_folder_id)
        cleaned = q.strip()
        if not cleaned:
            return base
        if " in parents" in cleaned:
            return f"{cleaned} and trashed = false" if "trashed" not in cleaned else cleaned
        return f"{base} and ({cleaned})"

    @staticmethod
    def _to_drive_file(item: dict) -> DriveFile:
        owners = [
            owner.get("emailAddress") or owner.get("displayName", "")
            for owner in item.get("owners", [])
            if owner.get("emailAddress") or owner.get("displayName")
        ]
        return DriveFile(
            id=item["id"],
            name=item["name"],
            mime_type=item.get("mimeType", ""),
            web_view_link=item.get("webViewLink"),
            modified_time=item.get("modifiedTime"),
            created_time=item.get("createdTime"),
            size=item.get("size"),
            owners=owners,
        )


@lru_cache
def get_drive_service() -> DriveSearchService:
    return DriveSearchService()
