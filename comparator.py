# ============================================================
# comparator.py - s1 vs c1 외곽선 비교 및 오차 분석
# ============================================================

import numpy as np
from analyzer import ContourData


def compare(
    s1: ContourData,
    c1: ContourData,
    pixel_per_mm: float,
    tolerance_mm: float,
) -> dict:
    """
    s1(기준)과 c1(비교)의 외곽선 좌표 차이를 분석한다.

    계산 항목:
        dx1 = |s1.x_outer - c1.x_outer| / pixel_per_mm  (mm)
        dy1 = |s1.y_outer - c1.y_outer| / pixel_per_mm  (mm)

    출력:
        - 오차 초과 시: "오차범위가 넘었다 dx1:= ..." / "오차범위가 넘었다 dy1:= ..."
        - 오차 이내 시: 일치도 % (마스크 IoU 기반)

    Args:
        s1:            기준 영상 외곽선 데이터 (analyze_contours 반환값)
        c1:            비교 영상 외곽선 데이터
        pixel_per_mm:  픽셀/mm 변환 상수 (config.PIXEL_PER_MM)
        tolerance_mm:  허용 오차 (config.TOLERANCE_MM)

    Returns:
        {
            "dx1": float,        # mm 단위
            "dy1": float,        # mm 단위
            "dx1_over": bool,    # 오차 초과 여부
            "dy1_over": bool,
            "match_pct": float | None,  # 일치도 % (오차 이내일 때만)
        }
    """
    # 픽셀 차이 → mm 변환
    dx1 = abs(s1["x_outer"] - c1["x_outer"]) / pixel_per_mm
    dy1 = abs(s1["y_outer"] - c1["y_outer"]) / pixel_per_mm

    dx1_over = dx1 > tolerance_mm
    dy1_over = dy1 > tolerance_mm

    print("\n" + "=" * 50)
    print("[비교 결과]")
    print(f"  기준(s1) x_outer = {s1['x_outer']}px  y_outer = {s1['y_outer']}px")
    print(f"  비교(c1) x_outer = {c1['x_outer']}px  y_outer = {c1['y_outer']}px")
    print(f"  dx1 = {dx1:.3f}mm  dy1 = {dy1:.3f}mm  (허용 오차: ±{tolerance_mm}mm)")
    print("-" * 50)

    if dx1_over:
        print(f"오차범위가 넘었다 dx1:= {dx1:.3f}mm")
    if dy1_over:
        print(f"오차범위가 넘었다 dy1:= {dy1:.3f}mm")

    match_pct = None
    if not dx1_over and not dy1_over:
        match_pct = _calc_match_pct(s1["mask"], c1["mask"])
        print(f"일치도: {match_pct:.1f}%")

    print("=" * 50 + "\n")

    return {
        "dx1": dx1,
        "dy1": dy1,
        "dx1_over": dx1_over,
        "dy1_over": dy1_over,
        "match_pct": match_pct,
    }


def _calc_match_pct(mask_s1: np.ndarray, mask_c1: np.ndarray) -> float:
    """
    두 바이너리 마스크의 IoU(Intersection over Union)를 % 로 반환한다.

    마스크 크기가 다를 경우 더 큰 쪽에 맞춰 패딩한다.
    """
    h = max(mask_s1.shape[0], mask_c1.shape[0])
    w = max(mask_s1.shape[1], mask_c1.shape[1])

    def _pad(mask: np.ndarray) -> np.ndarray:
        padded = np.zeros((h, w), dtype=np.uint8)
        padded[: mask.shape[0], : mask.shape[1]] = mask
        return padded

    m1 = _pad(mask_s1).astype(bool)
    m2 = _pad(mask_c1).astype(bool)

    intersection = np.logical_and(m1, m2).sum()
    union = np.logical_or(m1, m2).sum()

    if union == 0:
        return 100.0
    return float(intersection / union) * 100.0
