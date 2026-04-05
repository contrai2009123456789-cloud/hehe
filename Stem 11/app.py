import os
import cv2
import markdown
import google.generativeai as genai
import numpy as np
import PIL.Image
import urllib.parse
import base64
from flask import Flask, request, render_template, flash, send_from_directory, jsonify, session, redirect, url_for
from werkzeug.utils import secure_filename
from datetime import datetime

def get_key():
    # Ưu tiên lấy API_KEY từ môi trường (Render settings - An toàn nhất)
    env_key = os.environ.get("GEMINI_API_KEY")
    if env_key:
        return env_key
    
    # Fallback key được làm rối (Obfuscated) để chống kẻ gian đọc trực tiếp
    # Đây là chuỗi đã được mã hóa Base64 và đảo ngược để bảo mật hơn
    obf = "OHVFaGdtR2ZucWZTYi1LYWJ4QVVPT1FPRF9jZVBqaXFDeVNheklB"
    try:
        decoded = base64.b64decode(obf).decode()
        return decoded[::-1] # Đảo ngược lại để lấy key gốc
    except:
        return ""

API_KEY = get_key()

app = Flask(__name__)
# Ưu tiên lấy Secret Key từ môi trường Render
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "quanganhdeptrai_fallback_secret")


# cau hinh upload
app.config['thumuctailen'] = 'uploads'
app.config['dinhdangchophep'] = {'png', 'jpg', 'jpeg', 'gif'}
app.config['toidafile'] = 16 * 1024 * 1024  # 16MB
os.makedirs(app.config['thumuctailen'], exist_ok=True)

#thog tin chat 
thongtin_chat = {
    'Nitrogen (N)': {
        'trieu_chung': 'Cây bị còi cọc, chóp lá hóa vàng',
        'goi_y_bosung': 'Bổ sung phân đạm (ure, ammonium sulfate)'
    },
    'Phosphorus (P)': {
        'trieu_chung': 'Lá nhỏ, màu lục đậm; thân, rễ kém phát triển',
        'goi_y_bosung': 'Bổ sung phân lân (super lân, lân nung chảy)'
    },
    'Potassium (K)': {
        'trieu_chung': 'Lá màu vàng nhạt, mép lá màu đỏ',
        'goi_y_bosung': 'Bổ sung phân kali (KCl, K2SO4)'
    },
    'Magnesium (Mg)': {
        'trieu_chung': 'Lá màu vàng; mép phiến lá màu cam, đỏ',
        'goi_y_bosung': 'Bổ sung MgSO4 hoặc vôi dolomite'
    },
    'Iron (Fe)': {
        'trieu_chung': 'Gân lá xanh, phiến lá vàng',
        'goi_y_bosung': 'Bổ sung chelate sắt hoặc FeSO4'
    },
    'Manganese (Mn)': {
        'trieu_chung': 'Lá có vết lớn đốm hoại tử dọc theo gân lá',
        'goi_y_bosung': 'Bổ sung MnSO4'
    },
    'Boron (B)': {
        'trieu_chung': 'Vết đốm đen ở lá non và đỉnh sinh trưởng',
        'goi_y_bosung': 'Bổ sung Borax hoặc axit boric'
    },
    'Zinc (Zn)': {
        'trieu_chung': 'Lá có vết hoại tử',
        'goi_y_bosung': 'Bổ sung ZnSO4'
    },
    'Copper (Cu)': {
        'trieu_chung': 'Lá non màu lục đậm',
        'goi_y_bosung': 'Bổ sung CuSO4'
    },
    'Molybdenum (Mo)': {
        'trieu_chung': 'Cây còi cọc, lá màu lục nhạt',
        'goi_y_bosung': 'Bổ sung ammonium molybdate'
    },
    'Sulfur (S)': {
        'trieu_chung': 'Lá hóa vàng, rễ kém phát triển',
        'goi_y_bosung': 'Bổ sung phân chứa lưu huỳnh'
    },
    'Calcium (Ca)': {
        'trieu_chung': 'Lá nhỏ, mềm; chồi đỉnh bị chết',
        'goi_y_bosung': 'Bổ sung vôi hoặc Ca(NO3)2'
    },
    'Chlorine (Cl)': {
        'trieu_chung': 'Lá nhỏ và hóa vàng',
        'goi_y_bosung': 'Bổ sung phân có clo (KCl)'
    }
}

