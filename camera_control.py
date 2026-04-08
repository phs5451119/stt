"""
PC → 안드로이드 카메라 제어 프로그램
=====================================
[구조]
  scrcpy  : 휴대폰 화면을 PC 창으로 미러링 (카메라 앱 자동 실행)
  tkinter : PC 제어 패널 (줌 슬라이더, 촬영 버튼)
  ADB     : 줌(볼륨키) / 촬영 키이벤트 전송 + 사진 PC 저장

[키보드 단축키] ─ 제어 패널 창에 포커스 필요
  ↑ / =  : 줌 인
  ↓ / -  : 줌 아웃
  Enter  : 촬영 (찍은 사진 자동으로 PC 저장)
  S      : 사진 저장만 (마지막 촬영 파일 가져오기)
  Q/Esc  : 종료

[사전 준비]
  1. 휴대폰 USB 디버깅 활성화 (설정 → 개발자 옵션)
  2. USB 케이블 연결 후 "USB 디버깅 허용" 선택
  3. scrcpy 설치:   winget install Genymobile.scrcpy
  4. ADB PATH 등록 (scrcpy 설치 시 자동 포함)
"""

from __future__ import annotations

import os
import re
import subprocess
import threading
import time
import sys

# Windows 콘솔 한글 출력
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import tkinter as tk
from tkinter import messagebox, filedialog
from datetime import datetime
from pathlib import Path

# ── 설정 ────────────────────────────────────────────────────────
CAMERA_PACKAGE   = "com.sec.android.app.camera"   # 삼성 카메라 (다른 기종은 수정)
SCRCPY_MAX_SIZE  = 900                              # 미러링 창 최대 너비 (px)

# PC 저장 폴더 (없으면 자동 생성)
SAVE_DIR = Path.home() / "Pictures" / "PhoneCaptures"

# Android 키코드
KEYCODE_ZOOM_IN     = 168  # 줌 인
KEYCODE_ZOOM_OUT    = 169  # 줌 아웃
KEYCODE_CAMERA      = 27   # 셔터 (하드웨어 카메라 키)

# 삼성 카메라 DCIM 경로
PHONE_DCIM = "/sdcard/DCIM/Camera"
# ────────────────────────────────────────────────────────────────


def adb(*args: str, timeout: int = 8) -> str:
    try:
        r = subprocess.run(
            ["adb", *args],
            capture_output=True, text=True,
            encoding="utf-8", errors="ignore",
            timeout=timeout,
        )
        return (r.stdout + r.stderr).strip()
    except FileNotFoundError:
        return "ADB_NOT_FOUND"
    except subprocess.TimeoutExpired:
        return "TIMEOUT"


def adb_async(*args: str):
    """블로킹 없이 ADB 명령 실행."""
    threading.Thread(
        target=lambda: adb(*args),
        daemon=True
    ).start()


def check_adb_device() -> bool:
    out = adb("devices")
    return any("\tdevice" in line for line in out.splitlines())


# ── 줌 제어 ─────────────────────────────────────────────────────
# Samsung 카메라는 볼륨키 이벤트로 줌 조절 (keyevent 방식이 가장 호환성 높음)
def zoom_in():
    adb_async("shell", "input", "keyevent", str(KEYCODE_ZOOM_IN))


def zoom_out():
    adb_async("shell", "input", "keyevent", str(KEYCODE_ZOOM_OUT))


def take_photo():
    """셔터 키이벤트 전송."""
    adb_async("shell", "input", "keyevent", str(KEYCODE_CAMERA))


# ── 사진 PC 저장 ─────────────────────────────────────────────────
def get_latest_photo_path() -> str | None:
    """폰 DCIM에서 가장 최근 파일 경로를 반환."""
    out = adb("shell", f"ls -t {PHONE_DCIM}/")
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    # 이미지 파일만 필터
    images = [f for f in lines if re.search(r'\.(jpg|jpeg|png|heic)$', f, re.IGNORECASE)]
    if not images:
        return None
    return f"{PHONE_DCIM}/{images[0]}"


