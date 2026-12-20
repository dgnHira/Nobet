# NÖBET · Karşılaştırmalı deneylerin yeniden üretimi

Aşama 4 için Python 3.13, NumPy, pandas, SciPy ve Matplotlib kullanıldı. Ana ve duyarlılık senaryoları için giriş noktası study.py dosyasıdır. sim.py içindeki model, kalibre edilmiş Config ve emniyet kuralları korunur. Önceki run_experiments.py daha eski bir araştırma planına aittir. Özellikle o dosyadaki beş İHA ile yapılan sigma ve dış tespit taramaları bu çalışmanın referansından farklıdır. Eski çalıştırıcıyı aynı sonuç klasöründe çalıştırmak ana CSV'yi değiştirir.

## Uygulama sırası

Mevcut sonuçların üzerine yazmamak için yeniden üretimde kaynak dosyalarının ayrı bir kopyasını kullanın. results ve figures klasörleri çıktı konumlarıdır. results/stage3 dizinindeki önceki ana sonuçların kopyası doğrulama için gerekir.

~~~powershell
python -m unittest discover -s tests -v
python study.py 10
python verify_main.py
python analysis_stage4.py
python figures_stage4.py
python extra_plots.py
python report_stage4.py
~~~

study.py argümanı eşzamanlı işlem sayısını belirler. Simülasyon tohumları bu sayıdan bağımsızdır. Deneyleri tekrarlamadan yalnız istatistikleri, raporu ve şekilleri üretmek için verify_main.py ile başlayın. figures_stage4.py haritalar için ana senaryonun ilk tohumunu kayıt modunda iki yöntemle tekrar oynatır.

## Tasarım

- Ana referans Config varsayılanıdır. Her değişiklik doğrudan bu referansa uygulanır. Her tohum içinde orman, çevre, ateşleme adayları ve tahmini risk haritası bütün yöntemlere ortaktır. Sigma değişince yalnız tahmin değişir. Güvenlik bölgelerinin kapatılması yalnızca izole bir tanı koşuludur.
- Ana deney ve sigma düzeyleri 0–99, diğer deneyler 0–29 tohumlarını kullanır. Ortak ana kayıtlar ek deney olarak sayılmaz. main_30, ilk 30 ana tohumun özetidir. Kontrol olarak aynı tohumlar alınmadan filo ve dış tespit eğrileri karşılaştırılmaz.
- Dış tespit, aktif hücre başına dakika başına Poisson oranıdır. Sıfır tam kör nokta, 0,0001 düşük, 0,0005 orta, 0,002 yüksek düzeydir. Ana değer önceki aşamadaki zayıf kapsama senaryosundan korunmuştur.
- Batarya ve şarj değişiklikleri tek faktörlü araştırma varsayımlarıdır. Batarya ömrü değiştiğinde tam şarj süresi aynı kaldığından birim enerji başına yükleme hızı da etkilenir. Sensör koşulunda yalnızca gerçek pozitif olasılığı değişir. İhbar, yanlış alarm, yol ve tarama süresi etkileri devam eder.
- Sonuçlar sentetik, keşif amaçlı ve aynı motorun varsayımlarına koşulludur. Kısıtlar devre dışı koşulu gerçek operasyon önerisi değildir. Enerji ve mesafe azaldığında kapsamanın da azalması mümkündür.

## Veri sözlüğü

| Dosya | İçerik |
|---|---|
| results/configurations.csv | Tüm parametreler, tohum aralığı, işlem sayısı ve ölçülen süre |
| results/main.csv, results/main_ignitions.csv | Ana yöntem-tohum kayıtları ve engellenenler dahil bütün adaylar |
| results/stage3 | Önceki 20 tohumluk ana deney arşivi |
| results/all_runs.csv | Her gerçek koşu bir satır. Ziyaret edilen farklı hücre sayısı yalnız ana deneyde kayıt modunda hesaplandı |
| results/sweep_*.csv | Paylaşılan referans dahil uzun biçimli duyarlılık verisi |
| results/statistics.csv | Yöntem ve metrik başına n, ortalama, medyan, örnek standart sapma, %95 GA yarı genişliği ve sınırlar |
| results/paired.csv | NÖBET eksi reference. n, iki yöntemde de tanımlı eşleşme sayısıdır |
| results/effects.csv | Yöntem içi deney eksi aynı tohumlarda ana değer. _vs_zero son eki varsa referans hatasız risk haritasıdır |
| results/counts.csv | Olay sayıları ve tarama, başarısız algılama, bekleme ve erişilemeyen hücre ortalamaları |
| results/common_events.csv | Her iki yöntemde gerçekleşmiş adayların tohum içi ortalama farkları. Alan için her iki tarafta tespit de gerekir |
| results/access.csv | Başlangıç hücresi erişimi ve gün içi ziyaret durumuna göre olay sayısı, tespitsiz sayısı ve tespitsiz payı |
| results/map_snapshot.csv | Örnek tohumda aynı andaki durum, yaş, İHA sayısı ve hava sahası maskeleri |
| results/summary.md | CSV dosyalarından oluşturulan sonuçlar ve yorum sınırları |

Ham oranlar 0–1, istatistik tablolarında oranlar 0–100, farklar yüzde puan ölçeğindedir. pct_change, eşleşen referans ortalamasına göre göreli yüzde değişimidir. win_pct, loss_pct ve tie_pct eşleşen tohumların yüzdesidir. Mutlak fark en çok 1e-9 ise beraberlik kabul edilir. Sayılar arasındaki yuvarlama farkları yalnız gösterime aittir. Tanımsız ölçüler sıfırla doldurulmaz.

Güven aralıkları tohumlar arası değişkenliği özetler. Her bir yangını bağımsız bir tekrar saymaz. Olay kaynağı ve olay sayısı önceki müdahalelerden etkilenebilir. Kontrol olarak aynı adaylar ayrıca eşleştirilir. Birden çok aralık için eşzamanlı kapsam garantisi yoktur. Özellikle sıfıra yakın sınırlar doğrulayıcı kanıt sayılmamalıdır.
