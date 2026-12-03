# nLink Güven Defteri — günlük kökler

Bu depo, [nLink](https://nlink.tr) Evreni'ndeki Güven Defteri'nin günlük Merkle köklerini tutar. Defterde kr hareketleri, seçim biletleri, seçim anahtarı taahhütleri ve seçim kapanış mühürleri vardır. Kökleri her gece GitHub Actions çeker; nLink sunucusu bu depoya yazamaz.

Amaç şu: nLink geçmiş bir günü sonradan değiştirmeye kalkarsa, bu depodaki kayıt ve OpenTimestamps kanıtı bunu ortaya çıkarır.

## Ne var?

| Dosya | İçerik |
|---|---|
| `roots/YYYY/YYYY-MM-DD.json` | O günün kökü. Bir kez yazılır, bir daha değiştirilmez. |
| `roots/YYYY/YYYY-MM-DD.ots` | O günün `anchor_digest` özeti için OpenTimestamps kanıtı. Önce bekleyen durumda gelir; Bitcoin bloğuna girince Action onu yükseltir. |
| `alarms/` | Denetim bir tutarsızlık bulursa buraya kayıt düşer ve Action kırmızıya döner. |

Kök alanları:

```
anchor_digest = sha256_hex("nl-root-v1|" + day + "|" + count + "|" + first_seq + "|" + last_seq
                           + "|" + last_hash + "|" + merkle_root)
```

`last_hash`, hash zincirinin o günkü son halkasıdır. Bu yüzden bir günün özeti, o güne kadarki bütün defteri kapsar. Geçmişte tek bir kayıt değişirse sonraki bütün `last_hash` değerleri de değişir.

## Action ne denetliyor?

1. `anchor_digest`, alanlardan yeniden hesaplanan özetle aynı mı?
2. Sunucunun bugün gösterdiği kök, depoya daha önce yazılmış olanla aynı mı?
3. `.ots` kanıtı gerçekten o günün özetine mi ait?
4. Ardışık günlerde sıra numarası kesintisiz mi? (Bir günün `first_seq` değeri, önceki kökün `last_seq + 1` değerine eşit olmalı.)

## Kendin doğrula

```sh
pip install opentimestamps-client
ots info roots/2026/2026-12-03.ots       # hangi özete ve hangi takvimlere ait
ots upgrade roots/2026/2026-12-03.ots    # bekleyen kanıtı Bitcoin onayına yükselt
ots verify -d <anchor_digest> roots/2026/2026-12-03.ots   # Bitcoin düğümü ya da blok gezgini ister
```

Kökler canlı olarak da alınabilir: `https://api.nlink.tr/api/universe/trust/roots`. Defterin kendisi, seçimler ve doğrulama yöntemleri: [nlink.tr/tr/app/transparency](https://nlink.tr/tr/app/transparency).

---

**English.** Daily Merkle roots of the nLink Trust Ledger, fetched nightly by GitHub Actions (the nLink server cannot write here). Each root is written once and never changed. An OpenTimestamps proof anchors each day's `anchor_digest` in Bitcoin. If the server ever shows a different root for a past day, the run fails and the discrepancy is recorded under `alarms/`. Method and public endpoints: [nlink.tr/en/app/transparency](https://nlink.tr/en/app/transparency).