def pull_latest_photo(save_dir: Path) -> str | None:
    """가장 최근 폰 사진을 PC로 복사 후 저장 경로 반환."""
    phone_path = get_latest_photo_path()
    if not phone_path:
        return None
    save_dir.mkdir(parents=True, exist_ok=True)
    filename = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + Path(phone_path).name
    local_path = save_dir / filename
    result = adb("pull", phone_path, str(local_path))
    if local_path.exists():
        return str(local_path)
    return None


# ── 카메라 앱 ADB 실행 ───────────────────────────────────────────
def open_camera_app():
    """ADB로 카메라 앱을 직접 실행 (scrcpy 버전 무관)."""
    adb("shell", "am", "start", "-a", "android.media.action.STILL_IMAGE_CAMERA")


# ── scrcpy 실행 ──────────────────────────────────────────────────
def launch_scrcpy() -> subprocess.Popen:
    cmd = [
        "scrcpy",
        f"--max-size={SCRCPY_MAX_SIZE}",
        "--window-title", "Phone Camera (PC Control)",
        "--stay-awake",
    ]
    # stderr 파일로 저장 → 오류 발생 시 사용자에게 표시
    log = open("scrcpy_error.log", "w", encoding="utf-8")
    return subprocess.Popen(cmd, stdout=log, stderr=log)


