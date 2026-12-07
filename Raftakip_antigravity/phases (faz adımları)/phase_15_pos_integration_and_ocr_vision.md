# Faz 15: Kasa/POS Entegrasyonu, OCR Tarih Okuma & İndirim Motoru
# Kapsam: POS Webhook API, Kamera ile Ambalajdan OCR SKT Okuma, Dinamik İndirim Önerisi

> **Ön Koşul:** Faz 06, Faz 12  
> **Hedef:** PDF Bölüm 8'de belirtilen ileri seviye vizyon isterlerinin (Kasa/POS satışı ile FEFO entegrasyonu, OCR ile ambalajdan otomatik tarih okuma ve dinamik indirim önerisi) prototiplenmesi.  
> **Token İpucu:** Bu aşamada önce POS API'sini, ardından bağımsız olarak OCR servis modülünü yazdırın.

---

## 🎯 Kriter Değerlendirmesi
- **Hocanın Kriteri (PDF Madde 8):**
  - "Gerçek market kasa/POS sistemleriyle entegrasyon yapılarak satışların stoktan otomatik düşürülmesi."
  - "Kamera ile ambalaj üzerindeki son kullanma tarihinin otomatik okunması ve çalışanın yalnızca doğrulama yapması."
  - "Tarihi yaklaşan ve satışı hâlâ uygun olan ürünler için indirim önerisi sunulması."
- **Güvenlik:** POS uç noktalarında API Key / HMAC imza doğrulaması ile yetkisiz satış bildirimlerinin engellenmesi.
- **UI/UX:** OCR okumasında kameranın algıladığı tarihin personele onaylatılması (Human-in-the-loop).

---

## 📋 TODO Kontrol Listesi

- [ ] **15.1. POS / Kasa Satış Entegrasyon API'si (`apps/pos_integration/`)**
  - [ ] `POST /api/v1/pos/sale-webhook/`:
    - Header: `X-POS-Signature` veya `X-API-KEY`.
    - Payload: `[{"barcode": "8690504012345", "quantity": 2, "pos_id": "KASA-01", "receipt_no": "F-89412"}]`.
    - İş Mantığı: Gelen her satış kalemi için FEFO motorunu (`deduct_stock_fefo`) çağırarak en yakın SKT'li partiden otomatik stok düşme.
    - Dönen Yanıt: Satışın onaylandığı ve etkilenen LOT numaralarının dökümü.
- [ ] **15.2. Kamera ile OCR Son Kullanma Tarihi Okuma (Flutter / ML Kit)**
  - [ ] `google_mlkit_text_recognition` entegrasyonu.
  - [ ] Tarih Deseni Regex Algoritması (`core/utils/date_ocr_parser.dart`):
    - `(TETT|SKT|ST)[\s.:]*(\d{2})[./\-](\d{2})[./\-](\d{4}|\d{2})`
    - `(\d{2})[./\-](\d{2})[./\-](\d{4})` (Örn: 15.08.2026, 05/12/26).
  - [ ] Çalışan Doğrulama Arayüzü:
    - Kamera ambalajdaki tarihi algıladığında ekranda "Algılanan Tarih: 15.08.2026 - Onaylıyor musunuz?" popup'ı gösterir.
    - Çalışan tek tıkla "Onayla" diyerek parti kaydını tamamlar veya gerekirse tarihi elle düzeltir.
- [ ] **15.3. Dinamik İndirim Öneri Motoru (`services/discount_engine.py`)**
  - [ ] SKT'sine az kalmış ürünlerde fireyi önlemek için kural tabanlı indirim tavsiyesi:
    - 3 gün kala ve stok > 10 adet ise: **%25 İndirim** tavsiyesi.
    - 2 gün kala ve stok > 5 adet ise: **%40 İndirim** tavsiyesi.
    - 1 gün kala: **%60 Sarı Etiket İndirimi** tavsiyesi.
  - [ ] Yönetici paneline "İndirim Önerileri" bildirim kartı düşürme.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 15'i uygulayacağız.
'phases/phase_15_pos_integration_and_ocr_vision.md' dosyasını incele.
'backend/apps/pos_integration/' altında POS satış webhook'unu yaz.
Gelen satış kalemlerini Faz 06'daki FEFO motoruna yönlendirerek stok partilerinden otomatik düşür.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. POS webhook'una gönderilen satış isteği, en yakın SKT'li partiden stoğu düşmeli ve `OUT_SALE` hareket kaydı oluşturmalıdır.
2. OCR regex parser'ı `TETT: 24.11.2026` metninden `2026-11-24` tarihini doğru parse edebilmelidir.
