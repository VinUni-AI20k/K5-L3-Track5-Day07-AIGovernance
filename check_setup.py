#!/usr/bin/env python3
"""Kiểm máy trước buổi Ngày 7: Python, các file của lab, chạy thử các script. In "Sẵn sàng" là xong."""
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass
G = Path(__file__).resolve().parent
ok = True
if sys.version_info < (3, 9):
    print(f"✗ Cần Python 3.9 trở lên, máy đang có {sys.version.split()[0]}"); ok = False
else:
    print(f"✓ Python {sys.version.split()[0]}")
for f in ["du-lieu/tinh-nang.csv", "du-lieu/kiem-soat.csv", "du-lieu/su-co.csv", "du-lieu/nguon-du-lieu.csv",
          "du-lieu/ho-so-tai-xe.csv", "du-lieu/mo-ta-cot.csv", "ngay-07/vong-doi.csv", "ngay-07/su-co.csv",
          "ngay-07/yeu-cau-kiem-duoc.csv", "ngay-07/quyet-dinh-nguon.csv", "ngay-07/quyet-dinh-thuoc-tinh.csv",
          "ngay-07/datasheet.md", "ngay-07/lab-7.md", "du-lieu/khao-sat-ai.csv",
          "ngay-07/khao-sat-phan-loai.csv", "ngay-07/risk-register.csv", "capstone/khung-ai/danh-muc-ai.csv"]:
    if not (G / f).exists():
        print(f"✗ Thiếu {f}"); ok = False
for s in ["kiem_vong_doi.py", "kiem_su_co.py", "kiem_yeu_cau_ai.py", "kiem_datasheet.py", "kiem_danh_muc_ai.py",
          "kiem_khao_sat.py", "kiem_risk_register.py"]:
    r = subprocess.run([sys.executable, "-X", "utf8", str(G / "scripts" / s)], cwd=G, capture_output=True, encoding="utf-8")
    # Với bài chưa điền, bộ kiểm tra trả mã 1 và ghi lỗi dữ liệu ra stdout.
    loi_bai_trong = r.returncode == 1 and not r.stderr.strip() and "✗" in r.stdout
    if r.returncode and not loi_bai_trong:
        chi_tiet = (r.stderr or r.stdout).strip()[-400:]
        print(f"✗ scripts/{s} lỗi chạy (mã {r.returncode}):\n{chi_tiet}"); ok = False
    else:
        print(f"✓ scripts/{s} chạy được")
print("\nSẵn sàng" if ok else "\nChưa sẵn sàng: xem các dòng ✗ ở trên.")
sys.exit(0 if ok else 1)