# du lieu phan tich cho triu chung
trieuchung_to_chat = {
    'Cây còi cọc, chóp lá vàng': ['Nitrogen (N)'],
    'Lá nhỏ, màu lục đậm': ['Phosphorus (P)'],
    'Thân, rễ kém phát triển': ['Phosphorus (P)', 'Sulfur (S)'],
    'Lá màu vàng nhạt, mép lá đỏ': ['Potassium (K)'],
    'Lá vàng, mép lá cam/đỏ': ['Magnesium (Mg)'],
    'Gân lá xanh, phiến lá vàng': ['Iron (Fe)'],
    'Lá nhỏ và vàng': ['Chlorine (Cl)'],
    'Đốm hoại tử dọc gân lá': ['Manganese (Mn)'],
    'Lá non màu lục đậm': ['Copper (Cu)'],
    'Đốm hoại tử trên lá': ['Zinc (Zn)'],
    'Cây còi cọc, lá lục nhạt': ['Molybdenum (Mo)'],
    'Đốm đen ở lá non, chồi chết': ['Boron (B)'],
    'Lá vàng, rễ kém': ['Sulfur (S)'],
    'Lá nhỏ mềm, chồi đỉnh chết': ['Calcium (Ca)']
}

# du lieu benh o than 
thongtin_benh_than = {
    'Héo rũ / Héo xanh (Vi khuẩn)': {
        'trieu_chung': 'Thân héo nhanh nhưng lá vẫn xanh; cắt thân thấy dịch nhầy trắng, mạch thối nâu.',
        'cach_khac_phuc': 'Tiêu hủy cây bệnh, rắc vôi; Dùng thuốc kháng sinh (Kasugamycin).',
        'loi_khuyen': 'Tránh làm tổn thương rễ khi chăm sóc.',
        'cay_thuong_gap': 'Cà chua, khoai tây, ớt, chuối, thuốc lá.'
    },
    'Thối thân / Thối gốc (Nấm)': {
        'trieu_chung': 'Thân gần gốc bị thối đen, vỏ bong tróc, cây dễ ngã.',
        'cach_khac_phuc': 'Thoát nước tốt; Dùng thuốc (Metalaxyl, Mancozeb).',
        'loi_khuyen': 'Trồng trên mô cao để giữ khô gốc.',
        'cay_thuong_gap': 'Sầu riêng, cam, dưa hấu, rau màu.'
    },
    'Xì mủ / Loét thân (Nấm, vi khuẩn)': {
        'trieu_chung': 'Vết loét chảy nhựa vàng/nâu, vỏ xù xì.',
        'cach_khac_phuc': 'Cạo sạch vết bệnh; Bôi thuốc gốc đồng hoặc vôi.',
        'loi_khuyen': 'Quét vôi định kỳ để ngăn côn trùng.',
        'cay_thuong_gap': 'Xoài, mít, sầu riêng, cam, cao su.'
    },
    'Bệnh virus (Khảm)': {
        'trieu_chung': 'Thân còi cọc, lùn, biến dạng.',
        'cach_khac_phuc': 'Nhổ bỏ cây bệnh; Diệt côn trùng (rầy, rệp).',
        'loi_khuyen': 'Khử trùng dụng cụ cắt tỉa.',
        'cay_thuong_gap': 'Đu đủ, sắn, cà chua, dưa leo.'
    },
    'Nấm hồng': {
        'trieu_chung': 'Lớp nấm màu hồng bám thân, vỏ thối khô.',
        'cach_khac_phuc': 'Cắt bỏ cành bệnh; Phun thuốc (gốc đồng, Validamycin).',
        'loi_khuyen': 'Tỉa cành cho thông thoáng, nhất là mùa mưa.',
        'cay_thuong_gap': 'Cà phê, cao su, mít, hoa hồng.'
    },
    'Thối đen thân (Nấm)': {
        'trieu_chung': 'Vệt đen trong thân, cây héo và chết nhanh.',
        'cach_khac_phuc': 'Tiêu hủy cây nặng; Tiêm thuốc nếu nhẹ.',
        'loi_khuyen': 'Diệt sâu đục thân để ngăn bệnh.',
        'cay_thuong_gap': 'Keo, bạch đàn, sầu riêng.'
    },
    'Thiếu Nitơ (N)': {
        'trieu_chung': 'Thân nhỏ, yếu, vàng nhạt.',
        'cach_khac_phuc': 'Bón phân đạm (Ure).',
        'loi_khuyen': 'Thiếu -> yếu, thừa -> dễ bệnh.',
        'cay_thuong_gap': 'Lúa, ngô, rau.'
    },
    'Thiếu Phốt pho (P)': {
        'trieu_chung': 'Cây chậm lớn, thân xanh đậm hoặc tím.',
        'cach_khac_phuc': 'Bón phân lân, điều chỉnh pH đất.',
        'loi_khuyen': 'Đất chua dễ thiếu lân.',
        'cay_thuong_gap': 'Lúa, đậu, cây ăn trái.'
    },
    'Thiếu Kali (K)': {
        'trieu_chung': 'Thân mềm, dễ đổ, chịu hạn kém.',
        'cach_khac_phuc': 'Bón kali hoặc tro bếp.',
        'loi_khuyen': 'Kali giúp thân cứng chắc.',
        'cay_thuong_gap': 'Chuối, mía, khoai, lúa.'
    },
    'Thiếu vi lượng (Zn, Bo,...)': {
        'trieu_chung': 'Nứt thân (Bo), Đốt ngắn (Zn), Vỏ nhạt màu.',
        'cach_khac_phuc': 'Phun phân vi lượng (TE).',
        'loi_khuyen': 'Bón hữu cơ để bổ sung tự nhiên.',
        'cay_thuong_gap': 'Cây có múi, cà phê, tiêu.'
    },
    'Thừa đạm': {
        'trieu_chung': 'Thân mọng nước, phát triển nhanh, dễ gãy.',
        'cach_khac_phuc': 'Ngừng bón đạm, bổ sung kali và lân.',
        'loi_khuyen': 'Cây dễ bị vi khuẩn tấn công.',
        'cay_thuong_gap': 'Lúa, rau, hoa.'
    },
    'Thiếu Magie (Mg)': {
        'trieu_chung': 'Thân yếu, nhạt màu, kém phát triển.',
        'cach_khac_phuc': 'Bón MgSO4 hoặc Dolomite.',
        'loi_khuyen': 'Đất chua làm thiếu Mg.',
        'cay_thuong_gap': 'Cà phê, chè, cây ăn trái.'
    }
}

