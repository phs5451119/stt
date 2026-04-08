# ============================================================
# camera.py - USB 연결 휴대폰 카메라 프레임 캡처
# ============================================================

from __future__ import annotations

import cv2
from typing import List


def capture_frame(camera_index: int, save_path: str) -> str:
    """
    USB 카메라에서 단일 프레임을 캡처하여 파일로 저장한다.

    Args:
        camera_index: cv2.VideoCapture 인덱스 (config.CAMERA_INDEX)
        save_path:    저장할 이미지 경로 (예: "s1_frame.jpg")

    Returns:
        저장된 이미지 파일 경로

    Raises:
        RuntimeError: 카메라 열기 실패 또는 프레임 캡처 실패 시
    """
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError(
            f"카메라를 열 수 없습니다. CAMERA_INDEX={camera_index}\n"
            "USB 연결 상태 및 카메라 드라이버를 확인하세요."
        )

    # 카메라 준비 대기 (첫 몇 프레임은 노출 조정 중)
    for _ in range(5):
        cap.read()

    ret, frame = cap.read()
    cap.release()

    if not ret or frame is None:
        raise RuntimeError("프레임 캡처에 실패했습니다.")

    cv2.imwrite(save_path, frame)
    print(f"[Camera] 캡처 완료: {save_path}  ({frame.shape[1]}x{frame.shape[0]}px)")
    return save_path


def list_cameras(max_index: int = 5) -> List[int]:
    """
    사용 가능한 카메라 인덱스 목록을 반환한다 (디버그용).
    """
    available = []
    for i in range(max_index):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            available.append(i)
            cap.release()
    return available


if __name__ == "__main__":
    print("사용 가능한 카메라:", list_cameras())
