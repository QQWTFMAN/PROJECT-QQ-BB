from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# --- KONSTANTA DAN FUNGSI PERHITUNGAN (Duplikasi dari JS/Kode Awal Python) ---
# Diperlukan jika Anda ingin memindahkan logika perhitungan ke Backend
BATAS_IMT_IDEAL = (18.5, 22.9) # Standar Asia Pasifik
FAKTOR_AKTIVITAS = {
    'sedentary': 1.2,
    'light': 1.375,
    'moderate': 1.55,
    'active': 1.725,
    'extra_active': 1.9
}

def get_imt_category(imt):
    if imt < 18.5:
        return "Kurus"
    elif 18.5 <= imt <= 22.9:
        return "Normal"
    elif 23.0 <= imt <= 24.9:
        return "Kelebihan Berat Badan"
    elif 25.0 <= imt <= 29.9:
        return "Obesitas Tingkat I"
    else:
        return "Obesitas Tingkat II"

def hitung_bmr(bb_kg, tb_cm, usia, jenis_kelamin):
    if jenis_kelamin == 'pria':
        return (10 * bb_kg) + (6.25 * tb_cm) - (5 * usia) + 5
    else: # wanita
        return (10 * bb_kg) + (6.25 * tb_cm) - (5 * usia) - 161

def get_recommendations(kategori, tdee, bb_ideal_target):
    protein_target = round(bb_ideal_target * 1.8)
    kalori_target = 0
    tips_olahraga = ""
    tips_nutrisi = ""

    if kategori == "Kurus":
        kalori_target = round(tdee + 400)
        tips_olahraga = "Fokus pada latihan kekuatan (resistance training) 3-4 kali seminggu untuk membangun massa otot. Lakukan kardio ringan sebagai pemanasan saja."
        tips_nutrisi = (
            f"Target Kalori: Sekitar {kalori_target} kkal/hari. Target Protein: {protein_target} gram/hari (tinggi untuk pertumbuhan otot). "
            "Pilih makanan padat kalori dan nutrisi seperti kacang-kacangan, alpukat, dan susu. Makan porsi lebih sering."
        )
    elif kategori == "Normal":
        kalori_target = round(tdee)
        protein_target = round(bb_ideal_target * 1.0)
        tips_olahraga = "Pertahankan rutinitas olahraga Anda. Variasikan antara kardio (3x/minggu) dan latihan kekuatan (2-3x/minggu) untuk kesehatan optimal."
        tips_nutrisi = (
            f"Target Kalori: Sekitar {kalori_target} kkal/hari (Maintenance). Target Protein: {protein_target} gram/hari. "
            "Fokus pada diet seimbang, batasi gula, dan konsumsi cukup sayur, buah, serta protein tanpa lemak."
        )
    else: # Kelebihan Berat Badan, Obesitas I/II
        defisit = 600
        kalori_target = round(tdee - defisit)
        kalori_target = max(1200, kalori_target) # Batasan minimum

        if kategori == "Kelebihan Berat Badan":
            tips_olahraga = "Gabungkan kardio (jalan cepat, jogging ringan) 3-4 kali seminggu selama 30-45 menit, ditambah latihan kekuatan 2 kali seminggu."
        elif kategori == "Obesitas Tingkat I":
            tips_olahraga = "Mulailah dengan aktivitas berdampak rendah seperti jalan kaki, berenang, atau bersepeda. Fokus pada durasi 30-60 menit setiap hari. Setelah nyaman, tambahkan latihan kekuatan ringan."
        else:
            tips_olahraga = "Konsultasikan dengan dokter sebelum memulai program latihan intensif. Mulai dengan jalan kaki pendek/ringan dan tingkatkan secara bertahap. Pertimbangkan terapi air untuk mengurangi beban sendi."

        tips_nutrisi = (
            f"Target Kalori: Sekitar {kalori_target} kkal/hari (Defisit untuk turun berat). Target Protein: {protein_target} gram/hari (tinggi untuk menjaga otot saat defisit). "
            "Utamakan makanan berserat tinggi (sayuran, buah) dan protein tanpa lemak. Hindari minuman manis dan makanan olahan."
        )
    
    return tips_olahraga, tips_nutrisi, kalori_target, protein_target

# --------------------------------------------------------------------------

@app.route('/')
def home():
    """Rute utama untuk menampilkan halaman kalkulator."""
    # Akan mencari file 'index.html' di dalam folder 'templates'
    return render_template('index.html')

@app.route('/calculate', methods=['POST'])
def calculate():
    """
    Rute API untuk melakukan perhitungan jika data dikirim dari frontend.
    Meskipun perhitungan sudah ada di JS, rute ini disediakan untuk API/validasi.
    """
    try:
        data = request.json
        
        # Validasi dan konversi data
        usia = int(data['usia'])
        jenis_kelamin = data['jenis_kelamin']
        tb_cm = float(data['tb_cm'])
        bb_kg = float(data['bb_kg'])
        aktivitas_key = data['aktivitas']

        if jenis_kelamin not in ['pria', 'wanita'] or aktivitas_key not in FAKTOR_AKTIVITAS:
            return jsonify({'error': 'Input tidak valid.'}), 400

        # --- Proses Perhitungan (Sama seperti logika JS) ---
        tb_m = tb_cm / 100
        faktor_aktivitas = FAKTOR_AKTIVITAS[aktivitas_key]

        # 1. IMT
        imt_saat_ini = bb_kg / (tb_m ** 2)
        kategori = get_imt_category(imt_saat_ini)

        # 2. BB Ideal
        bb_ideal_min = BATAS_IMT_IDEAL[0] * (tb_m ** 2)
        bb_ideal_max = BATAS_IMT_IDEAL[1] * (tb_m ** 2)
        bb_ideal_target = (bb_ideal_min + bb_ideal_max) / 2

        # 3. TDEE
        bmr = hitung_bmr(bb_kg, tb_cm, usia, jenis_kelamin)
        tdee = bmr * faktor_aktivitas

        # 4. Rekomendasi
        tips_olahraga, tips_nutrisi, kalori_target, protein_target = get_recommendations(kategori, tdee, bb_ideal_target)

        # Mengirim hasil
        return jsonify({
            'imt_saat_ini': round(imt_saat_ini, 1),
            'kategori': kategori,
            'bb_ideal_min': round(bb_ideal_min, 1),
            'bb_ideal_max': round(bb_ideal_max, 1),
            'tdee': round(tdee, 0),
            'kalori_target': kalori_target,
            'protein_target': protein_target,
            'tips_nutrisi': tips_nutrisi,
            'tips_olahraga': tips_olahraga
        })

    except Exception as e:
        app.logger.error(f"Error during calculation: {e}")
        return jsonify({'error': 'Terjadi kesalahan pada server saat memproses data.'}), 500

if __name__ == '__main__':
    # Jalankan aplikasi pada mode debug
    app.run(debug=True)