# NÖBET 2.0 doğrulama
- Python unittest: 24/24, 0 başarısız.
- İlk arşive karşı kontrol: 21 arşiv koşusu × 13 gösterge; 3.024 referans karesi; 4 geçersiz girdi ve 2 sınır senaryosu başarılı.
- 2.700 bağımsız koşuda enerji hatası, zorunlu iniş ve hava sahası ihlali 0.
- Yerel HTTP: GET /, GET /data, POST /run; sekiz yöntem, 720 kare, iki ayrı risk belirsizliği girdisi, eşit senaryo ve ateşleme adaylarının özeti ve adaptif puan bileşeni doğrulandı.
- JavaScript: node --check ui/app.js başarılı.
- Tarayıcı uçtan uca test: çalışma ortamındaki /usr/bin/chromium gerçek tarayıcı yürütülebilir dosyası eksik olduğu için gerçekleştirilemedi. check_adaptive_ui.py kullanılabilir (Playwright Chromium veya CHROME_EXECUTABLE değişkeni gerekir; önce yerel sunucuyu başlatın). Streamlit sürümü yeni ortamda çalıştırılmadı.
- Eski deney CSV'leri, eski PNG'ler ve ekran görüntüleri değiştirilmedi. Ekran görüntüleri önceki sürüme aittir; yeni arayüzün ekran görüntüsü olarak sunulmamalıdır.
