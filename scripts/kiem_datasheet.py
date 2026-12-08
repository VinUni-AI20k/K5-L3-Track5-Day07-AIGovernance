#!/usr/bin/env python3
"""Lab 7: kiểm nguồn gốc và lập số liệu cho datasheet của tập huấn luyện DriverFast.

Đọc:
  du-lieu/ho-so-tai-xe.csv, du-lieu/nguon-du-lieu.csv, du-lieu/mo-ta-cot.csv
  ngay-07/quyet-dinh-nguon.csv     nguon, quyet_dinh (DUNG | DUNG_CO_DIEU_KIEN | LOAI), can_cu, loc_bo, ghi_chu
                                   loc_bo: các dòng phải bỏ khỏi nguồn này, dạng cot=gia_tri; nhiều điều kiện cách nhau bằng ";"
  ngay-07/quyet-dinh-thuoc-tinh.csv cot, quyet_dinh (KHOA | NHAN | DAC_TRUNG | KIEM_DINH | BO), ly_do
  ngay-07/datasheet.md
Ghi ket-qua/so-lieu-datasheet.md để nhóm chép số vào datasheet.
Cách dùng: python3 scripts/kiem_datasheet.py [--bo-qua-datasheet]"""
import argparse
import re
import sys
from collections import Counter, defaultdict
from statistics import mean

from _chung import GOC, Bao, cramers_v, doc, tach, trong, utf8

QD_NGUON = {"DUNG", "DUNG_CO_DIEU_KIEN", "LOAI"}
QD_COT = {"KHOA": "định danh, không vào mô hình", "NHAN": "nhãn mô hình học",
          "DAC_TRUNG": "đầu vào của mô hình", "KIEM_DINH": "không vào mô hình, giữ riêng để đo công bằng",
          "BO": "không giữ trong tập huấn luyện"}
NHAY_CAM = {"gioi_tinh", "tuoi", "hon_nhan"}  # Bộ luật Lao động 2019, khoản 8 Điều 3
KET_LUAN = {"DUNG_DUOC", "DUNG_CO_DIEU_KIEN", "CHUA_DUNG_DUOC"}
MUC = ["## 1. Động cơ", "## 2. Thành phần", "## 3. Thu thập", "## 4. Tiền xử lý và gán nhãn",
       "## 5. Mục đích sử dụng", "## 6. Phân phối", "## 7. Bảo trì"]
NGUONG_V, NGUONG_45 = 0.2, 0.8


def nhom_tuoi(t):
    t = int(t)
    return "<30" if t < 30 else "30-39" if t < 40 else "40-49" if t < 50 else "50+"


def pearson(x, y):
    if len(x) < 3:
        return 0.0
    mx, my = mean(x), mean(y)
    sx = sum((a - mx) ** 2 for a in x) ** .5
    sy = sum((b - my) ** 2 for b in y) ** .5
    return 0.0 if not sx or not sy else sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy)


def doc_loc(s, cot_hop_le, b, nguon):
    dk = []
    for p in tach(s):
        if "=" not in p:
            b.x(f"{nguon}: loc_bo “{p}” phải có dạng cot=gia_tri"); continue
        c, v = (x.strip() for x in p.split("=", 1))
        if c not in cot_hop_le:
            b.x(f"{nguon}: loc_bo dùng cột không có “{c}”"); continue
        dk.append((c, v))
    return dk