trieuchung_than_to_benh = {
    'Thân héo nhanh nhưng lá vẫn xanh': ['Héo rũ / Héo xanh (Vi khuẩn)'],
    'Cắt thân thấy dịch nhầy trắng, mạch thối nâu': ['Héo rũ / Héo xanh (Vi khuẩn)'],
    'Thân gần gốc bị thối đen, vỏ bong tróc, cây dễ ngã': ['Thối thân / Thối gốc (Nấm)'],
    'Vết loét chảy nhựa vàng/nâu, vỏ xù xì': ['Xì mủ / Loét thân (Nấm, vi khuẩn)'],
    'Thân còi cọc, lùn, biến dạng': ['Bệnh virus (Khảm)'],
    'Lớp nấm màu hồng bám thân, vỏ thối khô': ['Nấm hồng'],
    'Vệt đen trong thân, cây héo và chết nhanh': ['Thối đen thân (Nấm)'],
    'Thân nhỏ, yếu, vàng nhạt (Than)': ['Thiếu Nitơ (N)'],
    'Thân xanh đậm hoặc tím (Than)': ['Thiếu Phốt pho (P)'],
    'Thân mềm, dễ đổ, chịu hạn kém': ['Thiếu Kali (K)'],
    'Nứt thân (Bo)': ['Thiếu vi lượng (Zn, Bo,...)'],
    'Đốt ngắn (Zn)': ['Thiếu vi lượng (Zn, Bo,...)'],
    'Thân mọng nước, phát triển nhanh, dễ gãy': ['Thừa đạm'],
    'Thân yếu, nhạt màu, kém phát triển (Mg)': ['Thiếu Magie (Mg)']
}

# phan tich anh 
DANH_SACH_CHAT = [
    'Nitrogen (N)', 'Phosphorus (P)', 'Potassium (K)', 'Magnesium (Mg)',
    'Iron (Fe)', 'Manganese (Mn)', 'Boron (B)', 'Zinc (Zn)',
    'Copper (Cu)', 'Molybdenum (Mo)', 'Sulfur (S)', 'Calcium (Ca)', 'Chlorine (Cl)'
]

