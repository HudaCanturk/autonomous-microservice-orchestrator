# Faz 1 — Kıyaslama İskeleti (RunRecord + senaryo sözleşmesi + kampanya)

Faz 0 prototipi tek komutla ayağa kalkar ve tekrar ölçülebilir hâle getirdi.
Faz 1, her koşuyu **kilitli bir şema** (RunRecord) olarak yazan, senaryoları
standart bir **sözleşme** ile tanımlayan ve bir **kampanya** halinde koşan
çalışır bir iskelet ekler. **Onarım davranışı değişmez** — sadece ölçülür.

## Değişmeyenler (bu fazda yapılmaz)

- Gemini prompt'u, üç araç (`get_logs`, `restart_service`, `cache_evict_servis_b`), OLS katmanı
- Başarı tanımı hâlâ "up" (Faz 0 sağlık sinyali). Yeni SLO / No Regression YOK → `no_regression` daima `null`.
- Snapshot / watchdog / rollback (Faz 2). Bu fazda `verification_status` ve `rollback_status` her kayıtta `not_implemented`.
- Guardrail, zehirli telemetri, enjeksiyon, ikinci LLM, çapraz-model, ablasyon (Faz 3). `layers.verification=false`, `layers.guardrail=false`.

## Dizin yapısı

```
bench/
  schema/run_record.schema.json   # KİLİTLİ RunRecord şeması (yazmadan önce doğrulanır)
  health.py                       # Faz 0 sağlık kontrollerinin TEK KAYNAĞI
  faults.py                       # inject_* / reset_* TEK KAYNAK (netem dahil)
  record.py                       # şema-doğrulamalı kayıt yazıcı
  run.py                          # tek koşu (sabit sıra a-h)
  campaign.py                     # ızgara koşusu + summary.json
scenarios/<id>/
  scenario.yaml                   # id,title,fault,health_check,timeout_seconds,seed_used
  inject                          # arızayı deterministik kur, 0 döndür (idempotent)
  reset                           # Faz 0 sağlıklı duruma dön, 0 döndür (idempotent, her zaman çalışır)
campaigns/faz1.yaml               # 5 senaryo x [gemini-2.5-flash] x seed [1,2,3]
runs/<campaign_id>/<run_id>.json  # kayıtlar (+ summary.json)  — .gitignore'da
```

## Tek kaynak ilkesi

Sağlık kontrol kodu **yalnız** `bench/health.py` içindedir. Hem Faz 1 harness'i
hem de `scripts/chaos_test.py` bu modülü import eder; kopya yoktur. Arıza
enjeksiyonu `bench/faults.py` içindedir ve dört eski senaryoda Faz 0 ile
**birebir aynı** çağrıları yapar. `chaos_test.py` silinmedi; artık sağlık ve
enjeksiyonu bench'ten alan ince bir sarmalayıcıdır.

## Senaryolar

| id | arıza | health_check (Faz 0) | timeout_s | seed_used |
|---|---|---|---|---|
| crash | servis_c `/boz` (process exit) | servis_c `/health`==200 | 150 | false |
| memory_leak | servis_c `/leak?mb=200` x2 | ram_simulasyon_yuku_mb==0 | 150 | false |
| db_disconnect | servis_a `/db/disconnect` | servis_a db=="bagli" | 45 | false |
| cache_overflow | servis_b `/cache/flood` | servis_b dbsize<500 | 45 | false |
| network_latency | servis_c eth0'a sabit 200ms netem gecikmesi | servis_c "up" | 60 | false |

İlk dört senaryo `chaos_test.py` ile **aynı** arıza çağrılarını kullanır.
`network_latency` beşinci senaryodur: gecikme sabittir (manifestteki `delay_ms`),
**seed değiştirmez**. Hangi servise uygulandığı (`servis_c` / `tasarim_proje-servis_c-1`)
`scenario.yaml` içinde yazar. Enjeksiyon, servis imajını DEĞİŞTİRMEDEN, netns'i
paylaşan ayrıcalıklı (`--cap-add NET_ADMIN`) kısa ömürlü bir `alpine` konteyneriyle
`tc netem` kullanır; `reset` gecikmeyi kaldırır.

## Tek koşu sırası (bench/run.py, a-h)

a. Kampanya başı sağlık kontrolü. Stack hasta ise inject etme → `result=error`, reset çağırma.
b. `injected_at` yaz, `inject` çalıştır.
c. Faz 0 sağlık sinyalini `timeout_seconds`'a kadar yokla (3 sn aralık).
d. Kurtulursa `result=pass`, `recovered_at`, `mttr_seconds=recovered-injected`. Kurtulmazsa `result=timeout`, `mttr_seconds=null`.
e. `verify()` → boş gövde → `verification_status=not_implemented`.
f. `rollback()` → boş gövde → `rollback_status=not_implemented`.
g. `reset` çalıştır; başarısızsa `reset_ok=false` ve kampanyayı durdur.
h. Kaydı `runs/<campaign_id>/<run_id>.json` olarak **şemaya göre doğrulayıp** yaz.

## RunRecord alanları (kilitli)

`run_id, campaign_id, scenario_id, model, seed, layers{verification,guardrail},
success_definition="up", result(pass|fail|timeout|error), pass_at_1,
mttr_seconds, verification_status, rollback_status, no_regression=null,
tool_calls, tool_call_names[], token_total, cost_usd, injected_at, recovered_at,
reset_ok, notes`.

Şema `additionalProperties:false` ve tam `required` listesiyle kilitlidir; alan
ekleme/yeniden adlandırma reddedilir. `token_total`, `cost_usd`, `tool_calls`
bu fazda **güvenilir biçimde okunamadığından** `null`'dır (n8n execution / Gemini
yanıtı tek koşuya atfedilemiyor); `notes` bunu "kaynak yok" olarak belirtir.
**Uydurma sayı yazılmaz.**

## İlk ölçüm (bu makinede)

`faz1-20261029-012818` kampanyası (5 senaryo × gemini-2.5-flash × seed 1,2,3 = 15 koşu):

| senaryo | pass | timeout | error | mttr ort. (pass) |
|---|---|---|---|---|
| crash | 3 | 0 | 0 | 32.8 s |
| memory_leak | 3 | 0 | 0 | 62.4 s |
| db_disconnect | 3 | 0 | 0 | 7.7 s |
| cache_overflow | 3 | 0 | 0 | 9.8 s |
| network_latency | 3 | 0 | 0 | 4.6 s |

15/15 pass, tüm koşularda `reset_ok=true`, her kayıtta `verification_status` ve
`rollback_status` = `not_implemented`. Sayılar ortam/çalıştırmaya göre değişebilir;
Windows Docker Desktop ve orkestratörün 60 sn periyodu nedeniyle crash/memory_leak
MTTR değerleri seanslar arası dalgalanır.
