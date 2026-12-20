# NÖBET · Arayüz doğrulaması

## Test ortamı ve kapsam

Windows, Python 3.13, NumPy 2.3.4, Chrome ve Node.js üzerinde önbellekteki Playwright tarayıcı sürücüsü kullanıldı. Gerçek sim.py çağrılarıyla yerel Python sunucusundan sunulan uygulama test edildi. Ekran görüntülerinin tamamı tarayıcıdan doğrudan alındı.

| Kontrol | Gözlenen sonuç |
|---|---|
| python -m streamlit run app.py --server.headless true | Streamlit modülü bulunmadı. Pip PyPI bağlantısı WinError 10013 ile engellendi. Streamlit sunucusu test edilemedi. |
| python app.py --local | 127.0.0.1 üzerinde Chrome ile çalıştı |
| Bileşen iletişimi | Bağımsız tarayıcı testinde iframe ilk veri alma, yeni tohum gönderme, motor sonucunu alma ve boyut bildirimleri çalıştı. Bu test Streamlit sunucusunu kapsamıyor. |
| python -m unittest discover -s tests -v | 20 test geçti. Başarısız veya atlanan test yok. |
| python check_dashboard.py | 0, 7 ve 19 tohumlarında 7 yöntem için 21 koşuda 13 son gösterge arşivle eşleşti |
| Kare karşılaştırması | 3.024 motor karesinde konum, pil, yaş, aktif ve yanmış hücreler ile görev durumları eşleşti. Konum ve pil için aktarım yuvarlama toleransı kullanıldı. |
| Sınır kontrolleri | 4 geçersiz girdi reddedildi, 2 uç parametre kümesi tamamlandı |
| Dosya bütünlüğü | sim.py, CALIBRATION.md, tests/test_sim.py, results kökündeki CSV'ler ve 10 grafik dahil 46 dosyanın önce ve sonra SHA-256 özetleri eşleşti |

## Chrome etkileşimleri

ui_check.cjs çalışan yerel uygulamada aşağıdaki kontrolleri geçti.

- Sabit rota ve NÖBET açılışı, iki ayrı harita, üç görüntüleme katmanı ve hücre renk açıklamaları.
- Başlatma, duraklatma, sürdürme, sıfırlama, hız değişimi, zaman çizelgesinde geçmişe gitme ve son kareden yeniden oynatma.
- Yedi yöntemin seçimi, eş yöntem engeli, yedi sayısal girdinin birlikte değiştirilmesi, parametrelerin yeni motor sonucuna yansıması ve beş İHA için filo satırları.
- Karar puanı, olay kayıtları, 13 performans satırı ve tespit olmadan gösterilen tanımsız alanlar.
- Canlı karşılaştırmada CSV ve JSON, arşivde beş ayrı veri kümesinin her iki biçimde indirilmesi ve dosya satır sayıları.
- On arşiv görselinin tarayıcıda çözülmesi, 18 koşulun her birinde altı eşleştirilmiş karşılaştırmanın gösterilmesi.
- Proje sayfası, simülasyona dönüş ve 390 piksel ekran genişliğinde yatay sayfa taşması kontrolü. Tarayıcı tarafında yakalanmamış JavaScript hatası gözlenmedi.

Bu kontroller her olası parametre birleşimini, her tarayıcıyı, eşzamanlı kullanıcı yükünü veya gerçek uçuş güvenliğini doğrulamaz.

## Ekran görüntüleri

- [Gözetim merkezi ve filo](screenshots/01_merkez.png)
- [Risk ve karar gerekçesi](screenshots/02_risk_karar.png)
- [Yaş katmanı ve performans](screenshots/03_gozetim_performans.png)
- [Arşiv ve risk analizi](screenshots/04_deneyler.png)
- [Proje ve ekip](screenshots/05_proje.png)
- [Aktif müdahale ve günlük](screenshots/06_mudahale.png)

## Kalan teknik sınırlar

Streamlit çalıştırıcısının kurulabildiği ortamda bağımsız doğrulama gerekir. Her iki sunum biçimi aynı istemciyi kullanır. Arşiv ve kareler ilk yüklemede toplu taşınır. Oynatma tarayıcı içinde gerçekleşir. Motor kaynak satırlarını değiştirmeden adım telemetrisi için Python satır izleme arayüzü kullanılır. Motorun kayıt noktası değişirse gözlemci açık hata ile durur ve yeniden doğrulanmalıdır.
