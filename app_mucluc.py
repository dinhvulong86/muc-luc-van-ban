import streamlit as st
import pandas as pd
import io
import re
import json
import base64
import requests
import pytesseract
from PIL import Image, ImageOps

st.set_page_config(page_title="Tự động lập Mục lục văn bản", layout="wide")
st.title("📂 Hệ thống tự động đọc ảnh & tính Tờ số Mục lục văn bản")

GITHUB_REPO = "dinhvulong86/muc-luc-van-ban"
DATA_FILE = "du_lieu_muc_luc.json"
raw_token = st.secrets.get("GITHUB_TOKEN", "") if hasattr(st, "secrets") else ""
GITHUB_TOKEN = raw_token.strip() if raw_token else ""

def tinh_toan_to_so(df):
----df = df.copy()
----df["Số TT"] = range(1, len(df) + 1)
----df["Số tờ"] = pd.to_numeric(df["Số tờ"], errors="coerce").fillna(1).astype(int)
----df.loc[df["Số tờ"] < 1, "Số tờ"] = 1
----to_so_list = list()
----current_to = 1
----for i in range(len(df)):
--------if i < 3:
------------to_so_list.append(i + 1)
------------current_to = (i + 1) + int(df.iloc[i]["Số tờ"])
--------else:
------------to_so_list.append(current_to)
------------current_to += int(df.iloc[i]["Số tờ"])
----df["Tờ số"] = to_so_list
----return df