# ── 제어 패널 GUI ────────────────────────────────────────────────
class ControlPanel(tk.Tk):
    BG    = "#1e1e2e"
    FG    = "#cdd6f4"
    ACC   = "#89b4fa"
    GREEN = "#a6e3a1"
    RED   = "#f38ba8"
    GRAY  = "#45475a"
    ORANGE= "#fab387"

    def __init__(self, scrcpy_proc: subprocess.Popen, save_dir: Path):
        super().__init__()
        self.scrcpy_proc = scrcpy_proc
        self.save_dir    = save_dir
        self.zoom_level  = 0
        self._zoom_job   = None   # 연속 줌 타이머 ID
        self._holding    = False

        self.title("카메라 제어 패널")
        self.resizable(False, False)
        self.configure(bg=self.BG)

        self._build_ui()
        self._bind_keys()
        self.after(5000, self._check_scrcpy)  # 첫 체크는 5초 후 (연결 안정화 대기)

    # ── UI ───────────────────────────────────────────────────────
    def _build_ui(self):
        B, F, A, G = self.BG, self.FG, self.ACC, self.GRAY
        FT  = ("Segoe UI", 10)
        FTB = ("Segoe UI", 10, "bold")
        FTT = ("Segoe UI", 13, "bold")
        FCO = ("Consolas", 10, "bold")
        FZO = ("Segoe UI", 26, "bold")

        tk.Label(self, text="PC → Phone Camera Control",
                 font=FTT, bg=B, fg=A).pack(pady=(16, 2))
        tk.Label(self, text="이 창에 포커스를 두고 키보드를 사용하세요",
                 font=FT, bg=B, fg=G).pack(pady=(0, 8))

        self._sep()

        # 줌 단계 표시
        zf = tk.Frame(self, bg=B); zf.pack()
        tk.Label(zf, text="줌 단계", font=FT, bg=B, fg=G).pack()
        self.lbl_zoom = tk.Label(zf, text="0", font=FZO, bg=B, fg=F, width=5)
        self.lbl_zoom.pack()

        self._sep()

        # 줌 버튼 행
        bf = tk.Frame(self, bg=B); bf.pack(fill="x", padx=24, pady=4)
        btn_in  = tk.Button(bf, text="＋  줌 인",  font=FTB,
                            bg=self.GREEN, fg="#1e1e2e", relief="flat", cursor="hand2",
                            activebackground="#94e2d5")
        btn_out = tk.Button(bf, text="－  줌 아웃", font=FTB,
                            bg=self.ORANGE, fg="#1e1e2e", relief="flat", cursor="hand2",
                            activebackground="#f9e2af")

        # 꾹 누르기 지원
        for btn, fn in ((btn_in, self._zoom_in), (btn_out, self._zoom_out)):
            btn.bind("<ButtonPress-1>",   lambda e, f=fn: self._start_hold(f))
            btn.bind("<ButtonRelease-1>", lambda e: self._stop_hold())
            btn.pack(side="left", expand=True, fill="x", padx=3, ipady=6)

        self._sep()

        # 촬영 버튼
        tk.Button(
            self, text="●  촬영  (Enter)",
            font=("Segoe UI", 12, "bold"),
            bg=self.RED, fg="white", relief="flat", cursor="hand2",
            activebackground="#eba0ac",
            command=self._photo,
        ).pack(fill="x", padx=24, ipady=8, pady=4)

        # 저장 폴더 표시 + 변경 버튼
        sf = tk.Frame(self, bg=B); sf.pack(fill="x", padx=24, pady=(2, 0))
        tk.Label(sf, text="저장 폴더:", font=FT, bg=B, fg=G).pack(side="left")
        self.lbl_dir = tk.Label(sf, text=str(self.save_dir), font=FT,
                                bg=B, fg=F, anchor="w", wraplength=260)
        self.lbl_dir.pack(side="left", fill="x", expand=True)
        tk.Button(sf, text="변경", font=FT, bg=G, fg=F, relief="flat",
                  cursor="hand2", command=self._change_dir).pack(side="right")

        self._sep()

        # 단축키 안내
        for k, d in [("↑ / =", "줌 인"), ("↓ / -", "줌 아웃"),
                     ("Enter", "촬영 + PC 저장"), ("S", "마지막 사진 PC에 저장"),
                     ("Q / Esc", "종료")]:
            r = tk.Frame(self, bg=B); r.pack(fill="x", padx=28, pady=1)
            tk.Label(r, text=k, font=FCO, bg=B, fg=A, width=12, anchor="w").pack(side="left")
            tk.Label(r, text=d, font=FT,  bg=B, fg=F, anchor="w").pack(side="left")

        self._sep()

        # 상태 바
        self.var_status = tk.StringVar(value="준비 완료")
        self.lbl_status = tk.Label(self, textvariable=self.var_status,
                                   font=FT, bg=B, fg=G)
        self.lbl_status.pack(pady=(2, 10))

    def _sep(self):
        tk.Frame(self, bg=self.GRAY, height=1).pack(fill="x", padx=16, pady=6)

    # ── 키 바인딩 ─────────────────────────────────────────────────
    def _bind_keys(self):
        self.bind("<Up>",     lambda e: self._zoom_in())
        self.bind("<equal>",  lambda e: self._zoom_in())
        self.bind("<plus>",   lambda e: self._zoom_in())
        self.bind("<Down>",   lambda e: self._zoom_out())
        self.bind("<minus>",  lambda e: self._zoom_out())
        self.bind("<Return>", lambda e: self._photo())
        self.bind("<s>",      lambda e: self._save_last())
        self.bind("<S>",      lambda e: self._save_last())
        self.bind("<q>",      lambda e: self._quit())
        self.bind("<Q>",      lambda e: self._quit())
        self.bind("<Escape>", lambda e: self._quit())
        self.focus_force()

    # ── 줌 ────────────────────────────────────────────────────────
    def _zoom_in(self):
        self.zoom_level += 1
        self._refresh_zoom()
        zoom_in()
        self._set_status("줌 인")

    def _zoom_out(self):
        self.zoom_level -= 1
        self._refresh_zoom()
        zoom_out()
        self._set_status("줌 아웃")

    def _refresh_zoom(self):
        lvl = self.zoom_level
        self.lbl_zoom.config(
            text=f"+{lvl}" if lvl > 0 else str(lvl),
            fg=self.ACC if lvl > 0 else (self.ORANGE if lvl < 0 else self.FG)
        )

    def _start_hold(self, fn):
        self._holding = True
        self._hold_tick(fn)

    def _hold_tick(self, fn):
        if not self._holding:
            return
        fn()
        self._zoom_job = self.after(300, lambda: self._hold_tick(fn))

    def _stop_hold(self):
        self._holding = False
        if self._zoom_job:
            self.after_cancel(self._zoom_job)
            self._zoom_job = None

    # ── 촬영 ──────────────────────────────────────────────────────
    def _photo(self):
        take_photo()
        self._set_status("촬영 중...")
        self.lbl_zoom.config(fg=self.RED)
        # 촬영 후 1.5초 대기 후 사진 pull
        self.after(1500, self._pull_after_shoot)

    def _pull_after_shoot(self):
        self.lbl_zoom.config(fg=self.FG)
        self._save_last(auto=True)

    def _save_last(self, auto: bool = False):
        self._set_status("사진 가져오는 중..." )
        def _worker():
            path = pull_latest_photo(self.save_dir)
            if path:
                self.after(0, lambda: self._set_status(f"저장 완료: {Path(path).name}", 4000))
            else:
                msg = "자동 저장 실패 (폰 사진 없음)" if auto else "사진을 찾을 수 없습니다"
                self.after(0, lambda: self._set_status(msg, 3000))
        threading.Thread(target=_worker, daemon=True).start()

    # ── 저장 폴더 변경 ────────────────────────────────────────────
    def _change_dir(self):
        d = filedialog.askdirectory(initialdir=str(self.save_dir), title="저장 폴더 선택")
        if d:
            self.save_dir = Path(d)
            self.lbl_dir.config(text=str(self.save_dir))

    # ── 상태 메시지 ───────────────────────────────────────────────
    def _set_status(self, msg: str, clear_after: int = 2000):
        self.var_status.set(msg)
        self.after(clear_after, lambda: self.var_status.set("준비 완료"))

    # ── scrcpy 감시 ───────────────────────────────────────────────
    def _check_scrcpy(self):
        if self.scrcpy_proc.poll() is not None:
            # 로그 파일에서 오류 내용 읽기
            log_msg = ""
            try:
                with open("scrcpy_error.log", encoding="utf-8", errors="ignore") as f:
                    log_msg = f.read().strip()[-800:]  # 마지막 800자
            except Exception:
                pass
            detail = f"\n\n[scrcpy 오류 로그]\n{log_msg}" if log_msg else ""
            messagebox.showerror("scrcpy 종료",
                f"카메라 미러링 창(scrcpy)이 예기치 않게 종료됐습니다.{detail}")
            self.destroy()
            return
        self.after(1500, self._check_scrcpy)

    def _quit(self):
        if self.scrcpy_proc.poll() is None:
            self.scrcpy_proc.terminate()
        self.destroy()


