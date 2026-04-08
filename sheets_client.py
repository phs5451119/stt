# ============================================================
# sheets_client.py - Google Sheets / Drive API 연동
# ============================================================

import io
import time
import requests as req_lib

import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

import config

# OAuth 스코프
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

_gc: gspread.Client | None = None
_drive_service = None
_sheets_service = None


def _get_clients():
    """서비스 클라이언트를 초기화하고 캐싱한다."""
    global _gc, _drive_service, _sheets_service
    if _gc is None:
        creds = Credentials.from_service_account_file(config.CREDENTIALS_FILE, scopes=SCOPES)
        _gc = gspread.authorize(creds)
        _drive_service = build("drive", "v3", credentials=creds)
        _sheets_service = build("sheets", "v4", credentials=creds)
    return _gc, _drive_service, _sheets_service


def get_cell(sheet_name: str, cell: str) -> int | None:
    """
    지정한 시트의 셀 값을 읽어 정수로 반환한다.
    값이 없거나 숫자가 아니면 None 반환.

    Args:
        sheet_name: 시트 이름 (예: "시트1")
        cell:       셀 주소 (예: "A1")
    """
    gc, _, _ = _get_clients()
    spreadsheet = gc.open_by_key(config.SPREADSHEET_ID)
    ws = spreadsheet.worksheet(sheet_name)
    value = ws.acell(cell).value
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def create_or_get_sheet(sheet_name: str) -> gspread.Worksheet:
    """
    시트가 없으면 생성하고, 있으면 기존 시트를 반환한다.

    Args:
        sheet_name: 생성할 시트 이름
    """
    gc, _, _ = _get_clients()
    spreadsheet = gc.open_by_key(config.SPREADSHEET_ID)
    try:
        ws = spreadsheet.worksheet(sheet_name)
        print(f"[Sheets] 기존 시트 사용: {sheet_name}")
    except gspread.exceptions.WorksheetNotFound:
        ws = spreadsheet.add_worksheet(title=sheet_name, rows=100, cols=20)
        print(f"[Sheets] 새 시트 생성: {sheet_name}")
    return ws


def _upload_image_to_drive(image_path: str) -> str:
    """
    이미지를 Google Drive에 업로드하고 공개 URL을 반환한다.

    Args:
        image_path: 업로드할 이미지 파일 경로

    Returns:
        공개 접근 가능한 이미지 URL
    """
    _, drive_service, _ = _get_clients()

    file_metadata = {"name": image_path.split("/")[-1].split("\\")[-1]}
    with open(image_path, "rb") as f:
        media = MediaIoBaseUpload(io.BytesIO(f.read()), mimetype="image/jpeg")

    uploaded = drive_service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id",
    ).execute()

    file_id = uploaded["id"]

    # 파일을 공개 읽기 권한으로 설정
    drive_service.permissions().create(
        fileId=file_id,
        body={"type": "anyone", "role": "reader"},
    ).execute()

    public_url = f"https://drive.google.com/uc?id={file_id}"
    print(f"[Drive] 이미지 업로드 완료: {public_url}")
    return public_url


def insert_image(sheet_name: str, image_path: str, cell: str = "A1") -> None:
    """
    이미지를 Google Drive에 업로드한 후 시트의 지정 셀에 IMAGE() 수식으로 삽입한다.

    Args:
        sheet_name:  삽입할 시트 이름
        image_path:  삽입할 이미지 파일 경로
        cell:        삽입 위치 셀 (기본값 "A1")
    """
    gc, _, _ = _get_clients()
    spreadsheet = gc.open_by_key(config.SPREADSHEET_ID)
    ws = spreadsheet.worksheet(sheet_name)

    public_url = _upload_image_to_drive(image_path)

    # IMAGE() 수식으로 삽입 (mode=1: 셀 크기에 맞춤)
    formula = f'=IMAGE("{public_url}", 1)'
    ws.update(cell, [[formula]], value_input_option="USER_ENTERED")

    # 이미지가 잘 보이도록 행 높이 조정 (픽셀 단위)
    _set_row_height(spreadsheet.id, ws.id, row_index=0, height_px=400)
    print(f"[Sheets] 이미지 삽입 완료: {sheet_name} {cell}")


def _set_row_height(spreadsheet_id: str, sheet_id: int, row_index: int, height_px: int) -> None:
    """Google Sheets API batchUpdate로 행 높이를 설정한다."""
    _, _, sheets_service = _get_clients()
    body = {
        "requests": [
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "ROWS",
                        "startIndex": row_index,
                        "endIndex": row_index + 1,
                    },
                    "properties": {"pixelSize": height_px},
                    "fields": "pixelSize",
                }
            }
        ]
    }
    sheets_service.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id, body=body
    ).execute()
