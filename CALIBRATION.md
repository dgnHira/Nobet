# NÖBET yangın kalibrasyonu

## Kapsam ve kaynaklar

Bu, sentetik bir yoğun yangın gününde gözetim deneyi için büyüklük kalibrasyonudur. Burdur saha verileriyle doğrulanmadı. Politika sıralaması seçim ölçütü olarak kullanılmadı.

- [Yangın davranışı derlemesi, 2024](https://www.nwfirescience.org/sites/default/files/publications/s40725-024-00241-5.pdf#page=5) çam ölü örtüsünde 35 deney için 0,3–3,8 m/dk yayılma aralığı bildiriyor. Düz arazi için referans büyüklük olarak bu aralığın içinde 1 m/dk seçildi (varsayım).
- [CSIRO](https://www.csiro.au/en/news/all/articles/2020/january/fast-moving-fires-and-the-science-of-prediction) gelişmiş yangınların ileri yayılımı için açık alanda 10 m yükseklikteki rüzgâr hızının yaklaşık %10'unu verir. 30 km/sa için bu 50 m/dk eder. Bu hızlı cephe durumu burada modellenen düşük şiddetli yüzey yayılımından farklıdır. Model aşırı yangınları temsil etmiyor.
- [OGM 2024 Faaliyet Raporu, s. 35](https://www.ogm.gov.tr/tr/e-kutuphane-sitesi/FaaliyetRaporu/2024%20-%20Orman%20Genel%20M%C3%BCd%C3%BCrl%C3%BC%C4%9F%C3%BC%20Faaliyet%20Raporu.pdf#page=35) 3.797 yangın ve 27.485 ha zarar bildiriyor. Oran yaklaşık 7,24 ha/yangın. Burada en küçük hücre 100 ha. Bu nedenle gerçek ulusal ortalama bu çözünürlükte üretilemez. Alan ölçümleri yangından etkilenen hücrelerin tam alanını sayar. Hücrenin ne kadarının yandığı bilinmiyor.

## Parametre seçimi

- p_spread 0,06 → 0,004. Düz, eksen yönünde tek komşu, nötr rüzgâr çarpanı ve örnek yakıt = kuruluk = 0,7 alınır. İki dakikada 1 m/dk × 2 dk / 1000 m = 0,002 geçiş olasılığı hedeflenir. 0,002 / 0,49 ≈ 0,004. Böylece tek kenar için nominal hız 0,98 m/dk, 30 km/sa rüzgârla aynı yönde exp(1,2) çarpanıyla 3,25 m/dk olur. Bu sonsuz süre etkin tek kaynak için geometrik bekleme süresine dayalı bir ölçek hesabıdır. Sonlu yanma, çoklu komşular ve eğim nedeniyle gerçek cephe hızını vermez. Rothermel denklemi uygulanmadı. Farklı zaman adımlarında olasılık 1 − (1 − p)^(dt/2) ile dönüştürülür.
- burn_min 90 → 120 dk (varsayım). 1 km hücre içinde farklı yakıt parçalarının art arda yanabildiği iki saatlik etkin yayılım penceresi varsayıldı. Nötr örnekte 59 sonraki adımda tek komşuya geçiş olasılığı yaklaşık %11. Süre tek alevin ömrünü ifade etmez.
- response_min 30 → 20 dk (varsayım). Yakında hazır ekip için 10 dk erişim ve 10 dk ilk kontrol bütçesi seçildi. Model bu süre sonunda ilgili yangının tüm yayılımını durdurur. Gerçek söndürme süresini temsil etmez.
- external_rate ana deneyde 0,0005 olarak korundu. Config varsayılanı 0,002 yerine ana deneyle eşitlendi. Zayıf kapsama varsayımıyla tek hücre 120 dk aktifken ihbar olasılığı 1 − exp(−0,0005 × 120) ≈ %5,82. Tam kör noktada oran sıfır olur. Yerel ihbar kaydı yok.
- Günlük beklenen 10 ateşleme adayı ve 30 km/sa rüzgâr önceki stres senaryosundan korundu. Bunlar saha sıklığı veya meteorolojik gözlem değildir. Daha önce yanmış hücrelerde adaylar elendiği için gerçekleşen yangın sayıları yöntemler arasında değişebilir.

## Ölçüm

CSV'deki ilk dört ölçüm her koşu için hesaplanır.

1. mean_area_at_detection (km²) yalnız tespit edilen olaylarda o anda aktif hücre sayısı × hücre alanının ortalamasıdır. Tespit yoksa boş kalır.
2. mean_delay_censored_min (dk) eski mean_delay_min yerine geçer. Her yangın için tespitten veya tespit yoksa gözlem sonundan ateşleme zamanı çıkarılır. Kendiliğinden sönenler de dahildir. Bu gözlenen sürelerin ortalamasıdır, sansür ötesinde gerçek gecikmeyi tahmin etmez.
3. uav_share tüm gerçekleşen yangınlar içinde İHA tespit payıdır.
4. mean_age_top20_min gerçek tehlikeye göre üst beşte birlik kümede sabit yasak bölge dışında kalan hücrelerin zaman ve hücre ortalamasıdır. İlk ziyarete kadar yaş başlangıçtan hesaplanır.

burned_cells ikincil ve birikimlidir. Yeni risk_interval, risk_only ile aynı tahmini risk / (yol + tarama süresi) puanını kullanır. Son taramadan itibaren 60 dakika dolmadan hiçbir İHA o hücreyi yeniden hedefleyemez. İlk ziyaret serbesttir. Bu süre bir tam şarj döngüsüne eşit bir tasarım varsayımıdır ve min_revisit_min ile değişir.

## Tekrar üretim ve doyum kontrolü

- python check_calibration.py ile results/single_fire.csv üretilir. 0–99 tohumları, merkezde bir ateşleme, sıfır İHA ve sıfır dış tespit kullanılır. Dört saatlik son ölçümde ortalama 3,81, medyan 3, 90. yüzdelik 9, en yüksek 12 hücre etkilendi. Sınırlar yayılımı kesebilir.
- python run_experiments.py 20 main ile results/main.csv üretilir. results/main_before_calibration.csv önceki arşivdir. Aynı altı yöntem ve 0–19 tohumlarında 100 hücreden ortalama 82,40 yerine 21,23 hücre etkilendi. 50 hücreyi aşan koşu sayısı 120/120'den 0/120'ye indi.
- Yedi yöntemle 140 koşuda birikimli alan 5–40 hücre. Tespit alanı tanımlı 136 koşunun 30'unda ortalama bir hücreye eşit. Alt çözünürlük sınırı sürüyor. Dört koşuda tespit yok. Bu kontrol yalnızca incelenen senaryoda üst doyumun giderildiğini gösterir.
