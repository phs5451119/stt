# ============================================================
# config.py - 시스템 설정값
# ============================================================

# Google 스프레드시트 ID
SPREADSHEET_ID = "1xukLy0Vcoy7aGfgtaMIuE_gM9kAzWT11cQub6aoxTSk"

# Google 서비스 계정 키 파일 경로
CREDENTIALS_FILE = "credentials.json"

# USB 연결 휴대폰 카메라 인덱스 (기본 웹캠=0, 휴대폰=1)
CAMERA_INDEX = 0

# 오차 허용 범위 (mm)
TOLERANCE_MM = 0.5

# 픽셀 → mm 변환 상수
# 설정 방법: 기준 물체(예: 10mm 마커)를 촬영 후
#   PIXEL_PER_MM = 마커 픽셀 수 / 실제 크기(mm)
PIXEL_PER_MM = 10.0  # 예: 1mm = 10픽셀, 실측 후 수정 필요

# Sheets 폴링 주기 (초)
POLL_INTERVAL = 2

# 캡처 이미지 저장 경로
S1_FRAME_PATH = "s1_frame.jpg"
C1_FRAME_PATH = "c1_frame.jpg"

# 시트 이름
SHEET1_NAME = "시트1"
SHEET2_NAME = "테스트 시트2"
SHEET3_NAME = "테스트 시트3"