DEFAULT_DATA = list((
----{"Số TT": 1, "Số, ký hiệu văn bản": "000.00.10.H46-221215-0003/NHS-MC", "Ngày tháng văn bản": "15/12/2022", "Tác giả văn bản": "TTHCC - VP UBND Tỉnh QB", "Trích yếu nội dung văn bản": "Phiếu tiếp nhận hồ sơ", "Số tờ": 1, "Tờ số": 1, "Ghi chú": ""},
----{"Số TT": 2, "Số, ký hiệu văn bản": "000.00.10.H46-221215-0003/NHS-MC", "Ngày tháng văn bản": "15/12/2022", "Tác giả văn bản": "VP UBND Tỉnh QB", "Trích yếu nội dung văn bản": "Phiếu kiểm soát quá trình giải quyết hồ sơ", "Số tờ": 1, "Tờ số": 2, "Ghi chú": ""},
----{"Số TT": 3, "Số, ký hiệu văn bản": "", "Ngày tháng văn bản": "14/12/2022", "Tác giả văn bản": "UBND xã Duy Ninh", "Trích yếu nội dung văn bản": "Đơn xin giao đất", "Số tờ": 1, "Tờ số": 3, "Ghi chú": ""},
----{"Số TT": 4, "Số, ký hiệu văn bản": "989/QĐ-UBND", "Ngày tháng văn bản": "11/08/2021", "Tác giả văn bản": "UBND huyện Quảng Ninh", "Trích yếu nội dung văn bản": "QĐ giao nhiệm vụ chủ đầu tư dự án PTQĐ ở thôn Tả Phan, xã Duy Ninh", "Số tờ": 5, "Tờ số": 4, "Ghi chú": ""},
----{"Số TT": 5, "Số, ký hiệu văn bản": "805/TTr-STNMT", "Ngày tháng văn bản": "27/12/2022", "Tác giả văn bản": "Sở Tài nguyên và Môi trường", "Trích yếu nội dung văn bản": "Tờ trình chuyển MĐSDĐ và giao đất cho UBND xã Duy Ninh quản lý tại xã Duy Ninh, huyện Quảng Ninh", "Số tờ": 1, "Tờ số": 9, "Ghi chú": ""},
----{"Số TT": 6, "Số, ký hiệu văn bản": "187/TTr-UBND", "Ngày tháng văn bản": "14/12/2022", "Tác giả văn bản": "UBND xã Duy Ninh", "Trích yếu nội dung văn bản": "Tờ trình chuyển MĐSDĐ và giao đất thực hiện dự án Phát triển quỹ đất ở thôn Tả Phan, xã Duy Ninh, huyện Quảng Ninh", "Số tờ": 1, "Tờ số": 10, "Ghi chú": ""},
----{"Số TT": 7, "Số, ký hiệu văn bản": "07/PA-UBND", "Ngày tháng văn bản": "14/12/2022", "Tác giả văn bản": "UBND xã Duy Ninh", "Trích yếu nội dung văn bản": "Phương án", "Số tờ": 1, "Tờ số": 11, "Ghi chú": ""},
----{"Số TT": 8, "Số, ký hiệu văn bản": "", "Ngày tháng văn bản": "11/10/2021", "Tác giả văn bản": "Công ty TNHH Đo đạc & TVXD Hòa Bình", "Trích yếu nội dung văn bản": "Thống kê kết quả đo đạc", "Số tờ": 1, "Tờ số": 12, "Ghi chú": ""},
----{"Số TT": 9, "Số, ký hiệu văn bản": "", "Ngày tháng văn bản": "13/09/2021", "Tác giả văn bản": "Công ty TNHH Đo đạc & TVXD Hòa Bình", "Trích yếu nội dung văn bản": "Sơ đồ phân lô chi tiết", "Số tờ": 1, "Tờ số": 13, "Ghi chú": ""},
----{"Số TT": 10, "Số, ký hiệu văn bản": "24/BC-UBND", "Ngày tháng văn bản": "19/09/2022", "Tác giả văn bản": "UBND xã Duy Ninh", "Trích yếu nội dung văn bản": "Báo cáo sử dụng nguồn vốn và thời gian thực hiện dự án Phát triển quỹ đất ở thôn Tả Phan, xã Duy Ninh, huyện Quảng Ninh", "Số tờ": 1, "Tờ số": 14, "Ghi chú": ""},
----{"Số TT": 11, "Số, ký hiệu văn bản": "901/QĐ-UBND", "Ngày tháng văn bản": "25/08/2022", "Tác giả văn bản": "UBND huyện Quảng Ninh", "Trích yếu nội dung văn bản": "QĐ cấp kinh phí chi trả các khoản phục vụ bồi thường, hỗ trợ GPMB thực hiện các dự án đấu giá QSD đất tại xã Duy Ninh", "Số tờ": 2, "Tờ số": 15, "Ghi chú": "Bản sao"},
----{"Số TT": 12, "Số, ký hiệu văn bản": "901/QĐ-UBND", "Ngày tháng văn bản": "10/01/2022", "Tác giả văn bản": "UBND xã Duy Ninh", "Trích yếu nội dung văn bản": "QĐ phân bổ nguồn vốn chi đầu tư công năm 2022", "Số tờ": 1, "Tờ số": 17, "Ghi chú": "Bản sao"},
----{"Số TT": 13, "Số, ký hiệu văn bản": "", "Ngày tháng văn bản": "30/11/2022", "Tác giả văn bản": "", "Trích yếu nội dung văn bản": "Giấy rút ngân sách NN", "Số tờ": 1, "Tờ số": 18, "Ghi chú": ""},
----{"Số TT": 14, "Số, ký hiệu văn bản": "4330/TB-STC", "Ngày tháng văn bản": "22/11/2022", "Tác giả văn bản": "Sở Tài chính", "Trích yếu nội dung văn bản": "Thông báo số tiền bảo vệ, phát triển đất trồng lúa", "Số tờ": 1, "Tờ số": 19, "Ghi chú": ""},
----{"Số TT": 15, "Số, ký hiệu văn bản": "2413/STNMT-QLĐĐ", "Ngày tháng văn bản": "23/09/2022", "Tác giả văn bản": "Sở Tài nguyên và Môi trường", "Trích yếu nội dung văn bản": "V/v xác nhận diện tích đất chuyên trồng lúa nước phải nộp tiền bảo vệ phát triển đất trồng lúa đối với Dự án Phát triển quỹ đất ở tại thôn Tả Phan, xã Duy Ninh", "Số tờ": 1, "Tờ số": 20, "Ghi chú": ""},
----{"Số TT": 16, "Số, ký hiệu văn bản": "123/BC-BQLDA", "Ngày tháng văn bản": "09/09/2022", "Tác giả văn bản": "Ban QLDA ĐTXD & PTQĐ huyện Quảng Ninh", "Trích yếu nội dung văn bản": "Báo cáo về việc đã hoàn thành công tác bồi thường, hỗ trợ do GPMB thực hiện dự án Phát triển quỹ đất ở tại thôn Tả Phan, xã Duy Ninh, huyện Quảng Ninh", "Số tờ": 1, "Tờ số": 21, "Ghi chú": "Bản sao"},
----{"Số TT": 17, "Số, ký hiệu văn bản": "01/BCK-UBND", "Ngày tháng văn bản": "09/09/2022", "Tác giả văn bản": "UBND xã Duy Ninh", "Trích yếu nội dung văn bản": "Bản cam kết xác nhận hiện trạng sử dụng các thửa đất do UBND xã quản lý để thực hiện dự án: Phát triển quỹ đất ở tại thôn Tả Phan, xã Duy Ninh, huyện Quảng Ninh", "Số tờ": 1, "Tờ số": 22, "Ghi chú": ""},
----{"Số TT": 18, "Số, ký hiệu văn bản": "783/QĐ-UBND", "Ngày tháng văn bản": "29/07/2022", "Tác giả văn bản": "UBND huyện Quảng Ninh", "Trích yếu nội dung văn bản": "Quyết định về việc thu hồi đất do GPMB thực hiện dự án Phát triển quỹ đất ở tại thôn Tả Phan, xã Duy Ninh, huyện Quảng Ninh", "Số tờ": 1, "Tờ số": 23, "Ghi chú": "Bản sao"}
))

