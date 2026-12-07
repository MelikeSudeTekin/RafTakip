# Faz 06: FEFO (First-Expired, First-Out) Stok Çıkış Motoru
# Kapsam: Akıllı Stok Düşme, Concurrency Koruması, Fire ve Satış Çıkışı

> **Ön Koşul:** Faz 02, Faz 05  
> **Hedef:** Satış veya imha işlemlerinde son kullanma tarihi en yakın olan partiden başlayarak stok düşen akıllı motorun kodlanması.  
> **Token İpucu:** `/plan` komutu ile FEFO algoritmasının matematiksel adımlarını teyit ettikten sonra kodlamaya geçin.

---

## 🎯 Kriter Değerlendirmesi
- **Hız/Performans:** Atomik veritabanı kilitlemesi (`select_for_update`), eşzamanlı satışlarda stok eksiye düşme hatasını (race condition) sıfıra indirme.
- **Hocanın Kriteri:** Rafta önce bozulacak ürünün sistem tarafından önceliklendirilmesi (FEFO standardı).
- **Güvenlik:** Yetersiz stok durumunda transaksiyonun geri alınması (Rollback).

---

## 📋 TODO Kontrol Listesi

- [ ] **6.1. FEFO Çekirdek Algoritması (`services/fefo_engine.py`)**
  - [ ] Fonksiyon: `deduct_stock_fefo(product_id, quantity, movement_type, reference_no, user)`
  - [ ] Adım 1: İlgili ürünün `status in ['ACTIVE', 'WARNING', 'CRITICAL']` ve `remaining_quantity > 0` olan partilerini getir:
    - `.select_for_update()` ile satırları kilitle.
    - `.order_by('expiration_date', 'id')` ile tarihi en yakın olanı ilk sıraya al.
  - [ ] Adım 2: Toplam kalan stok adedini kontrol et. Eğer `total_remaining < quantity` ise `InsufficientStockError` fırlat.
  - [ ] Adım 3: Döngüyle partilerden düş:
    - İhtiyaç duyulan miktar o partinin stoğundan az veya eşitse: partiden düş, partiyi kaydet, döngüyü kır.
    - İhtiyaç o partiden fazlaysa: o partiyi tamamen bitir (`remaining_quantity=0, status='DEPLETED'`), kalan miktarla bir sonraki partiye geç.
  - [ ] Adım 4: Etkilenen her parti için `StockMovement` kaydı oluştur.
- [ ] **6.2. Satış ve Çıkış API Uç Noktaları (`views.py`)**
  - [ ] `POST /api/v1/inventory/stock-out/`:
    - Parametreler: `barcode`, `quantity`, `movement_type` (`OUT_SALE` veya `OUT_WASTE_EXPIRED`), `note`.
    - Dönen Yanıt: Hangi partilerden kaçar adet düşüldüğü dökümü (`affected_batches`).
- [ ] **6.3. Concurrency ve Eşzamanlılık Testleri**
  - [ ] Aynı anda gelen iki farklı stok düşme isteğinin veritabanı kilidiyle sıraya konmasının teyit edilmesi.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 06'dayız.
'phases/phase_06_fefo_stock_engine.md' dosyasındaki FEFO algoritmasını incele.
'backend/apps/inventory/services/fefo_engine.py' dosyasını oluştur.
select_for_update() kullanarak race condition'ı engelle ve en yakın SKT'li partiden başlayarak stok düşen mantığı kodla.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. Barkod X için SKT'si 3 gün kalan partide 5 adet, SKT'si 15 gün kalan partide 10 adet varken 7 adet stok düşüldüğünde; ilk partiden 5 adet (kalan 0, durumu DEPLETED), ikinci partiden 2 adet (kalan 8) düşülmelidir.
