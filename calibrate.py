# ============================================================
# calibrate.py - PIXEL_PER_MM 측정 도구
# ============================================================
# 사용법:
#   1. 카메라 앞에 실제 크기를 아는 물체를 놓는다
#      (예: 신용카드 85.6mm, 동전 지름, 자 등)
#   2. python calibrate.py 실행
#   3. 열린 창에서 물체의 한쪽 끝 클릭 → 반대쪽 끝 클릭
#   4. 실제 길이(mm) 입력
#   5. 계산된 PIXEL_PER_MM 값을 config.py에 입력
# ============================================================

import cv2
import config

points = []


def _on_click(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN and len(points) < 2:
        points.append((x, y))
        cv2.circle(param, (x, y), 5, (0, 0, 255), -1)
        if len(points) == 2:
            cv2.line(param, points[0], points[1], (0, 255, 0), 2)
        cv2.imshow("캘리브레이션 - 두 점을 클릭하세요", param)


def main():
    print("=" * 50)
    print("PIXEL_PER_MM 캘리브레이션 도구")
    print("=" * 50)
    print("카메라 앞에 실제 크기를 아는 물체를 놓으세요.")
    print("예시 기준 물체:")
    print("  - 신용카드 가로: 85.6mm")
    print("  - 500원 동전 지름: 26.5mm")
    print("  - 1000원 지폐 가로: 151mm")
    print("  - 자(ruler): 원하는 길이")
    print()

    # 카메라 캡처
    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    if not cap.isOpened():
        print(f"[오류] 카메라를 열 수 없습니다 (인덱스={config.CAMERA_INDEX})")
        return

    print("카메라 준비 중...")
    for _ in range(10):
        cap.read()
    ret, frame = cap.read()
    cap.release()

    if not ret:
        print("[오류] 프레임 캡처 실패")
        return

    img = frame.copy()
    cv2.namedWindow("캘리브레이션 - 두 점을 클릭하세요")
    cv2.setMouseCallback("캘리브레이션 - 두 점을 클릭하세요", _on_click, img)

    print("\n[안내] 창이 열리면 기준 물체의 양 끝을 마우스로 클릭하세요.")
    print("       클릭 후 아무 키나 누르면 계속 진행합니다.")

    cv2.imshow("캘리브레이션 - 두 점을 클릭하세요", img)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

    if len(points) < 2:
        print("[오류] 두 점을 클릭해야 합니다. 다시 실행하세요.")
        return

    # 픽셀 거리 계산
    dx = points[1][0] - points[0][0]
    dy = points[1][1] - points[0][1]
    pixel_dist = (dx**2 + dy**2) ** 0.5
    print(f"\n측정된 픽셀 거리: {pixel_dist:.1f}px")
    print(f"  점1: {points[0]}  점2: {points[1]}")

    # 실제 길이 입력
    while True:
        try:
            real_mm = float(input("\n기준 물체의 실제 길이를 mm로 입력하세요 (예: 85.6): "))
            if real_mm <= 0:
                raise ValueError
            break
        except ValueError:
            print("  올바른 숫자를 입력하세요.")

    pixel_per_mm = pixel_dist / real_mm

    print("\n" + "=" * 50)
    print(f"  실제 길이:      {real_mm}mm")
    print(f"  픽셀 거리:      {pixel_dist:.1f}px")
    print(f"  PIXEL_PER_MM = {pixel_per_mm:.4f}")
    print("=" * 50)
    print(f"\nconfig.py 에 아래 값을 입력하세요:")
    print(f"  PIXEL_PER_MM = {pixel_per_mm:.4f}")

    # config.py 자동 업데이트 여부 확인
    answer = input("\nconfig.py를 자동으로 업데이트할까요? (y/n): ").strip().lower()
    if answer == "y":
        _update_config(pixel_per_mm)
        print("config.py 업데이트 완료!")


def _update_config(value: float):
    with open("config.py", "r", encoding="utf-8") as f:
        content = f.read()

    import re
    new_content = re.sub(
        r"^PIXEL_PER_MM\s*=\s*[\d.]+",
        f"PIXEL_PER_MM = {value:.4f}",
        content,
        flags=re.MULTILINE,
    )

    with open("config.py", "w", encoding="utf-8") as f:
        f.write(new_content)


if __name__ == "__main__":
    main()
