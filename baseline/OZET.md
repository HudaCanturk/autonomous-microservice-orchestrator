# Faz 0 — Yeniden Olcum Ozeti (2026-10-29 01:06)

- **Basari:** 4/4 senaryo
- **Olculen ortalama kurtarma suresi (MTTR):** 36.6 sn
- **Referans (2026-06-17):** 24,6 sn

| Senaryo | success | mttr_seconds |
|---|---|---|
| Servis C ani çökme (/boz) | True | 73.9 |
| Servis C RAM sızıntısı (+400MB) | True | 57.2 |
| Servis A DB bağlantı kopması | True | 6.1 |
| Servis B önbellek şişmesi | True | 9.1 |

## 24,6 sn'den sapma ve nedeni

Referans 24,6 sn (2026-06-17) ayni senaryo mantigiyla olculmustu. Bu kosum olculen gercek degeri yansitir; sayi zorlanmaz.

Ortalama 36,6 sn (referanstan +12 sn). Senaryo bazinda: DB 6,1 sn ≈ 6,0; cache 9,1 sn ≈ 6,0; RAM 57,2 sn ≈ 54,5. Cokme 73,9 sn (referans 31,8) ortalamayi cekiyor — orkestrator dakikada bir taradigi icin bekleme + Gemini + `docker restart` bu ortamda daha uzun. n8n 1.100.0 + Windows Docker Desktop, referans Linux/n8n surumunden farkli.