def kiemtra_dinhdang(ten_file):
    return '.' in ten_file and ten_file.rsplit('.', 1)[1].lower() in app.config['dinhdangchophep']

def phan_tich_la_opencv(duongdan_anh):
    """
    Phan tich la bang OpenCV.
    Tra ve dict:
      - 'la_hop_le': bool - co tim thay la khong
      - 'la_khoe': bool
      - 'chat': list ten chat goi y
      - 'chi_so': dict cac ti le mau
    """
    anh = cv2.imread(duongdan_anh)
    if anh is None:
        return None

    anh_resize = cv2.resize(anh, (500, 500))
    anh_lammin = cv2.GaussianBlur(anh_resize, (5, 5), 0)
    hsv = cv2.cvtColor(anh_lammin, cv2.COLOR_BGR2HSV)

    nguong_duoi = np.array([5, 30, 30])
    nguong_tren = np.array([100, 255, 255])
    matna_la = cv2.inRange(hsv, nguong_duoi, nguong_tren)
    kernel = np.ones((5, 5), np.uint8)
    matna_la = cv2.morphologyEx(matna_la, cv2.MORPH_CLOSE, kernel)
    dientich_la = cv2.countNonZero(matna_la)

    if dientich_la < 10000:
        return {'la_hop_le': False, 'la_khoe': False, 'chat': [], 'chi_so': {}}

    matna_vang = cv2.inRange(hsv, (15, 60, 60), (35, 255, 255))
    tile_vang = cv2.countNonZero(cv2.bitwise_and(matna_vang, matna_la)) / dientich_la

    matna_nau = cv2.inRange(hsv, (0, 40, 40), (18, 255, 180))
    tile_nau = cv2.countNonZero(cv2.bitwise_and(matna_nau, matna_la)) / dientich_la

    matna_xanhdam = cv2.inRange(hsv, (40, 160, 20), (90, 255, 120))
    tile_xanhdam = cv2.countNonZero(cv2.bitwise_and(matna_xanhdam, matna_la)) / dientich_la

    anh_xam = cv2.cvtColor(anh_resize, cv2.COLOR_BGR2GRAY)
    canh = cv2.Canny(anh_xam, 100, 200)
    matdo_ganla = cv2.countNonZero(cv2.bitwise_and(canh, matna_la)) / dientich_la

    chi_so = {
        'tile_vang': round(tile_vang * 100, 1),
        'tile_nau': round(tile_nau * 100, 1),
        'tile_xanhdam': round(tile_xanhdam * 100, 1),
        'matdo_ganla': round(matdo_ganla * 100, 1)
    }

    la_khoe = tile_vang < 0.1 and tile_nau < 0.05 and tile_xanhdam < 0.1
    if la_khoe:
        return {'la_hop_le': True, 'la_khoe': True, 'chat': ['Lá khỏe mạnh'], 'chi_so': chi_so}

    goi_y = []
    if tile_nau > 0.1:      goi_y.append('Potassium (K)')
    if tile_vang > 0.15:
        if matdo_ganla > 0.06:
            goi_y.extend(['Magnesium (Mg)', 'Iron (Fe)'])
        else:
            goi_y.append('Nitrogen (N)')
    if tile_xanhdam > 0.15:  goi_y.append('Phosphorus (P)')

    return {
        'la_hop_le': True,
        'la_khoe': False,
        'chat': list(dict.fromkeys(goi_y)),
        'chi_so': chi_so
    }


