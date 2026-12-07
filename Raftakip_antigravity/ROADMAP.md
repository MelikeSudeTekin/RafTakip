# RafTakip - Master Yol Haritası (Sprint & Faz İndeksi)
## Akıllı Son Kullanma Tarihi ve Stok Takip Sistemi

> **Hocanın Kriterleri:** Güvenlik | Hız & Performans | UI/UX Kullanıcı Deneyimi | Token Dostu Yol Haritası | Modern Şablon  
> **Mimari:** Modüler Dosya Başına Faz Mimarisi (Single File Per Phase)  
> **Toplam Faz Sayısı:** 16 Kapsamlı ve Bağımsız Faz  

---

## 💡 Neden Her Faz Ayrı Bir Dosyada? (Token-Dostu Mimari)

Geleneksel tek bir devasa yol haritası (monolithic roadmap) dosyası, Antigravity ile çalışırken her turda binlerce token tüketir ve modelin odağını dağıtır. 

**RafTakip** projesinde her faz bağımsız bir Markdown dosyası olarak `phases/` klasöründe yer alır:
1. **Sıfır Halüsinasyon:** Antigravity'ye sadece çalışacağınız fazın dosyasını verirsiniz. Model diğer 15 fazın detaylarıyla bağlamını (context) kirletmez.
2. **Kademeli Yükleme (Progressive Loading):** Her dosya Antigravity'nin 24 KB per-file sınırının altındadır.
3. **Kendi Kendini Doğrulayan Promptlar:** Her faz dosyasının altında o adıma özel hazır kopyala-yapıştır prompt şablonu ve Kabul Kriterleri (DoD) bulunur.
4. **Adım Adım İlerleme:** Bir faz bittiğinde `/compact` komutu ile geçmiş temizlenir ve sıradaki faz dosyasına geçilir.

---

## 🗺️ 16 Aşamalı Master Faz Tablosu ve Doğrudan Bağlantılar

| Faz No | Dosya Bağlantısı | Kapsam & Temel Çıktı | İlgili Kriter |
| :---: | :--- | :--- | :--- |
| **01** | [`phase_01_project_setup_and_tooling.md`](./phases/phase_01_project_setup_and_tooling.md) | Docker Compose, PostgreSQL 16, Redis 7, Django DRF & Flutter Kurulumu | Modern Şablon |
| **02** | [`phase_02_database_schema_and_migrations.md`](./phases/phase_02_database_schema_and_migrations.md) | PostgreSQL Tabloları, LotBatch, Product, Composite İndeksler | Hız & Veri Bütünlüğü |
| **03** | [`phase_03_authentication_and_rbac.md`](./phases/phase_03_authentication_and_rbac.md) | JWT Auth, Rol Bazlı İzinler (Admin, Müdür, Personel), Token Rotation | Güvenlik (OWASP) |
| **04** | [`phase_04_product_catalog_and_caching.md`](./phases/phase_04_product_catalog_and_caching.md) | EAN-13 Checksum Doğrulama, Redis Cache-Aside Önbellek | Hız & Performans |
| **05** | [`phase_05_lot_and_batch_management.md`](./phases/phase_05_lot_and_batch_management.md) | Aynı Barkodda Farklı LOT/Parti Ayrıştırma, Geçmiş SKT Engeli | Çekirdek İster (PDF) |
| **06** | [`phase_06_fefo_stock_engine.md`](./phases/phase_06_fefo_stock_engine.md) | FEFO (First-Expired, First-Out) Stok Çıkış Motoru, Race Condition Koruması | Çekirdek İster (PDF) |
| **07** | [`phase_07_audit_trail_and_compliance.md`](./phases/phase_07_audit_trail_and_compliance.md) | Değişmez Denetim İzi (AuditLog), JSON Diff, Kim-Ne Zaman-Ne Yaptı | Güvenlik & Denetim |
| **08** | [`phase_08_expiration_engine_and_cron.md`](./phases/phase_08_expiration_engine_and_cron.md) | Otomatik SKT Tarama Motoru, 7 Gün Sarı / 3 Gün Kırmızı Kuralı, Cron | Hız & Otomasyon |
| **09** | [`phase_09_task_assignment_and_workflow.md`](./phases/phase_09_task_assignment_and_workflow.md) | Personel Görev Motoru (`StaffTask`), Öne Al / İndirime Al / Raftan Ayır | UI/UX & İş Akışı |
| **10** | [`phase_10_push_notifications.md`](./phases/phase_10_push_notifications.md) | Firebase Cloud Messaging (FCM), Sesli/Titreşimli Acil Durum Bildirimleri | Kullanıcı Deneyimi |
| **11** | [`phase_11_flutter_mobile_architecture_and_auth.md`](./phases/phase_11_flutter_mobile_architecture_and_auth.md) | Flutter 3.x, Feature-First Mimari, Riverpod, Secure Storage | Güvenlik & Mimari |
| **12** | [`phase_12_flutter_barcode_scanner_and_ux.md`](./phases/phase_12_flutter_barcode_scanner_and_ux.md) | `mobile_scanner`, Dokunsal (Haptic) Geri Bildirim, 🟢🟡🔴⚫ Renk Kodları | UI/UX & Ergonomi |
| **13** | [`phase_13_flutter_staff_task_and_quick_intake.md`](./phases/phase_13_flutter_staff_task_and_quick_intake.md) | Personel Mobil Görev Tamamlama Ekranı, Rafta Hızlı Parti Girişi Modalı | UI/UX & Saha Hızı |
| **14** | [`phase_14_manager_web_dashboard.md`](./phases/phase_14_manager_web_dashboard.md) | Yönetici Web Paneli, KPI Metrik Kartları, SKT Risk Isı Haritası, Fire Analizi | Yönetici Deneyimi |
| **15** | [`phase_15_pos_integration_and_ocr_vision.md`](./phases/phase_15_pos_integration_and_ocr_vision.md) | Kasa/POS Webhook Satış Entegrasyonu, Ambalajdan OCR Tarih Okuma | İleri Vizyon (PDF) |
| **16** | [`phase_16_testing_performance_and_security_audit.md`](./phases/phase_16_testing_performance_and_security_audit.md) | PyTest Suite, Locust 100 Kullanıcı Yük Testi (<80ms), Bandit Güvenlik, Sunum | Tamlık & Teslimat |

---

## 🚀 Antigravity İle Geliştirme Akışı (3 Basit Kural)

1. **Adım Seçin:** Yukarıdaki listeden sıradaki faz dosyasını açın (Örn: `phases/phase_01_project_setup_and_tooling.md`).
2. **Promptu İletin:** Dosyanın sonundaki hazır "Antigravity Token-Dostu Prompt Şablonu" metnini kopyalayıp sohbete yapıştırın.
3. **Context Temizleyin:** Fazın testleri geçip tamamlandığında sohbet çubuğuna `/compact` yazarak bağlamı sıfırlayın ve sonraki faza geçin.
