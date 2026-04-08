# ============================================================
# main.py - 메인 진입점 및 전체 흐름 제어
# ============================================================

from __future__ import annotations

import time

import config
from camera import capture_frame
from analyzer import analyze_contours, ContourData
from sheets_client import get_cell, create_or_get_sheet, insert_image
from comparator import compare
from typing import Optional


def main() -> None:
    print("=" * 60)
    print("카메라 외곽선 분석 시스템 시작")
    print(f"  스프레드시트: {config.SPREADSHEET_ID}")
    print(f"  카메라 인덱스: {config.CAMERA_INDEX}")
    print(f"  오차 허용치: {config.TOLERANCE_MM}mm")
    print(f"  픽셀/mm: {config.PIXEL_PER_MM}")
    print(f"  폴링 주기: {config.POLL_INTERVAL}초")
    print("=" * 60)

    s1: Optional[ContourData] = None
    c1: Optional[ContourData] = None

    while True:
        try:
            a1 = get_cell(config.SHEET1_NAME, "A1")
            b1 = get_cell(config.SHEET1_NAME, "B1")
        except Exception as e:
            print(f"[오류] Sheets 읽기 실패: {e}")
            time.sleep(config.POLL_INTERVAL)
            continue

        # ── 단계 1: A1 == 1 → 기준 영상(s1) 캡처 ──────────────────
        if a1 == 1 and s1 is None:
            print("\n[단계 1] A1=1 감지 → 기준 영상 캡처 시작")
            try:
                capture_frame(config.CAMERA_INDEX, config.S1_FRAME_PATH)
                s1 = analyze_contours(config.S1_FRAME_PATH)

                create_or_get_sheet(config.SHEET2_NAME)
                insert_image(config.SHEET2_NAME, config.S1_FRAME_PATH)

                print(f"[단계 1 완료] s1 저장 완료 → {config.SHEET2_NAME} 에 이미지 삽입")
            except Exception as e:
                print(f"[오류] 기준 영상 처리 실패: {e}")
                s1 = None  # 재시도 허용

        # ── 단계 2: B1 == 1 → 비교 영상(c1) 캡처 & 분석 ───────────
        if b1 == 1 and s1 is not None and c1 is None:
            print("\n[단계 2] B1=1 감지 → 비교 영상 캡처 시작")
            try:
                capture_frame(config.CAMERA_INDEX, config.C1_FRAME_PATH)
                c1 = analyze_contours(config.C1_FRAME_PATH)

                create_or_get_sheet(config.SHEET3_NAME)
                insert_image(config.SHEET3_NAME, config.C1_FRAME_PATH)

                print(f"[단계 2 완료] c1 저장 완료 → {config.SHEET3_NAME} 에 이미지 삽입")
            except Exception as e:
                print(f"[오류] 비교 영상 처리 실패: {e}")
                c1 = None  # 재시도 허용

        # ── 단계 3: s1, c1 모두 준비되면 비교 수행 ─────────────────
        if s1 is not None and c1 is not None:
            print("\n[단계 3] s1 vs c1 오차 분석 시작")
            compare(
                s1=s1,
                c1=c1,
                pixel_per_mm=config.PIXEL_PER_MM,
                tolerance_mm=config.TOLERANCE_MM,
            )
            print("[완료] 분석이 끝났습니다. 프로그램을 종료합니다.")
            break

        # ── 상태 출력 ────────────────────────────────────────────────
        status_s1 = "완료" if s1 is not None else f"대기중 (A1={a1})"
        status_c1 = "완료" if c1 is not None else f"대기중 (B1={b1})"
        print(f"[폴링] s1:{status_s1}  c1:{status_c1}  → {config.POLL_INTERVAL}초 후 재확인")

        time.sleep(config.POLL_INTERVAL)


if __name__ == "__main__":
    main()
