# NÖBET | Burdur Aerothon

**Tam ba?l?k:** Orman Yang?nlar?n?n Erken Tespiti ??in Adaptif ?HA G?zetim ve G?rev Planlama Sistemi.
**Ekip:** TEAM404; Hiranur Do?an, R?veyda Ba?bo?a. **Kategori:** Havac?l?k Teknolojileri ve Ak?ll? Karar Destek Sistemleri.

## Algoritma
Planlay?c? varsay?m? ?p i?in w=1/(1+?p?), uyarlanm?? risk p??=w p?+(1?w)/N. G?rev puan? p?? ? g?zetim ya?? / (u?u? s?resi + tarama s?resi). Batarya, g?venli d?n?? rezervi ve hava sahas? uygunluk filtresidir. Ger?ek risk hatas? ile varsay?lan ?p ayr?d?r. Ger?ek yang?n konumu planlay?c?ya verilmez. Katsay? sezgiseldir, saha verisiyle kalibre edilmemi?tir.

## Deney bulgular?
?nceki ar?iv 6.020 ko?u/yedi eski y?ntem; adaptif ar?iv 2.700 ko?u ve ayr? y?ntem/varsay?m d?zenidir. Toplam 8.720; ar?ivler birle?tirilerek tek deney gibi yorumlanmamal?d?r. ?=3 adaptif tespit %37,93, hazard-age %32,16; e?le?tirilmi? fark +5,78 y?zde puan, %95 GA [+1,93;+9,63]. ?=1 fark +2,75 puan, GA [?0,88;+6,39], belirsiz. ?=0 y?ntemler e?de?erdir. Kaynak: results/adaptive/summary.md ve results/summary.md.

## S?n?rl?l?klar
Sentetik veri, saha do?rulamas? yok, h?cre 100 ha, basitle?tirilmi? fizik. S?nd?rme sistemi de?ildir; e?itilmi? ML yoktur.
