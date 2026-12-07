# Faz 05: Parti (LOT) Yönetimi ve Stok Kabulü
# Kapsam: LOT Bazlı Stok Girişi, Geçmiş SKT Engeli, Toplu Kabul (Bulk Intake)

> **Ön Koşul:** Faz 02, Faz 04  
> **Hedef:** PDF isterlerindeki "Aynı barkodun farklı tarihlerde gelen stoklarının parti/LOT bilgisiyle kaydedilmesi" özelliğinin backend tarafında tamamlanması.  
> **Token İpucu:** Sadece parti kabul ve parti listeleme uç noktalarına odaklanın.

---

## 🎯 Kriter Değerlendirmesi
- **Hocanın Kriteri:** Aynı barkoda ait yoğurtların 10 tanesinin tarihi 3 gün sonra, 20 tanesinin tarihi 10 gün sonra bitiyorsa bunların bağımsız partiler olarak sisteme kaydedilebilmesi.
- **Güvenlik:** Bugünden eski (geçmiş tarihli) SKT ile ürün girişinin validasyonla engellenmesi.
- **Hız/Performans:** Toplu parti girişinde `bulk_create` kullanımı.

---

## 📋 TODO Kontrol Listesi

- [ ] **5.1. Parti Kabul Validasyon Kuralları**
  - [ ] `expiration_date >= timezone.now().date()` kontrolü (Geçmiş tarihli bozuk ürün girişine izin verilmez).
  - [ ] `remaining_quantity == initial_quantity` kuralı (Yeni partide başlangıç ve kalan adet eşit olmalı).
  - [ ] Aynı ürün için aynı `lot_number` varsa reddetme veya hata bildirme.
- [ ] **5.2. Parti Serializer'ları (`apps/inventory/serializers.py`)**
  - [ ] `LotBatchCreateSerializer`: Ürün barkodu, parti no, SKT, adet ve birim maliyet.
  - [ ] `LotBatchListSerializer`: Ürün adı, kalan gün sayısı (`days_until_expiration`), dinamik durum etiketi (`ACTIVE`, `WARNING`, `CRITICAL`, `EXPIRED`).
- [ ] **5.3. Parti Kabul Servisi (`services/batch_service.py`)**
  - [ ] Tekil parti ekleme (`create_batch`).
  - [ ] Toplu parti ekleme (`bulk_create_batches`): Sevkiyat irsaliyesinden gelen 10+ partiyi tek bir DB transaksiyonu ile kaydetme.
  - [ ] Parti eklendiğinde otomatik `StockMovement(movement_type='IN_PURCHASE')` kaydı üretilmesi.
- [ ] **5.4. API Uç Noktaları**
  - [ ] `POST /api/v1/inventory/batches/`: Yeni parti kaydı oluşturma.
  - [ ] `GET /api/v1/inventory/batches/product/<barcode>/`: Bir ürüne ait tüm partilerin SKT sıralı listesi.
  - [ ] `GET /api/v1/inventory/batches/critical/`: SKT'si 7 gün ve daha az kalmış partilerin listesi.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 05'i kodluyoruz.
'phases/phase_05_lot_and_batch_management.md' dosyasını incele.
'backend/apps/inventory/' altında parti (LOT) kayıt serializer'larını, geçmiş SKT validasyonunu ve StockMovement bağlayıcı servisini yaz.
PDF'teki yoğurt örneğine uygun parti ayrıştırma mantığını eksiksiz işlet.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. Aynı barkoda sahip 2 farklı parti (biri 5 gün sonra, biri 20 gün sonra biten) sisteme eklenebilmeli ve bağımsız id'ler almalıdır.
2. Dünün tarihi ile SKT girilmek istendiğinde `400 Bad Request` ("Son kullanma tarihi geçmiş olamaz") dönmelidir.
