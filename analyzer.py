# ============================================================
# analyzer.py - OpenCV 외곽선 분석 모듈
# ============================================================

from __future__ import annotations

import cv2
import numpy as np
from typing import TypedDict, List, Tuple, Optional


class ContourData(TypedDict):
    contours: List[Tuple[int, int]]  # 외곽선 좌표 배열 [(x, y), ...]
    x_outer: int                     # 우측 끝 픽셀 (x + width)
    y_outer: int                     # 하단 끝 픽셀 (y + height)
    x_left: int                      # 좌측 끝 픽셀
    y_top: int                       # 상단 끝 픽셀
    area: float                      # 외곽선 면적 (픽셀²)
    mask: np.ndarray                 # 외곽선 채운 바이너리 마스크


def analyze_contours(image_path: str) -> ContourData:
    """
    이미지에서 가장 큰 외곽선을 검출하여 좌표 데이터를 반환한다.

    처리 순서:
        1. 이미지 로드
        2. 그레이스케일 변환
        3. 가우시안 블러 (노이즈 제거)
        4. Canny 엣지 검출
        5. findContours → 가장 큰 외곽선 선택
        6. boundingRect → x_outer, y_outer 계산

    Args:
        image_path: 분석할 이미지 파일 경로

    Returns:
        ContourData 딕셔너리

    Raises:
        FileNotFoundError: 이미지 로드 실패 시
        ValueError: 외곽선이 검출되지 않을 때
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"이미지를 불러올 수 없습니다: {image_path}")

    h, w = img.shape[:2]

    # 1. 그레이스케일
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 2. 가우시안 블러
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    # 3. Canny 엣지 (자동 임계값: Otsu 기반)
    otsu_thresh, _ = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    edges = cv2.Canny(blurred, otsu_thresh * 0.5, otsu_thresh)

    # 4. 외곽선 검출
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if not contours:
        raise ValueError(f"외곽선이 검출되지 않았습니다: {image_path}")

    # 5. 가장 큰 외곽선 선택
    largest = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(largest)

    # 6. 바운딩 박스
    x, y, bw, bh = cv2.boundingRect(largest)
    x_outer = x + bw   # 우측 끝
    y_outer = y + bh   # 하단 끝

    # 7. 좌표 배열 변환 [(x, y), ...]
    coords = [(int(pt[0][0]), int(pt[0][1])) for pt in largest]

    # 8. 바이너리 마스크 생성 (일치도 계산에 사용)
    mask = np.zeros((h, w), dtype=np.uint8)
    cv2.drawContours(mask, [largest], -1, 255, thickness=cv2.FILLED)

    print(
        f"[Analyzer] {image_path} → 외곽선 좌표 {len(coords)}개 | "
        f"x_outer={x_outer}px  y_outer={y_outer}px  면적={area:.0f}px²"
    )

    return {
        "contours": coords,
        "x_outer": x_outer,
        "y_outer": y_outer,
        "x_left": x,
        "y_top": y,
        "area": area,
        "mask": mask,
    }