def tai_du_lieu_tu_github():
----if not GITHUB_TOKEN:
--------return pd.DataFrame(DEFAULT_DATA)
----url = f"https://github.com{GITHUB_REPO}/contents/{DATA_FILE}"
----headers = {"Authorization": f"token {GITHUB_TOKEN}", "Accept": "application/vnd.github.v3+json"}
----try:
--------resp = requests.get(url, headers=headers, timeout=10)
--------if resp.status_code == 200:
------------content = base64.b64decode(resp.json().get("content", "")).decode("utf-8")
------------return pd.DataFrame(json.loads(content))
----except Exception:
--------pass
----return pd.DataFrame(DEFAULT_DATA)

def luu_du_lieu_len_github(df):
----if not GITHUB_TOKEN:
--------return False, "Chưa có Token"
----url = f"https://github.com{GITHUB_REPO}/contents/{DATA_FILE}"
----headers = {"Authorization": f"token {GITHUB_TOKEN}", "Accept": "application/vnd.github.v3+json"}
----try:
--------sha = None
--------resp_get = requests.get(url, headers=headers, timeout=10)
--------if resp_get.status_code == 200:
------------sha = resp_get.json().get("sha")
--------json_str = df.fillna("").to_json(orient="records", force_ascii=False, indent=2)
--------b64_content = base64.b64encode(json_str.encode("utf-8")).decode("utf-8")
--------payload = {"message": "Cap nhat du lieu muc luc", "content": b64_content}
--------if sha:
------------payload["sha"] = sha
--------resp_put = requests.put(url, headers=headers, json=payload, timeout=15)
--------if resp_put.status_code in (200, 201):
------------return True, "Đã lưu thành công"
--------return False, f"Mã lỗi GitHub: {resp_put.status_code}"
----except Exception as e:
--------return False, str(e)