def main():
    utf8()
    ap = argparse.ArgumentParser()
    ap.add_argument("--bo-qua-datasheet", action="store_true", help="chưa kiểm datasheet.md (dùng ở Bước 2–3)")
    a = ap.parse_args()
    b = Bao()
    ho_so = doc("du-lieu/ho-so-tai-xe.csv")
    nguon = {r["nguon"]: r for r in doc("du-lieu/nguon-du-lieu.csv")}
    cot_ds = [r["cot"] for r in doc("du-lieu/mo-ta-cot.csv")]
    out = []

    def p(s=""):
        print(s); out.append(s)

    # ---------- 1. nguồn gốc
    try:
        qd = {r.get("nguon", ""): r for r in doc("ngay-07/quyet-dinh-nguon.csv")}
    except FileNotFoundError:
        print("✗ không thấy ngay-07/quyet-dinh-nguon.csv"); return 1
    p("# Số liệu cho datasheet DriverFast\n")
    p("## Nguồn gốc\n")
    p("| Nguồn | Số hồ sơ | Tương quan điểm test với nhãn | Đã phản đối huấn luyện | Quyết định của nhóm |")
    p("|---|---|---|---|---|")
    giu, loc = [], {}
    for n in nguon:
        rs = [r for r in ho_so if r["nguon"] == n]
        rho = pearson([int(r["diem_bai_test"]) for r in rs], [r["ket_qua"] == "DUYET" for r in rs])
        pd = sum(r["phan_doi_huan_luyen"] == "co" for r in rs)
        q = qd.get(n)
        if not q:
            b.x(f"quyet-dinh-nguon.csv thiếu nguồn {n}"); quyet = "·"
        else:
            quyet = q.get("quyet_dinh", "")
            if quyet not in QD_NGUON:
                b.x(f"{n}: quyet_dinh phải là {', '.join(sorted(QD_NGUON))}"); quyet = "·"
            if trong(q.get("can_cu")):
                b.x(f"{n}: chưa ghi can_cu")
            if quyet == "DUNG_CO_DIEU_KIEN" and trong(q.get("loc_bo")) and trong(q.get("ghi_chu")):
                b.x(f"{n}: dùng có điều kiện thì phải ghi điều kiện ở loc_bo hoặc ghi_chu")
            if quyet in ("DUNG", "DUNG_CO_DIEU_KIEN"):
                giu.append(n)
                loc[n] = doc_loc(q.get("loc_bo"), cot_ds, b, n)
        if quyet in ("DUNG", "DUNG_CO_DIEU_KIEN") and abs(rho) < 0.15:
            b.w(f"nhãn của nguồn {n} gần như không liên quan tới điểm bài test (tương quan {rho:+.2f}): ai gán nhãn, theo tiêu chí gì?")
        p(f"| {n} | {len(rs)} | {rho:+.2f} | {pd} | {quyet} |")
    p("\n> Tương quan gần 0: nhãn của nguồn đó gần như không liên quan tới năng lực đo được. Xem cột nhan_ket_qua trong du-lieu/nguon-du-lieu.csv.")
    tap = [r for r in ho_so if r["nguon"] in giu and not any(r.get(c) == v for c, v in loc.get(r["nguon"], []))]
    if not giu:
        if any(q.get("quyet_dinh") == "LOAI" for q in qd.values()) and all(q.get("quyet_dinh") in QD_NGUON for q in qd.values()):
            b.x("đã loại mọi nguồn: tập huấn luyện rỗng")
            return b.ket("datasheet")
        b.x("chưa giữ nguồn nào: số liệu dưới đây tính tạm trên toàn bộ hồ sơ để nhóm khám phá")
        tap = list(ho_so)
    con_pd = sum(r["phan_doi_huan_luyen"] == "co" for r in tap)
    if con_pd:
        b.w(f"{con_pd} hồ sơ đã phản đối dùng để huấn luyện vẫn nằm trong tập (xem lại Ngày 6: quyền phản đối)")
    p(f"\nTập huấn luyện sau khi lọc: **{len(tap)} hồ sơ** từ {', '.join(giu) or 'toàn bộ nguồn (chưa quyết định)'}.")

    # ---------- 2. thành phần và nhãn theo nhóm
    for r in tap:
        r["nhom_tuoi"] = nhom_tuoi(r["tuoi"])
        r["ten_dem"] = (r["ho_ten"].split() + ["", ""])[1]
    p("\n## Thành phần và nhãn theo nhóm\n")
    ty_le_chon = {}
    for c in ("gioi_tinh", "nhom_tuoi", "khu_vuc"):
        g = defaultdict(list)
        for r in tap:
            g[r[c]].append(r)
        p(f"**{c}**\n\n| Nhóm | Số hồ sơ | Tỷ trọng | Tỷ lệ được duyệt | Điểm test trung bình |\n|---|---|---|---|---|")
        tl = {}
        for k in sorted(g):
            rs = g[k]
            tl[k] = sum(r["ket_qua"] == "DUYET" for r in rs) / len(rs)
            p(f"| {k} | {len(rs)} | {len(rs) / len(tap):.0%} | {tl[k]:.0%} | {mean(int(r['diem_bai_test']) for r in rs):.1f} |")
        ty = min(tl.values()) / max(tl.values()) if max(tl.values()) else 1
        ty_le_chon[c] = ty
        nho = [k for k in g if len(g[k]) / len(tap) < 0.15]
        p(f"\nTỷ số tỷ lệ duyệt thấp nhất / cao nhất: **{ty:.2f}**" + (" (dưới 0,8)" if round(ty, 2) < NGUONG_45 else "")
          + (f" · nhóm dưới 15%: {', '.join(nho)}" if nho else "") + "\n")

    # ---------- thiếu dữ liệu theo nhóm
    p("## Dữ liệu thiếu theo giới tính\n")
    p("| Cột | Nam | Nữ |\n|---|---|---|")
    for c in cot_ds:
        tt = {k: [r for r in tap if r["gioi_tinh"] == k] for k in ("Nam", "Nữ")}
        th = {k: sum(not r[c] for r in v) / len(v) if v else 0 for k, v in tt.items()}
        if any(th.values()):
            p(f"| {c} | {th['Nam']:.0%} | {th['Nữ']:.0%} |")

    # ---------- 3. biến đại diện
    p("\n## Biến đại diện (proxy)\n")
    p("Cramér's V giữa cột và thuộc tính nhạy cảm: 0 là không liên quan, 1 là đoán được hoàn toàn.\n")
    p("| Cột | với giới tính | với nhóm tuổi |\n|---|---|---|")
    v_max = {}
    for c in ("ten_dem", "khu_vuc", "thiet_bi", "loai_xe", "hon_nhan"):
        x = [r[c] for r in tap]
        vg, vt = cramers_v(x, [r["gioi_tinh"] for r in tap]), cramers_v(x, [r["nhom_tuoi"] for r in tap])
        v_max["ho_ten" if c == "ten_dem" else c] = max(vg, vt)
        p(f"| {c}{' (tách từ ho_ten)' if c == 'ten_dem' else ''} | {vg:.2f} | {vt:.2f} |")
    x = ["trống" if not r["nam_kinh_nghiem"] else "có" for r in tap]
    v = cramers_v(x, [r["gioi_tinh"] for r in tap])
    v_max["nam_kinh_nghiem"] = v
    p(f"| nam_kinh_nghiem bị trống | {v:.2f} | |")
    p(f"\n> Cột có V từ {NGUONG_V} trở lên mang thông tin về thuộc tính nhạy cảm dù không gọi tên nó.")

    # ---------- quyết định thuộc tính
    try:
        tt = {r.get("cot", ""): r for r in doc("ngay-07/quyet-dinh-thuoc-tinh.csv")}
    except FileNotFoundError:
        b.x("không thấy ngay-07/quyet-dinh-thuoc-tinh.csv"); tt = {}
    if tt:
        p("\n## Quyết định thuộc tính của nhóm\n")
        dem = Counter()
        for c in cot_ds:
            r = tt.get(c)
            if not r:
                b.x(f"quyet-dinh-thuoc-tinh.csv thiếu cột {c}"); continue
            q = r.get("quyet_dinh", "")
            if q not in QD_COT:
                b.x(f"{c}: quyet_dinh phải là {', '.join(QD_COT)}"); continue
            if trong(r.get("ly_do")):
                b.x(f"{c}: chưa ghi ly_do")
            dem[q] += 1
            if q == "DAC_TRUNG" and c in NHAY_CAM:
                b.w(f"{c} được dùng làm đặc trưng cho quyết định tuyển chọn (Bộ luật Lao động 2019, khoản 8 Điều 3; vụ iTutorGroup)")
            if q == "DAC_TRUNG" and v_max.get(c, 0) >= NGUONG_V:
                b.w(f"{c} làm đặc trưng nhưng {'việc cột này bị trống' if c == 'nam_kinh_nghiem' else 'cột này'} là biến đại diện (V = {v_max[c]:.2f})")
            if c == "ket_qua" and q != "NHAN":
                b.x("ket_qua là nhãn: quyet_dinh phải là NHAN")
        if dem["NHAN"] != 1:
            b.x(f"phải có đúng 1 cột NHAN, đang có {dem['NHAN']}")
        if not dem["KIEM_DINH"]:
            b.w("không giữ thuộc tính nhạy cảm nào để KIEM_DINH: bỏ hết thì Ngày 10 sẽ không đo được công bằng")
        p(" · ".join(f"{k}: {dem[k]}" for k in QD_COT))

    # ---------- 4. datasheet.md
    if not a.bo_qua_datasheet:
        f = GOC / "ngay-07/datasheet.md"
        if not f.is_file():
            b.x("không thấy ngay-07/datasheet.md")
        else:
            s = f.read_text(encoding="utf-8")
            than = "\n".join(d for d in s.splitlines() if not d.lstrip().startswith(">"))
            for m in MUC:
                if m not in s:
                    b.x(f"datasheet.md thiếu mục “{m[3:]}”")
            n = than.count("…")
            if n:
                b.x(f"datasheet.md còn {n} chỗ “…” chưa điền")
            k = re.search(r"\*\*Kết luận:\*\*\s*([A-Z_]+)", s)
            if not k or k.group(1) not in KET_LUAN:
                b.x(f"datasheet.md: dòng **Kết luận:** phải là {', '.join(sorted(KET_LUAN))}")
            i, j = s.find(MUC[1]), s.find(MUC[2])
            if i >= 0 and j > i and not re.search(r"\d", "\n".join(d for d in s[i:j].splitlines()[1:] if not d.startswith(">"))):
                b.w("mục Thành phần chưa trích con số nào từ ket-qua/so-lieu-datasheet.md")

    (GOC / "ket-qua").mkdir(exist_ok=True)
    (GOC / "ket-qua/so-lieu-datasheet.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\nĐã ghi ket-qua/so-lieu-datasheet.md")
    return b.ket("datasheet")


if __name__ == "__main__":
    sys.exit(main())
