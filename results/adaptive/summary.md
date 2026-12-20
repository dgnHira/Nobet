# NÖBET 2.0 — bağımsız doğrulama raporu

## Önceden belirlenen yöntem
Görev puanı = (w × tahmini risk + (1−w)/N) × gözetim yaşı / (yol süresi + tarama süresi), w = 1/(1+σₚ²). N=100 hücre. σₚ, planlayıcının dışarıdan verilen risk hatası tahminidir. Bu formül sezgisel bir güven ağırlığı varsayımıdır; saha verisiyle kalibre edilmemiştir. σₚ=0 eski NÖBET ile eşittir. σₚ büyüdükçe yöntem yalnız yaşa yaklaşır.

Gerçek tehlike haritası, gizli ateşleme adayları ve gelecekteki yangınlar planlayıcıya verilmez. Güvenlik, batarya, dönüş rezervi, hedef çakışması ve yangın fiziği önceki sürümle aynıdır.

## Deney tasarımı
Eski deneylerdeki 0–99 tohumlarından farklı olarak 10000–10099 kullanıldı. Beş gerçek risk hatası (σ=0, 0.5, 1, 2, 3), her biri için 100 eşleştirilmiş senaryo, beş yöntem (2.500 koşu); ayrıca σ=0 ve 3 için hatalı güven varsayımıyla 200 ek adaptif koşu, toplam **2,700 koşu**. Ana karşılaştırmalarda σₚ=σ varsayılır. Diğer tüm koşullar sabittir: 3 İHA, 40 dk batarya, 60 dk şarj, 24 saat, 100 km². İlk 6.020 koşunun arşivi değiştirilmedi.
Tespit oranları tohum düzeyinde hesaplanır; gerçekleşen yangın sayıları önceki müdahaleler nedeniyle farklı olabilir. Tespit olmayan koşulda aktif alan tanımsız bırakılır. Eşleştirilmiş t aralıkları keşifseldir, çoklu karşılaştırma düzeltmesi yoktur. Kazanma oranında eşitlik ayrı sayılır.

## Toplam tespit oranı (%)
| Gerçek σ | Sabit rota | Aralıklı risk | Yalnızca yaş | NÖBET | NÖBET 2.0 |
|---|---:|---:|---:|---:|---:|
| 0 | 37,64 | 39,71 | 38,92 | 44,17 | 44,17 |
| 0.5 | 37,64 | 37,83 | 38,92 | 41,01 | 42,11 |
| 1 | 37,64 | 36,82 | 38,92 | 39,61 | 42,36 |
| 2 | 37,64 | 33,98 | 38,92 | 35,39 | 37,31 |
| 3 | 37,64 | 32,75 | 38,92 | 32,16 | 37,93 |

## NÖBET 2.0 − NÖBET, toplam tespit farkı (yüzde puan)
| σ | Fark | %95 GA | Kazanma % | Eşitlik % |
|---:|---:|---:|---:|---:|
| 0 | 0,00 | [0,00; 0,00] | 0,00 | 100,00 |
| 0.5 | 1,11 | [-2,67; 4,88] | 38,00 | 20,00 |
| 1 | 2,75 | [-0,88; 6,39] | 42,00 | 25,00 |
| 2 | 1,93 | [-1,27; 5,12] | 44,00 | 28,00 |
| 3 | 5,78 | [1,93; 9,63] | 57,00 | 20,00 |

## Diğer ölçütler — eşleştirilmiş fark
| σ | Metrik | Fark | %95 GA |
|---:|---|---:|---:|
| 1 | İHA tespit (yüzde puan) | 1,95 | [-1,85; 5,74] |
| 1 | Gecikme (dk) | -23,18 | [-51,93; 5,56] |
| 1 | Tespitte aktif alan (km²) | 0,07 | [-0,08; 0,22] |
| 1 | Riskli hücre gözetim yaşı (dk) | -26,02 | [-31,84; -20,20] |
| 1 | Enerji (eşdeğer dk) | -19,91 | [-24,92; -14,89] |
| 1 | Uçuş (km) | -39,54 | [-43,72; -35,37] |
| 1 | Etkilenen alan (km²) | 0,44 | [-0,17; 1,05] |
| 3 | İHA tespit (yüzde puan) | 5,67 | [1,56; 9,78] |
| 3 | Gecikme (dk) | -51,16 | [-82,71; -19,61] |
| 3 | Tespitte aktif alan (km²) | -0,15 | [-0,46; 0,16] |
| 3 | Riskli hücre gözetim yaşı (dk) | -204,21 | [-217,10; -191,31] |
| 3 | Enerji (eşdeğer dk) | -70,78 | [-77,21; -64,36] |
| 3 | Uçuş (km) | -135,95 | [-145,77; -126,13] |
| 3 | Etkilenen alan (km²) | -0,75 | [-1,46; -0,04] |

## Hangi koşulda başarılı?
- σ=0: İki NÖBET yöntemi aynı karar ve sonuçları üretir.
- σ=0,5 / 1 / 2: Adaptif tespit oranı ortalamada daha yüksek olsa da eşleştirilmiş güven aralığı sıfırı kapsar; üstünlük kesin değil.
- σ=3: Adaptif tespit oranı eski NÖBET'ten daha yüksek, gecikme ve gözetim yaşı daha düşük. Enerji ve uçuş mesafesi de daha düşük. Ancak yalnız yaş yönteminden ortalamada düşük ve sabit rota karşısında fark belirsiz.
- σ=1: yüksek riskli hücrelerin gözetim yaşı, enerji tüketimi ve uçuş mesafesi azalır; tespit oranı, gecikme ve tespitte aktif alan farkı belirsiz.
- Yanlış güven tahmini: Gerçek σ=0 iken planlayıcı σₚ=3 varsayarsa doğru varsayıma göre tespit azalır. Gerçek σ=3 iken σₚ=1 varsayımının farkı belirsiz. Bu nedenle güven tahmini gerçek uygulamada ayrıca doğrulanmalıdır.
- σ=1'de yangınların yaklaşık 57,64%'si tespit edilemedi. Sistemin tüm yangınları tespit ettiği veya yangını söndürdüğü iddia edilemez.

## Doğrulama ve sınırlar
- 2700 koşuda minimum batarya 5,00 eşdeğer dakika; hava sahası ihlali, enerji hatası ve zorunlu iniş toplamı sıfır. Bu sonuçlar simülasyon içi testtir.
- 24 birim testi geçti (20 özgün + 4 adaptif). Yeni yöntemin bağımsız senaryosu, gizli gerçek tehlike değişimine duyarsızlığı, tekrarlanabilirliği ve σₚ=0 eşitliği sınandı.
- Yeni teknik katkı yalnızca belirsizliğe uyarlanan görev puanı ve bunun bağımsız deneyidir. Yeni şarj planlayıcısı, dinamik meteorolojik risk modeli, görüntü işleme ya da sensör füzyonu eklenmedi. Fizik, saha simülasyonu ve enerji parametreleri optimize edilmedi.
- Veriler sentetik, 1 km² hücreler kaba, gerçek uçuş ve gerçek yangınlar üzerinde doğrulama yok. Eğitimli makine öğrenmesi modeli yok.
- Kaynaklar: runs.csv, statistics.csv, paired.csv; yeniden üretim: python study_adaptive.py, ardından python report_adaptive.py.
