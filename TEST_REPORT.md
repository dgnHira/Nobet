# NÖBET · Aşama 3 güvenilirlik raporu

## Kapsam ve tekrar üretim

NÖBET sezgisel risk tabanlı görev planlama algoritmaları kullanır. Eğitilmiş makine öğrenmesi modeli yoktur. Tüm senaryolar sentetiktir. Bu inceleme 0–19 tohumları, 7 yöntem, 3 İHA, 24 saat, iki dakikalık adım ve CALIBRATION.md parametreleriyle sınırlıdır. Yeni bir kalibrasyon veya yöntem sıralamasına göre parametre seçimi yapılmadı. Önceki üç CSV results/stage2 altında saklandı ve SHA-256 özetleri doğrulandı. CALIBRATION.md içindeki eski main.csv sonuçları artık stage2/main.csv dosyasındadır. single_fire.csv eski kontrolün kaydıdır. check_calibration.py tek ateşlemeyi yeni aday arayüzüne verir. Bu aşamada 100 tohumlu deney çalıştırılmadı.

| Komut | Gözlem |
|---|---|
| python -m pytest -v | Python 3.13 ortamında pytest bulunamadı. Test toplama aşamasına gelmedi. Pip erişimi WinError 10013 ile engellendi. |
| python -m unittest discover -s tests -v | Aynı 20 TestCase testi geçti, 0 başarısız, 0 atlandı. Son çalışma 0,497 saniye. |
| python run_experiments.py 20 main | Çıkış kodu 0, 101 saniye, 140 benzersiz koşu |
| python verify_main.py | Varsayılan ana senaryoda CSV çapraz kontrolleri geçti. Bu doğrulayıcı 24 saat, 45 km/sa, 30 km/sa rüzgâr, 5 dk rezerv ve her koşuda en az bir yangın varsayar. |

Pytest kurulu bir ortamda aynı tests/test_sim.py dosyası python -m pytest -v ile toplanabilir. Bu ortamda pytest sonucu doğrulanamadı. Başarısız testi kaldırma veya koşul gevşetme yapılmadı.

## Doğrulama sonuçları

| Ölçüm | Sonuç |
|---|---:|
| Zorunlu iniş / enerji planlama hatası / uçuş ihlali | 0 / 0 / 0 |
| En küçük batarya (eşdeğer dakika) | 5,000984 |
| Geçici engel nedeniyle yerde beklenen toplam İHA-adımı | 4.058 |
| Dışsal aday / yöntemler boyunca aday kaydı | 197 / 1.379 |
| Gerçekleşen / aktif hücrede engellenen / tükenmiş hücrede engellenen | 1.174 / 68 / 137 |
| İHA / dış kaynak / tespit yok | 258 / 143 / 773 |
| Hiç tespit yok / hiç İHA tespiti yok (koşu) | 6 / 12 |
| Etkilenen hücre ortalaması ve aralığı | 21,37 (6–39) |
| 50 hücreyi aşan koşu | 0 / 140 |

Koşuların ağırlıksız ortalamaları aşağıdadır. Yangın sayıları farklı olduğu için İHA payı toplam 258/1.174 oranından farklıdır.

| Birincil ölçüm | Ortalama | En az – en çok | Tanımlı koşu |
|---|---:|---:|---:|
| Tespitte aktif alan (km²) | 2,36 | 1–6 | 134 |
| Sansürlü gecikme (dk) | 611,35 | 259,67–1.126,50 | 140 |
| İHA tespit payı | %23,09 | %0–75 | 140 |
| Yüksek risk gözetim yaşı (dk) | 444,84 | 216,04–699,04 | 140 |

Beklenmeyen boşluk ya da sınır dışı değer bulunmadı. Sadece tespit olmayan koşularda tespit alanı ortalaması ve maksimumu, İHA tespiti olmayanlarda İHA gecikmesi boştur. 773 kaçırılan olay nedeniyle sansürlü süre yüksektir. Bu değer tespit edilen olaylarda ortalama müdahale süresi gibi yorumlanamaz. İncelenen örnekte üst doyum görülmedi. Alt sınır tek hücredir.

## Motor değişiklikleri

### Deney adaleti ve yangın