def phan_tich_van_ban(full_text):
----lines = list((line.strip() for line in full_text.splitlines() if line.strip()))
----so_ky_hieu = ""
----m_so = re.search(r"(\d{1,5}\s*/\s*[A-ZĐÂĂÊÔƠƯa-zđâăêôơư\-]+)", full_text)
----if m_so:
--------so_ky_hieu = m_so.group(1).replace(" ", "")
----ngay_thang = ""
----m_ngay = re.search(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})", full_text, re.IGNORECASE)
----if m_ngay:
--------ngay_thang = f"{m_ngay.group(1).zfill(2)}/{m_ngay.group(2).zfill(2)}/{m_ngay.group(3)}"
----tac_gia = ""
----for line in lines[:12]:
--------u = line.upper()
--------if "CỘNG HÒA" in u or "ĐỘC LẬP" in u or "TỈNH QUẢNG BÌNH" in u or "TỈNH QUẢNG TRỊ" in u:
------------continue
--------if any(k in u for k in ("UBND", "ỦY BAN NHÂN DÂN", "SỞ ", "BAN ", "PHÒNG ", "CÔNG TY")):
------------tac_gia = line
------------break
----trich_yeu = ""
----for idx, line in enumerate(lines):
--------u = line.upper()
--------if any(u.startswith(k) for k in ("QUYẾT ĐỊNH", "TỜ TRÌNH", "BÁO CÁO", "THÔNG BÁO", "BẢN CAM KẾT", "PHƯƠNG ÁN", "V/V", "VỀ VIỆC")):
------------trich_yeu = " ".join(lines[idx:idx+3])
------------break
----if not trich_yeu and len(lines) > 3:
--------trich_yeu = " ".join(lines[3:7])
----ghi_chu = "Bản sao" if "BẢN SAO" in full_text.upper() else ""
----return so_ky_hieu, ngay_thang, tac_gia, trich_yeu, ghi_chu

if "df" not in st.session_state:
----st.session_state.df = tinh_toan_to_so(tai_du_lieu_tu_github())

