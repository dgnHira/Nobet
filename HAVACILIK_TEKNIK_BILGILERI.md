# N?BET ? Havac?l?k teknik bilgileri

Bu belge sim.py i?indeki mevcut Config de?erlerini ve g?rev planlay?c? kodunu ?zetler. De?erler sim?lasyon varsay?mlar?d?r; ger?ek hava arac? teknik ?zellikleri olarak sunulamaz.

## Ara? ve u?u? varsay?mlar?

| Parametre | Kod varsay?lan? |
|---|---:|
| Sim?lasyondaki ?HA say?s? | 3 |
| U?u? h?z? | 45.0 km/sa |
| Batarya dayan?m s?resi | 40.0 dakika |
| ?arj s?resi | 60.0 dakika |
| H?cre tarama s?resi | 3.0 dakika |
| Yanan h?creyi alg?lama olas?l??? | 90% |
| G?venli d?n?? rezervi | 5.0 dakika |
| Zaman ad?m? | 2.0 dakika |
| H?cre b?y?kl??? | 1 km ? 1 km (100 ha) |

## Hava sahas? ve g?venlik

- Statik yasak saha, senaryo ?retilirken 2?2 h?crelik blok olarak se?ilir.
- U?u? hatt? ile d?n?? hatt? kontrol edilir. G?venli do?rudan rota yoksa hedef elenir veya ?HA bekletilir.
- Tespit edilmi? aktif yang?n?n ?evresindeki h?creler insanl? hava arac? m?dahale alan? olarak ge?ici bi?imde kapat?l?r.
- Bu kurallar sim?lasyon varsay?m?d?r. Ger?ek hava trafik kontrol? veya u?u? sertifikasyonu de?ildir.

## G?rev atama

Planlay?c?n?n girdileri tahmini risk ve h?cre g?zetim ya??d?r. Ger?ek risk haritas? ve gelecek ate?leme konumlar? se?im fonksiyonuna verilmez.

Adaptif risk g?venilirli?i, varsay?lan planlama belirsizli?i ?? ile hesaplan?r:

w = 1 / (1 + ???)

p?? = w ? p? + (1 ? w) / N

G?rev puan?, kaynak kodundaki hedef puanlamas?na g?re uyarlanm?? risk ? g?zetim ya?? / (yol s?resi + tarama s?resi) bi?imindedir. Yeterli gidi?, tarama, d?n?? ve rezerv enerjisi bulunmayan g?revler; yasak rotalar ve di?er ?HA?lar?n ald??? hedefler filtrelenir. Ger?ek senaryo risk hatas? ile planlay?c?n?n varsayd??? ?? ayr? parametrelerdir.

## Sens?r ve donan?m

- Fiziksel ?HA modeli: **Belirlenmedi**
- Kamera veya termal kamera modeli: **Belirlenmedi**
- Sens?r?n g?r?? a??s?, menzili ve ??z?n?rl???: **Belirlenmedi**
- Donan?m maliyeti: **Belirlenmedi**
- Projede kullan?lan sens?r, h?cre taramas?nda olas?l?ksal alg?lama parametresidir. Belirli fiziksel kamera sim?le edilmez.

## Teknolojiler ve s?n?rlar

Python, NumPy, yerel HTTP sunucusu, HTML/CSS/JavaScript Canvas; bilimsel grafiklerde Matplotlib ve analizlerde pandas/SciPy kullan?l?r. Aray?z ger?ek ?HA?ya komut vermez. Orman, risk ve hava senaryolar? sentetiktir. Saha do?rulamas? yap?lmam??t?r. 100 hektarl?k h?cre ??z?n?rl??? k???k yang?nlar? hassas temsil edemez. Model yang?n s?nd?rmez ve e?itilmi? makine ??renmesi kullanmaz.