make_scenario başlangıçta tüm adım ve hücreler için gerçek risk ve gün içi çarpanla adayları üretir. Aynı tohumda orman, rüzgâr, sabit engeller, tahmin ve çevresel çekilişler ortaktır. Orman, risk hatası, çevresel çekilişler, algılama, karar ve yayılım kaynağı için farklı üreteçler kullanılır. Algılama çekilişlerinin tüketimi ziyaretlere bağlıdır. Dış ihbar çekilişi gerçekleşmiş yangın sıra numarası yerine sabit aday kimliğiyle eşlenir.

select_target yalnız uygulanabilir hedefler, tahmini risk, ziyaret yaşı, süre maliyeti, yöntem, rota sırası, imleç ve karar üretecini alır. Gerçek riskteki üst %20 yalnız değerlendirme içindir. İHA kararları aday listesini, gizli yangınları veya gerçek risk haritasını kullanmaz. Tespit sonrası müdahale bölgesi kamuya açık kısıt kabul edilir.

Her adımda önce tükenme ve müdahale, sonra yayılım, sonra adaylar işlenir. results/main_ignitions.csv içinde anahtar seed, method, candidate üçlüsüdür. t dakika, cell sıfır tabanlı satır × n + sütundur. Normal hücrede ignited, aktif hücrede burning, yanmış veya müdahaleyle kapanmış hücrede spent yazılır. Aynı adımda yayılım önceliklidir. Tekrar yanma yoktur. Engellenen adayların olay ölçümleri boş bırakılır.

Her tohumda scenario_hash ve candidate_hash tek değerdir. 197 adayın her biri aynı zaman ve hücreyle yedi kez kaydedildi. 7 adayın durum etiketi değişti. Bunların 4'ünde gerçekleşme ile engellenme arasında fark vardı. 3 tohumda gerçekleşmiş yangın sayıları yöntemlere göre değişti. Bu içsel farklar nedeniyle olayları gerçekleşme sırasına göre eşleştirmek yanıltıcıdır.

Bağımsız komşu kenarlarında h = −ln(1−p) kullanılır. Toplam tutuşma olasılığı 1−exp(−Σh) önceki birleşik olasılıkla aynıdır. Tutuşma halinde kaynak h/Σh ağırlıklarıyla seçilir. Eşzamanlı cepheler temas etse de her hücre tek kaynak kimliği taşır. Birleşik cepheye ortak müdahale modellenmez. Müdahale kendi kaynak kimliğine etki eder.

### Hava sahası ve enerji

Gidiş ve hedef–üs doğru parçalarının dokunduğu tüm hücreler kontrol edilir. Köşe teması da engeldir. Her adımda gerçek hareket parçası ayrıca hücre kutularıyla geometrik kesişim testinden geçer. İhlalde çalışma hata vererek durur. Güvensiz adaylar elenir. Sabit rota da sonraki uygulanabilir hücreyi arar. Dolambaçlı yol araması yoktur. Sürekli kapalı bir doğrudan dönüş hattı bazı hücreleri erişilemez yapabilir.

Tespit edilen yangının etki alanı ile bir hücre çevresi müdahale bitimine kadar insanlı araçlara ayrılır. Aynı adımda sonraki İHA'lar yeni kısıtı görür. Mevcut hattın veya dönüşün geçici olarak kapanması durumunda görev askıya alınır. İHA bulunduğu noktada yerde bekler, tarama ve enerji tüketimi durur. Hat yeniden açılınca devam eder. Bu, güvenli iniş zemini ve anında iniş varsayar. Bölgenin İHA üzerinde açılması daha önceki hareketi geriye dönük değiştirmez. Tam hat yeniden denetlendiği için arkada kalan engeller de bekletebilir. Bu bir hava trafik kontrolü veya gerçek uçuş emniyeti doğrulaması değildir.

Enerji bütçesi (gidiş + tarama + dönüş süresi) × rüzgâr çarpanı + rezervdir. Kalan bütçe her aktif adımda denetlenir. Yanlış alarm doğrulaması da yapılandırılmış rezervi korur. Varışın adım içinde harcadığı süre ilk tarama payından düşülür. Son adımda kalan süre kadar enerji tüketilir. Örneğin 1 km uçuş ve 3 dk tarama 4,33 dk sürer, sonuç 6. dakikadaki ilk gözlemde görünür. Enerji hesabına fazladan tam adım eklenmez. Boş kalan kesirli süre yeni göreve aktarılmaz. Şarj ve kararlar adım sınırlarında kalır.

