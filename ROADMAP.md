# RafTakip | Master Yol Haritası

**Kullanım:** Her seferinde yalnızca aktif faz dosyasını aç. Fazı tamamlamadan sonraki faza geçme. Ayrıntılar `phases/` altındadır.

| Faz | Dosya | Çıktı |
|---|---|---|
| 01 | `phase_01_foundation.md` | Repo, Docker, ortam ve kalite kapıları |
| 02 | `phase_02_data_model.md` | PostgreSQL şeması ve migration'lar |
| 03 | `phase_03_auth_rbac.md` | Giriş, roller ve izinler |
| 04 | `phase_04_catalog.md` | Kategori, ürün ve barkod |
| 05 | `phase_05_lot_intake.md` | LOT/parti kabulü ve stok hareketi |
| 06 | `phase_06_fefo_stock.md` | Atomik FEFO stok çıkışı |
| 07 | `phase_07_audit.md` | Audit trail ve izlenebilirlik |
| 08 | `phase_08_expiry_alerts.md` | 7/3 gün SKT taraması ve uyarılar |
| 09 | `phase_09_staff_tasks.md` | Görev atama ve tamamlama |
| 10 | `phase_10_web_dashboard.md` | Yönetici web paneli |
| 11 | `phase_11_api_docs_tests.md` | API sözleşmesi ve test kapsamı |
| 12 | `phase_12_flutter_base.md` | Flutter temel mimarisi ve auth |
| 13 | `phase_13_mobile_scanner.md` | Barkod tarama ve saha akışı |
| 14 | `phase_14_notifications.md` | Uygulama içi/push bildirim |
| 15 | `phase_15_ocr_pos.md` | OCR ve POS entegrasyon keşfi |
| 16 | `phase_16_release_hardening.md` | Güvenlik, performans, yayın ve sunum |

## Faz çalışma protokolü
1. `GEMINI.md` ve ilgili `.agents/rules/*.md` kurallarını uygula.
2. Yalnızca aktif faz dosyasını ve doğrudan bağımlı kodu oku.
3. Önce kısa plan çıkar; onaylanmış kapsam dışında refactor yapma.
4. TODO kutularını iş bitince işaretle; test komutlarını çalıştır.
5. Faz sonunda değişen dosyaları, test sonuçlarını, riskleri ve sonraki fazı 5-10 maddede özetle.
6. Test başarısızsa faz tamamlandı sayılmaz.

**Token politikası:** Faz başına tek görev grubu; gereksiz repo taraması yok; büyük dosyaları baştan yazma yok; her fazın promptu dar kapsamlı tutulur.