with st.sidebar:
----st.header("📥 Quản lý dữ liệu")
----if GITHUB_TOKEN:
--------st.success("🟢 Đã bật tự động lưu (F5 không mất dữ liệu)")
----else:
--------st.warning("🟡 Chưa gắn GITHUB_TOKEN trong Secrets")
----uploaded_excel = st.file_uploader("Tải lên file mục lục Excel/CSV có sẵn:", type=("xlsx", "csv"))
----if uploaded_excel is not None:
--------if uploaded_excel.name.endswith(".csv"):
------------loaded_df = pd.read_csv(uploaded_excel)
--------else:
------------# Tự động kiểm tra xem file Excel có dòng tiêu đề 'MỤC LỤC VĂN BẢN' ở trên cùng không
------------temp_df = pd.read_excel(uploaded_excel)
------------if "Số TT" not in temp_df.columns:
----------------loaded_df = pd.read_excel(uploaded_excel, skiprows=2)
------------else:
----------------loaded_df = temp_df
--------if "Số tờ" not in loaded_df.columns:
------------loaded_df["Số tờ"] = 1
--------st.session_state.df = tinh_toan_to_so(loaded_df)
--------st.success("Đã nạp lại toàn bộ dữ liệu từ file Excel!")
st.subheader("1. Tải ảnh chụp văn bản lên")
rotate_opt = st.selectbox("Hướng xoay ảnh trước khi đọc (nếu ảnh bị nằm ngang):", options=("Giữ nguyên", "Xoay trái 90 độ", "Xoay phải 90 độ"))
uploaded_images = st.file_uploader("Chọn ảnh văn bản (JPG, PNG):", type=("jpg", "jpeg", "png"), accept_multiple_files=True)
if st.button("🚀 Đọc chữ từ ảnh và điền vào bảng", type="primary"):
----if not uploaded_images:
--------st.warning("Vui lòng chọn ít nhất 1 ảnh văn bản.")
----else:
--------progress_bar = st.progress(0)
--------new_rows = list()
--------for idx, img_file in enumerate(uploaded_images):
------------with st.spinner(f"Đang quét chữ ảnh {idx + 1}/{len(uploaded_images)}: {img_file.name}..."):
----------------image = ImageOps.exif_transpose(Image.open(img_file)).convert("L")
----------------if rotate_opt == "Xoay trái 90 độ":
--------------------image = image.rotate(90, expand=True)
----------------elif rotate_opt == "Xoay phải 90 độ":
--------------------image = image.rotate(-90, expand=True)
----------------max_w = 1600
----------------if image.width > max_w:
--------------------ratio = max_w / float(image.width)
--------------------image = image.resize((max_w, int(float(image.height) * ratio)), Image.Resampling.LANCZOS)
----------------full_text = pytesseract.image_to_string(image, lang="vie")
----------------so_kh, ngay_th, tac_gia, trich_yeu, ghi_chu = phan_tich_van_ban(full_text)
----------------new_rows.append({"Số TT": 0, "Số, ký hiệu văn bản": so_kh, "Ngày tháng văn bản": ngay_th, "Tác giả văn bản": tac_gia, "Trích yếu nội dung văn bản": trich_yeu, "Số tờ": 1, "Tờ số": 0, "Ghi chú": ghi_chu})
------------progress_bar.progress((idx + 1) / len(uploaded_images))
--------if new_rows:
------------frames = list((st.session_state.df, pd.DataFrame(new_rows)))
------------st.session_state.df = tinh_toan_to_so(pd.concat(frames, ignore_index=True))
------------ok, msg = luu_du_lieu_len_github(st.session_state.df)
------------if ok:
----------------st.success(f"Đã đọc xong {len(new_rows)} văn bản và lưu đồng bộ lên GitHub!")
------------else:
----------------st.warning(f"Đã điền vào bảng nhưng chưa lưu được lên GitHub ({msg}).")
st.subheader("2. Bảng Mục lục (Sửa trực tiếp trên bảng - Tự động lưu)")
edited_df = st.data_editor(
----st.session_state.df,
----num_rows="dynamic",
----use_container_width=True,
----height=520,
----disabled=list(("Số TT", "Tờ số")),
----column_config={
--------"Số tờ": st.column_config.NumberColumn("Số tờ (Nhập độ dày)", min_value=1, max_value=500, step=1),
--------"Tờ số": st.column_config.NumberColumn("Tờ số (Tự cộng)")
----}
)
recalculated_df = tinh_toan_to_so(edited_df)
if not recalculated_df.equals(st.session_state.df):
----st.session_state.df = recalculated_df
----luu_du_lieu_len_github(st.session_state.df)
----st.rerun()
cols_to_export = list(("Số TT", "Số, ký hiệu văn bản", "Ngày tháng văn bản", "Tác giả văn bản", "Trích yếu nội dung văn bản", "Tờ số", "Ghi chú"))
export_df = st.session_state.df.loc[:, cols_to_export]
buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
----export_df.to_excel(writer, sheet_name="MucLuc", index=False, startrow=2)
----workbook = writer.book
----worksheet = writer.sheets["MucLuc"]
----title_fmt = workbook.add_format({"bold": True, "font_size": 14, "font_name": "Times New Roman", "align": "center", "valign": "vcenter"})
----header_fmt = workbook.add_format({"bold": True, "font_size": 11, "font_name": "Times New Roman", "align": "center", "valign": "vcenter", "text_wrap": True, "border": 1})
----cell_center = workbook.add_format({"font_size": 11, "font_name": "Times New Roman", "align": "center", "valign": "vcenter", "text_wrap": True, "border": 1})
----cell_left = workbook.add_format({"font_size": 11, "font_name": "Times New Roman", "align": "left", "valign": "vcenter", "text_wrap": True, "border": 1})
----worksheet.merge_range("A1:G1", "MỤC LỤC VĂN BẢN", title_fmt)
----worksheet.set_row(0, 28)
----worksheet.set_row(2, 32)
----for col_num, value in enumerate(export_df.columns.values):
--------worksheet.write(2, col_num, value, header_fmt)
----center_cols = set((0, 2, 5, 6))
----for row_num, row_data in enumerate(export_df.values):
--------for col_num, cell_value in enumerate(row_data):
------------fmt = cell_center if col_num in center_cols else cell_left
------------worksheet.write(row_num + 3, col_num, cell_value, fmt)
----col_widths = list((8, 26, 15, 28, 52, 10, 14))
----for i, width in enumerate(col_widths):
--------worksheet.set_column(i, i, width)
st.download_button(
----label="📥 Tải xuống file Excel chuẩn mẫu (.xlsx)",
----data=buffer.getvalue(),
----file_name="Muc_Luc_Van_Ban_Duy_Ninh.xlsx",
----mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)