def phan_tich_bang_gemini(duongdan_anh, opencv_data):
    """
    Phan tich la bang Gemini Vision AI.
    Nhan opencv_data (dict chi so) lam tham khao trong prompt.
    Gemini tu quyet dinh ket qua cuoi cung.
    Tra ve list ten chat, hoac None neu loi.
    """
    try:
        genai.configure(api_key=API_KEY)
        model = genai.GenerativeModel(model_name="gemini-2.0-flash-lite")
        anh_pil = PIL.Image.open(duongdan_anh)

        chi_so = opencv_data.get('chi_so', {})
        if opencv_data.get('la_khoe'):
            mo_ta_opencv = "Lá khỏe mạnh (tất cả chỉ số màu sắc trong ngưỡng bình thường)"
        elif opencv_data.get('chat'):
            mo_ta_opencv = f"Gợi ý thiếu: {', '.join(opencv_data['chat'])}"
        else:
            mo_ta_opencv = "Không xác định được"

        prompt = f"""Bạn là chuyên gia nông nghiệp phân tích bệnh cây qua hình ảnh.

Hệ thống phân tích màu sắc (OpenCV) đo được các chỉ số sau:
- Tỉ lệ vùng vàng: {chi_so.get('tile_vang', 0)}%
- Tỉ lệ vùng nâu: {chi_so.get('tile_nau', 0)}%
- Tỉ lệ vùng xanh đậm: {chi_so.get('tile_xanhdam', 0)}%
- Mật độ gân lá: {chi_so.get('matdo_ganla', 0)}%
Dự đoán sơ bộ của OpenCV: {mo_ta_opencv}

Hãy xem xét các chỉ số trên như một tài liệu tham khảo, sau đó tự quan sát hình ảnh lá cây và đưa ra kết luận cuối cùng.
Lưu ý: OpenCV chỉ đo màu thô nên có thể sai (ví dụ nhầm cây xanh đậm khỏe với thiếu đạm). Hãy ưu tiên những gì bạn thấy trực tiếp trong ảnh.

Chỉ liệt kê tên chất theo đúng danh sách sau (dùng đúng tên):
Nitrogen (N), Phosphorus (P), Potassium (K), Magnesium (Mg), Iron (Fe), Manganese (Mn), Boron (B), Zinc (Zn), Copper (Cu), Molybdenum (Mo), Sulfur (S), Calcium (Ca), Chlorine (Cl)

Quy tắc trả lời:
- Nếu lá khỏe mạnh → chỉ trả về: Lá khỏe mạnh
- Nếu không xác định được → chỉ trả về: Không xác định
- Nếu phát hiện thiếu chất → liệt kê tên chất, mỗi tên một dòng, không giải thích thêm."""

        response = model.generate_content([prompt, anh_pil])
        van_ban = response.text.strip()
        print(f"[Gemini] Kết quả thô: {van_ban}")

        if "Lá khỏe mạnh" in van_ban:
            return ["Lá khỏe mạnh"]
        if "Không xác định" in van_ban:
            return ["Không xác định"]

        ket_qua = []
        for dong in van_ban.split('\n'):
            dong = dong.strip().strip('-•*').strip()
            for chat in DANH_SACH_CHAT:
                if chat.lower() in dong.lower() and chat not in ket_qua:
                    ket_qua.append(chat)
                    break
        return ket_qua if ket_qua else ["Không xác định"]

    except Exception as e:
        print(f"[Gemini] Lỗi khi phân tích: {e}")
        return None



# trang chu 
@app.route('/')
def trang_chu():
    return render_template('modau.html')
# huong dan
@app.route("/huong-dan")
def huong_dan():
    return redirect(url_for('trang_chu') + '#huongdan')
#loinoidau
@app.route("/loinoidau")
def loinoidau():
    return redirect(url_for('trang_chu') + '#loinoidau')
