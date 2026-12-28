# Faz 15 | OCR Prototipi ve POS Sağlayıcı Keşfi

> **Durum Notu:** Bu doküman ve `apps.integrations` modülü keşif/prototip aşamasındadır.
> - OCR tarafı yalnızca metin/etiket önizleme prototipidir (`HeuristicOCRPrototypeAdapter`, `is_prototype=True`). Gerçek görüntü işleme motoru (Tesseract / Cloud Vision / ML Kit) bağlı değildir.
> - POS tarafı yalnızca sözleşme ve sandbox mutabakat akışıdır (`SandboxPOSAdapter`, `is_sandbox=True`). Gerçek kasa/POS sağlayıcısına bağlı değildir.

## 1. OCR Prototipi ve İnsan Doğrulama Sözleşmesi

### Akış
1. `POST /api/v1/integrations/ocr/drafts/` ham etiket metni (veya ileride görselden okunan metin) alır.
2. `HeuristicOCRPrototypeAdapter` barkod, LOT ve SKT adaylarını çıkarır; `OCRScanDraft` kaydını `PENDING_VERIFICATION` durumunda oluşturur. **Hiçbir koşulda otomatik `LotBatch` oluşturmaz.**
3. Personel (`STAFF` / `MANAGER` / `ADMIN`), `POST /api/v1/integrations/ocr/drafts/{id}/confirm/` ile doğrulanmış `lot_number`, `expiration_date`, `quantity`, `product`/`barcode` değerlerini gönderir. Sistem `intake_lot(...)` servisini çağırarak atomik parti kabulü ve `AuditLog` üretir.
4. Hatalı veya okunamayan taramalar `POST /api/v1/integrations/ocr/drafts/{id}/reject/` ile reddedilir.

### OCR Entegrasyon Riskleri
| Risk | Etki | Azaltım / Önlem |
|---|---|---|
| Tarih formatı belirsizliği (`05/06/2026` vb. AA/GG vs GG/AA) | Yanlış SKT ile FEFO sırasının bozulması | `is_prototype=True`, `requires_human_verification=True` zorunlu; personel onayı olmadan `LotBatch` oluşturulmaz. |
| Düşük ışık, kıvrımlı ambalaj veya silik baskı | Eksik/yanlış LOT veya barkod | Güven skoru ve uyarı listesi (`warnings`) UI'da gösterilir; reddetme (`reject`) akışı sunulur. |
| Aynı taslağın çift onaylanması | Mükerrer stok girişi | `confirm_ocr_draft` içinde `select_for_update()` + `PENDING_VERIFICATION` durum kontrolü. |
| Görsel boyut/PII sızıntısı | Depolama şişmesi veya gizlilik riski | Ham metin uzunluğu (`2000` karakter) sınırlandırılır; audit metadata hassas anahtarları temizler. |

## 2. POS Sağlayıcı Sözleşmesi ve Sandbox

### Sözleşme (`BasePOSAdapter` / `POSSaleEvent`)
- **Girdi:** `external_transaction_id`, `occurred_at` (ISO-8601), `lines: [{barcode, quantity}]`, opsiyonel HMAC-SHA256 imza doğrulaması (`verify_signature`).
- **Idempotency:** `(store, provider, external_transaction_id)` tekil kısıtı (`uq_pos_sync_store_provider_tx`). Aynı işlem kimliği tekrar gelirse stok tekrar düşülmez; mevcut kayıt `200 OK` ile döner.
- **FEFO Mutabakatı:** Her satır `fefo_stock_out(...)` servisini tek bir `@transaction.atomic` bloğunda çağırır. Satırlardan biri başarısız olursa (ör. yetersiz stok veya bilinmeyen barkod) tüm işlem geri alınır.
- **Yetkilendirme:** POS sandbox uçları `IsManagerOrAdmin` + `HasStoreAccess` ile korunur.

### POS Entegrasyon Riskleri
| Risk | Etki | Azaltım / Önlem |
|---|---|---|
| Webhook / ağ tekrarı (retry) | Çift stok düşümü | `(store, provider, external_transaction_id)` benzersiz anahtarı ile idempotent kontrol. |
| Kasa ile RafTakip stok uyuşmazlığı (negatif stok riski) | Satış onaylanamaması | `fefo_stock_out` negatif stoğu reddeder; canlı entegrasyonda "dead-letter / mutabakat uyarısı" kuyruğu gerekir. |
| İade / iptal (refund/void) olayları | Stok geri alım ihtiyacı | Canlı POS fazında ayrı `POS_RETURN` sözleşmesi ve ters hareket akışı tanımlanmalıdır. |
| Sağlayıcı kimlik doğrulama / sahte webhook | Yetkisiz stok düşümü | `BasePOSAdapter.verify_signature` ile HMAC doğrulaması ve `.env` gizli anahtar yönetimi. |
| Saat dilimi farkı | SKT gün sınırı kayması | `occurred_at` UTC saklanır; FEFO gün kontrolü mağazanın `store.timezone` ayarına göre yapılır. |

## 3. Kabul Testleri Matrisi

| Test ID | Senaryo | Beklenen Sonuç |
|---|---|---|
| `INT-OCR-01` | Taslak oluşturma (`ocr/drafts/`) | `PENDING_VERIFICATION` taslağı oluşur, `LotBatch` sayısı değişmez, `is_prototype=True`. |
| `INT-OCR-02` | İnsan doğrulaması ile onay (`confirm/`) | Taslak `CONFIRMED` olur, `intake_lot` ile `LotBatch` + `StockMovement` + `AuditLog` oluşur. |
| `INT-OCR-03` | Onaylı taslağı tekrar onaylama | `400 Bad Request` döner; mükerrer stok oluşmaz. |
| `INT-OCR-04` | Taslak reddetme (`reject/`) | Taslak `REJECTED` olur; stok değişmez, `OCR_DRAFT_REJECTED` audit kaydı oluşur. |
| `INT-OCR-05` | Farklı mağaza taslağına erişim | `403 Forbidden` / `404 Not Found` ile mağaza izolasyonu korunur. |
| `INT-POS-01` | Sandbox POS satışı (`pos/sandbox/sale/`) | `is_sandbox=True` kaydı oluşur; FEFO sırasıyla stok düşülür (`201 Created`). |
| `INT-POS-02` | Aynı `external_transaction_id` ile tekrar gönderim | Idempotent davranır (`200 OK`); stok ikinci kez düşülmez. |
| `INT-POS-03` | Çoklu satırda bir ürünün stoğu yetersizse | Transaction rollback; hiçbir satırdan stok düşülmez ve `POSSyncRecord` yazılmaz. |
| `INT-POS-04` | `STAFF` rolü ile POS sandbox çağrısı | `403 Forbidden` (yalnızca `MANAGER`/`ADMIN` yetkili). |
| `INT-POS-05` | HMAC imza doğrulaması (`SandboxPOSAdapter`) | Geçerli imza `True`, bozuk/boş imza `False`. |
