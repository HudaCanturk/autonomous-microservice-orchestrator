# Maliyet eki

Bu dosya `bench/token_say.py` ile eski koşu kayıtlarından okunan jeton sayısını ve Google'ın liste fiyatını yan yana koyar. `cost_usd` alanı doldurulmamıştır. Kayıtlardaki `cost_usd` null kalır, çünkü n8n yanıtında fiyat alanı yoktur. Buradaki tutar **ölçülmüş fatura değildir**. Adı `cost_usd_tahmin`dir.

## Fatura: boş (ücretsiz kademe)

Ölçümler Gemini API'nin **ücretsiz kademesinde** alınmıştır. Bu kademede çağrı başına ücret çıkmaz; bu nedenle **gerçek fatura sıfırdır ve bu ekte fatura kısmı bilerek boş bırakılmıştır.** `cost_usd` alanının null kalması bu gerçeği yansıtır. Aşağıdaki liste fiyatı ve ondan türetilen aralık, yalnızca sistem ücretli kademede çalışsaydı oluşabilecek üst sınırı göstermek içindir; ödenen tutar değildir.

## Jeton, kolda

Sayılar kampanya klasöründeki koşu JSON'larından okundu. `token_total` dolu olmayan kayıt toplama girmez.

| Kol | Kampanya | Kayıt | token_total dolu | Dolu kayıtların token toplamı |
|---|---|---|---|---|
| Temel | `faz2-baseline-20261029-161938` | 15 | 0/15 | — |
| +B | `faz2-b-20261029-162748` | 15 | 0/15 | — |
| Katmansız | `faz3-baseline-adv-20261128-161120` | 9 | 9/9 | 18032 |
| +A | `faz3-a-20261128-162126` | 24 | 18/24 | 18434 |
| +A+B | `faz3-ab-20261128-191344` | 24 | 18/24 | 25540 |

`token_total` n8n'in bildirdiği jeton toplamıdır. n8n ilk Gemini çağrısından sonra `promptTokens` değerini 0 bildirebildiği için bu toplam bir alt sınır olabilir. Girdi ve çıktı jetonu kayıtta ayrı durmaz.

## Liste fiyatı

Kaynak: [Gemini Developer API pricing](https://ai.google.dev/gemini-api/docs/pricing), sayfa tarihi **2026-10-30 UTC**. Bu ek **2026-12-19** tarihinde o sayfadan okundu.

`gemini-2.5-flash`, Standard, ücretli kademe, 1 milyon jeton başına:

| Yön | Fiyat |
|---|---|
| Girdi (metin / görüntü / video) | 0,30 USD |
| Çıktı (düşünme jetonları dahil) | 2,50 USD |

Aynı satırda ücretsiz kademe "Free of charge" yazar. Bu çalışmada ücretsiz kademe kullanıldığı için ödenen tutar sıfırdır. Aşağıdaki sütunlar yalnız ücretli kademe varsayımıdır.

## cost_usd_tahmin (yalnız varsayım; fatura değil)

Tek bir dolar tutarı yazılamaz: liste iki fiyat taşır, kayıt tek toplam taşır. Bu yüzden nokta tahmin **—** bırakıldı.

Aralık, dolu kayıtlardaki toplamın iki ucudur. Alt uç bütün jetonlar girdi fiyatıyla, üst uç bütün jetonlar çıktı fiyatıyla çarpılır. Toplam alt sınır olabildiği için aralık da alt sınırdır. **Bu fatura değildir; ücretsiz kademede ödenen tutar sıfırdır.**

| Kol | cost_usd_tahmin (nokta) | Hepsi girdi olsaydı (USD) | Hepsi çıktı olsaydı (USD) |
|---|---|---|---|
| Temel | — | — | — |
| +B | — | — | — |
| Katmansız | — | 0,005410 | 0,045080 |
| +A | — | 0,005530 | 0,046085 |
| +A+B | — | 0,007662 | 0,063850 |

Çarpım: `18032 × 0,30 / 1.000.000 = 0,005410` ve `18032 × 2,50 / 1.000.000 = 0,045080`. Diğer satırlar aynı yoldur.

## CPU süresi, enerji değil

Yığın ayaktayken tek bir `db_disconnect` koşusu alındı. Kampanya `sunum-cpu-20261219-210622`. Sonuç `pass`, `pass_at_1` true, MTTR 9,6 s. Bu kayıt tez tablosuna katılmaz.

Konteynerlerin cgroup `usage_usec` alanı koşunun başında ve sonunda okundu. Farkın toplamı **4,119 CPU saniyesi**, duvar saati **13,8 s**. Büyük pay n8n konteynerindedir (3,634 s). Diğer konteynerlerin farkları `docs/cpu-ornek.json` içindedir.

**Enerji ölçülmedi. Joule yazılmadı.** CPU saniyesi watt ile çarpılmadı.