# trang phan tich anh
@app.route('/phan-tich-anh', methods=['GET', 'POST'])
def trang_chinh_anh():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('Lỗi: Không tìm thấy tệp tin.')
            return render_template('web.html')

        tep = request.files['file']
        if tep.filename == '':
            flash('Lỗi: Bạn chưa chọn ảnh.')
            return render_template('web.html')

        if tep and kiemtra_dinhdang(tep.filename):
            ten_file = secure_filename(tep.filename)
            duongdan = os.path.join(app.config['thumuctailen'], ten_file)
            tep.save(duongdan)

            # Bước 1: OpenCV đo chỉ số màu sắc thô
            print("[OpenCV] Bắt đầu phân tích...")
            opencv_data = phan_tich_la_opencv(duongdan)
            print(f"[OpenCV] Dữ liệu: {opencv_data}")

            if opencv_data is None or not opencv_data.get('la_hop_le', True):
                flash('Lỗi: Ảnh không rõ nét hoặc không tìm thấy lá trong ảnh.')
                return render_template('web.html')

            # Bước 2: Gemini xem ảnh + nhận thông tin OpenCV → đưa ra kết luận cuối
            print("[Gemini] Bắt đầu phân tích (có tham khảo OpenCV)...")
            ket_qua_gemini = phan_tich_bang_gemini(duongdan, opencv_data)
            print(f"[Gemini] Kết quả cuối: {ket_qua_gemini}")

            # Nếu Gemini lỗi, dùng kết quả OpenCV lam fallback
            if ket_qua_gemini is None:
                print("[Fallback] Dùng kết quả OpenCV do Gemini lỗi")
                ket_qua_gemini = opencv_data.get('chat') or ["Không xác định"]
                la_fallback = True
                la_fallback = False

            ketqua = []
            for chat in ket_qua_gemini:
                if chat in thongtin_chat:
                    goi_y = thongtin_chat[chat]['goi_y_bosung']
                    tu_khoa = goi_y.replace("Bổ sung", "").strip()
                    link_mua = "https://www.google.com/search?tbm=shop&q=" + urllib.parse.quote(tu_khoa)
                    link_tracuu = "https://www.google.com/search?q=tri%E1%BB%87u+ch%E1%BB%A9ng+c%E1%BB%A7a+c%C3%A2y+khi+thi%E1%BA%BFu+ch%E1%BA%A5t " + urllib.parse.quote(chat)
                    ketqua.append({
                        'tenchat': chat,
                        'trieuchung': thongtin_chat[chat]['trieu_chung'],
                        'goi_y_bosung': goi_y,
                        'link_mua': link_mua,
                        'link_tracuu': link_tracuu,
                        'la_fallback': la_fallback
                    })
                else:
                    ketqua.append({
                        'tenchat': chat,
                        'trieuchung': 'Bình thường, tiếp tục chăm sóc tốt!' if chat == 'Lá khỏe mạnh' else 'Chưa xác định',
                        'goi_y_bosung': 'Không cần bổ sung chất gì thêm.' if chat == 'Lá khỏe mạnh' else 'Cần thêm dữ liệu',
                        'la_fallback': la_fallback
                    })

            # Thong tin tham khao OpenCV hien thi o giao dien
            opencv_goi_y = opencv_data.get('chat', [])
            opencv_chi_so = opencv_data.get('chi_so', {})

            return render_template(
                'web.html',
                results=ketqua,
                image_file=ten_file,
                opencv_goi_y=opencv_goi_y,
                opencv_chi_so=opencv_chi_so,
                la_fallback=la_fallback
            )

        flash('Lỗi: Định dạng ảnh không hỗ trợ.')
        return render_template('web.html')

    return render_template('web.html')

@app.route('/uploads/<tenfile>')
def hien_thi_anh(tenfile):
    return send_from_directory(app.config['thumuctailen'], tenfile)

# trang phan tich trieu chung 
@app.route('/trieu-chung', methods=['GET', 'POST'])
def trang_chinh_trieuchung():
    if request.method == 'POST':
        trieuchung_dachon = request.form.getlist('trieuchung')

        if not trieuchung_dachon:
            flash('Vui lòng chọn ít nhất một triệu chứng.')
            return render_template('phantichchu.html', danhsach_trieuchung=trieuchung_to_chat.keys())

        chat_timduoc = set()
        for trieuchung in trieuchung_dachon:
            if trieuchung in trieuchung_to_chat:
                chat_timduoc.update(trieuchung_to_chat[trieuchung])

        danhsach_chat = list(chat_timduoc)
        if len(danhsach_chat) > 5:
            danhsach_chat = danhsach_chat[:5]
        
        ketqua = []
        for chat in danhsach_chat:

                thongtin = thongtin_chat.get(chat, {})
                chat_thieu = chat
                goi_y = thongtin.get('goi_y_bosung', '')
                tu_khoa = goi_y.replace("Bổ sung", "").strip()
                
                link_mua = "https://www.google.com/search?tbm=shop&q=" + urllib.parse.quote(tu_khoa)
                link_tracuu = "https://www.google.com/search?q=tri%E1%BB%87u+ch%E1%BB%A9ng+c%E1%BB%A7a+c%C3%A2y+khi+thi%E1%BA%BFu+ch%E1%BA%A5t " + urllib.parse.quote(chat_thieu)
                
                ketqua.append({
                    'tenchat': chat,
                    'trieuchung': thongtin.get('trieu_chung', ''),
                    'goi_y_bosung': goi_y,
                    'link_mua': link_mua,
                    'link_tracuu': link_tracuu
            })

        return render_template(
            'phantichchu.html',
            ketqua=ketqua,
            danhsach_trieuchung=trieuchung_to_chat.keys(),
            trieuchung_dachon=trieuchung_dachon
        )

    
    return render_template('phantichchu.html', danhsach_trieuchung=trieuchung_to_chat.keys())