Batarya kırpılmaz. İhlalde İHA devre dışı kalır ve kayıt results/energy_errors.csv dosyasına yazılır. Bu dosyada yalnız başlık var. Doğrulayıcı bütün koşularda toplam enerjiyi uçuş mesafesi, tarama ve doğrulama tüketiminden tekrar hesaplar.

### Metrikler

- Tespit alanı yalnız ilgili yangının o anda aktif hücrelerinin alanıdır. Olay CSV'sindeki area_det ve area_end hücre sayısıdır. Ana CSV'nin tespit alanı km² cinsindendir. burned_cells aktif ve kapanmış hücrelerin birleşimidir.
- Gecikme her gerçekleşen olay için (tespit zamanı varsa o zaman, yoksa 1.440 dk) − ateşleme zamanıdır. Erken sönen tespitsiz olaylar da gözlem sonuna taşınır. Bu çalışma tanımı sansür ötesi gerçek süreyi kestirmez.
- İHA payı ilk tespiti İHA tarafından yapılan olay sayısının tüm gerçekleşmiş olaylara oranıdır. Aynı adımda dış tespit önce işlenir. Engellenen adaylar paydaya girmez.
- Gözetim yaşı üst %20 gerçek risk kümesinde sabit yasak alan dışındaki hücrelerin adım ve hücre ortalamasıdır. İlk ziyarete kadar başlangıçtan geçen süre kullanılır. Geçici kısıtlar ve doğrudan erişilemeyen hücreler yaşlanmaya devam eder.

## Test kapsamı

tests/test_sim.py içindeki testler altı saatlik ortak senaryolar ve kısa kontrollü olaylar kullanır.

| Test adları (test_ önekiyle) | Denetim |
|---|---|
| battery, dispatch_budget, energy_balance, verify_preserves_reserve, scan_finish_time | En düşük batarya, yetersiz enerjiyle kalkış, enerji eşitliği, yanlış alarm rezervi ve kısmi zaman adımı |
| repeat, common_scenario, hidden_fire, planner_inputs | Tekrarlanabilirlik, ortak adaylar, görünmeyen olayların etkisizliği ve planlayıcı arayüzü |
| targets, outbound, return, dynamic_priority | Hedef, kesintisiz gidiş ve dönüş hattı, köşeler, müdahale önceliği |
| censoring, mixed_censoring, active_vs_total | Hiç tespit olmayan ve karma olaylar, aktif ve toplam alan ayrımı |
| no_double_count, source_lottery, spent_cell | Tek kaynak, olasılık ağırlığı, yeniden ateşleme engeli |
| interval | Filo genelinde tekrar atama süresi |

## Çözünürlük ve kalan sınırlar

100 km² sabit alanda aşağıdaki tahminler ölçülmüş çalışma süreleri değildir. Hücre tabanlı diziler ve her adımda sekiz komşu yayılım işi yaklaşık hücre sayısıyla ölçeklenir.

| Hücre kenarı | Alan | Izgara | Sabit adımda hücre işi | Adım da kenarla orantılı küçülürse |
|---|---:|---:|---:|---:|
| 1 km | 100 ha | 10×10 | 1× | 1× |
| 500 m | 25 ha | 20×20 | 4× | 8× |
| 250 m | 6,25 ha | 40×40 | 16× | 64× |
| 100 m | 1 ha | 100×100 | 100× | 1.000× |

Küçük yangınlar mevcut modelde tam 100 ha sayılır. Daha ince çözünürlük için mesafe ve zaman başına geçiş olasılığı, yanma süresi, algılama alanı ve tarama süresi yeniden kalibre edilmelidir. İstasyon, yasak alanlar, yol, arazi korelasyonu ve insanlı araç tamponu fiziksel koordinatlara dönüştürülmelidir. Günlük aday yoğunluğu toplam alanla tutarlı kalmalıdır. Olası hücre çiftleri karesel artar. Rota maskeleri, önceden üretilen adım dizileri ve kayıt kareleri için bellek ölçümü, sınırlı önbellek ve gerekirse parçalı üretim gerekir. Sabit adımda daha çok hücre geçildiği için rota kontrolleri de pahalılaşabilir. Tablodaki oranlar toplam sürenin garantisi değildir.

Gerçek uçuş, saha yangınları, ihbar ağı, iniş güvenliği ve başarı üstünlüğü doğrulanmadı. Bu rapor yalnız bu sentetik deneyi kapsar.
