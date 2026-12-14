# RafTakip | 16 Fazlık Master Yol Haritası

Her fazın TODO listesi ayrı dosyadadır. Sadece aktif fazı aç; kapsam dışı refactor yapma.

| Faz | Dosya | Ana çıktı |
|---|---|---|
| 01 | [phase_01_foundation.md](./phases/phase_01_foundation.md) | Proje temeli, Docker ve kalite kapıları |
| 02 | [phase_02_data_model.md](./phases/phase_02_data_model.md) | Veri modeli ve migration'lar |
| 03 | [phase_03_auth_rbac.md](./phases/phase_03_auth_rbac.md) | JWT, roller ve izinler |
| 04 | [phase_04_catalog.md](./phases/phase_04_catalog.md) | Ürün kataloğu ve barkod |
| 05 | [phase_05_lot_intake.md](./phases/phase_05_lot_intake.md) | LOT kabulü ve stok hareketleri |
| 06 | [phase_06_fefo_stock.md](./phases/phase_06_fefo_stock.md) | Atomik FEFO stok çıkışı |
| 07 | [phase_07_audit.md](./phases/phase_07_audit.md) | Audit trail |
| 08 | [phase_08_expiry_alerts.md](./phases/phase_08_expiry_alerts.md) | 7/3 gün SKT uyarı motoru |
| 09 | [phase_09_staff_tasks.md](./phases/phase_09_staff_tasks.md) | Personel görevleri |
| 10 | [phase_10_web_dashboard.md](./phases/phase_10_web_dashboard.md) | Yönetici web paneli |
| 11 | [phase_11_api_docs_tests.md](./phases/phase_11_api_docs_tests.md) | API dokümantasyonu ve testler |
| 12 | [phase_12_flutter_base.md](./phases/phase_12_flutter_base.md) | Flutter temel mimari ve giriş |
| 13 | [phase_13_mobile_scanner.md](./phases/phase_13_mobile_scanner.md) | Mobil barkod tarama |
| 14 | [phase_14_notifications.md](./phases/phase_14_notifications.md) | Uygulama içi/push bildirim |
| 15 | [phase_15_ocr_pos.md](./phases/phase_15_ocr_pos.md) | OCR ve POS entegrasyon keşfi |
| 16 | [phase_16_release_hardening.md](./phases/phase_16_release_hardening.md) | Güvenlik, performans ve yayın |

## Faz protokolü
1. GEMINI.md ve ilgili .agents/rules dosyasını oku.
2. Yalnızca aktif fazı ve doğrudan bağımlı kodu incele.
3. Önce kısa plan; sonra küçük, test edilebilir diff.
4. TODO yalnızca kod + test + kabul kriteri tamamlanınca işaretlenir.
5. Faz sonunda değişen dosyalar, test sonuçları, riskler ve sonraki adım 5-10 maddede raporlanır.
6. Test başarısızsa faz tamamlandı sayılmaz.

## Token politikası
Faz başına tek görev grubu; gereksiz repo taraması yok; büyük dosyayı baştan yazma yok; uzun log yerine ilgili hata bağlamı paylaşılır.