@app.route('/phan-tich-qua')
def trang_phan_tich_qua():
    return render_template('web.html') # Placeholder for now

@app.route('/virtual-lab')
def virtual_lab():
    return render_template('virtual_lab.html')

@app.route('/thanh-vien')
def thanh_vien():
    return render_template('thanhvien.html')

# trang phan tich than cay
@app.route('/phan-tich-than', methods=['GET', 'POST'])
def trang_chinh_than():
    if request.method == 'POST':
        trieuchung_dachon = request.form.getlist('trieuchung')

        if not trieuchung_dachon:
            flash('Vui lòng chọn ít nhất một triệu chứng.')
            return render_template('phan_tich_than.html', danhsach_trieuchung=trieuchung_than_to_benh.keys())

        benh_timduoc = set()
        for trieuchung in trieuchung_dachon:
            if trieuchung in trieuchung_than_to_benh:
                benh_timduoc.update(trieuchung_than_to_benh[trieuchung])

        ketqua = []
        for benh in benh_timduoc:
            thongtin = thongtin_benh_than.get(benh, {})
            tu_khoa = benh.split('(')[0].strip()
            link_tracuu = "https://www.google.com/search?q=cách+xử+lý+bệnh+" + urllib.parse.quote(tu_khoa)
            
            ketqua.append({
                'tenchat': benh,
                'trieuchung': thongtin.get('trieu_chung', ''),
                'cach_khac_phuc': thongtin.get('cach_khac_phuc', ''),
                'loi_khuyen': thongtin.get('loi_khuyen', ''),
                'cay_thuong_gap': thongtin.get('cay_thuong_gap', ''),
                'link_tracuu': link_tracuu
            })

        return render_template(
            'phan_tich_than.html',
            ketqua=ketqua,
            danhsach_trieuchung=trieuchung_than_to_benh.keys(),
            trieuchung_dachon=trieuchung_dachon
        )

    return render_template('phan_tich_than.html', danhsach_trieuchung=trieuchung_than_to_benh.keys())
#du lieu danh gia
@app.route('/feedback', methods=['POST'])
def feedback():
    print("FORM DATA:", request.form)
    danhgia = request.form.get('danh-gia')
    thoigian = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    with open('danhgia.txt', 'a', encoding="utf-8") as f:
        f.write ( f"{thoigian} | {danhgia}\n ")
    return jsonify({"status": "ok"})

@app.route('/troliao', methods =['GET','POST'])
def troliao():
    ketqua = None
    if 'trochuyen' not in session: #noidungcuacuoctrochuyen
        session['trochuyen']=[]
    if request.method == 'POST':
        # Sử dụng API_KEY đã được xử lý ở đầu file
        genai.configure(api_key=API_KEY)
        model = genai.GenerativeModel(
            model_name="gemini-2.0-flash-lite",
            system_instruction="Bạn là chuyên gia nông nghiệp, hãy tư vấn và chẩn đoán cây trồng dựa trên các thông tin tôi cung cấp (triệu chứng và loại cây nếu có), yêu cầu trả lời ngắn gọn, súc tích, trình bày dạng gạch đầu dòng, mỗi ý tối đa 1 dòng, không giải thích dài dòng, chỉ liệt kê ý chính, chia rõ thành 2 phần: Nguyên nhân và Cách khắc phục, tổng số không quá 5 dòng, trả lời bằng tiếng Việt."
        )
        response = model.generate_content(inputplr)
        ketqua = response.text
        phan_hoi_da_format = markdown.markdown(ketqua)
        session['trochuyen'].append({
            'user': inputplr,
            'ai':phan_hoi_da_format
        })
        session.modified = True
    return render_template('troliao.html',trochuyen = session['trochuyen'] )

if __name__ == '__main__':
    # Lấy PORT từ môi trường (Render cung cấp)
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)