# ── 진입점 ───────────────────────────────────────────────────────
def main():
    print("=" * 55)
    print("  PC → Phone Camera Control")
    print("=" * 55)

    # ADB 확인
    print("[1/2] ADB 장치 확인 중...")
    if not check_adb_device():
        print("[오류] 연결된 Android 장치가 없습니다.")
        print("  ① USB 디버깅이 켜져 있는지 확인 (설정 → 개발자 옵션)")
        print("  ② USB 케이블 재연결 후 '허용' 선택")
        sys.exit(1)
    print("[OK] 장치 연결 확인")

    # 카메라 앱 먼저 ADB로 실행
    print("[2/3] 카메라 앱 실행 중...")
    open_camera_app()
    time.sleep(1.5)   # 앱 초기화 대기
    print("[OK] 카메라 앱 실행 완료")

    # scrcpy 실행 (화면 미러링만)
    print("[3/3] scrcpy 미러링 시작...")
    try:
        proc = launch_scrcpy()
    except FileNotFoundError:
        print("[오류] scrcpy를 찾을 수 없습니다.")
        print("  설치: winget install Genymobile.scrcpy")
        sys.exit(1)

    time.sleep(2.5)   # scrcpy 연결 대기

    print(f"[OK] scrcpy 실행 완료")
    print(f"[저장 폴더] {SAVE_DIR}")
    print("\n제어 패널에 포커스를 두고 키보드를 사용하세요.\n")

    app = ControlPanel(proc, SAVE_DIR)
    app.mainloop()

    print("[종료] 프로그램을 종료했습니다.")


if __name__ == "__main__":
    main()
