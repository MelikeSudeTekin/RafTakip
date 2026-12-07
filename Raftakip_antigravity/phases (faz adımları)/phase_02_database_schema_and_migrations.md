# Faz 02: Veritabanı Şeması, Modeller & İndeksler
# Kapsam: PostgreSQL Tabloları, Django Modelleri, Composite İndeksler

> **Ön Koşul:** Faz 01  
> **Hedef:** Tüm ilişkisel veritabanı şemasının, veri bütünlüğü kısıtlarının ve yüksek performanslı B-Tree indekslerinin tanımlanması.  
> **Token İpucu:** Tüm modelleri tek bir seferde oluşturmak yerine önce temel katalog modellerini, ardından parti ve hareket modellerini oluşturun.

---

## 🎯 Kriter Değerlendirmesi
- **Güvenlik:** Barkod ve parti alanlarında katı regex kısıtları, UUID birincil anahtarlar (ID enumeration saldırılarını önler).
- **Hız/Performans:** `(barcode)`, `(expiration_date, status)` ve `(product, lot_number)` birleşik (composite) indeksleri.
- **Hocanın Kriteri:** Aynı barkoda ait farklı parti (LOT) ve SKT verilerinin ayrıştırılması.

---

## 📋 TODO Kontrol Listesi

- [ ] **2.1. Katalog Uygulaması (`apps/catalog`)**
  - [ ] `Category` Modeli:
    - `id` (AutoField)
    - `name` (CharField, max_length=100)
    - `code` (SlugField, unique=True)
    - `warning_days` (PositiveIntegerField, default=7)
    - `critical_days` (PositiveIntegerField, default=3)
  - [ ] `Product` Modeli:
    - `id` (UUIDField, primary_key=True, default=uuid4)
    - `barcode` (CharField, max_length=32, unique=True, db_index=True) -> EAN-13 / EAN-8 formatı
    - `name` (CharField, max_length=255)
    - `brand` (CharField, max_length=100, blank=True)
    - `category` (ForeignKey -> Category, on_delete=PROTECT)
    - `unit` (CharField, choices: ADET, KG, LT)
    - `min_stock_level` (PositiveIntegerField, default=5)
- [ ] **2.2. Envanter ve Parti Uygulaması (`apps/inventory`)**
  - [ ] `LotBatch` Modeli (Sistemin Kalbi):
    - `id` (UUIDField, primary_key=True, default=uuid4)
    - `product` (ForeignKey -> Product, related_name='batches')
    - `lot_number` (CharField, max_length=64) -> Örn: "LOT-20261103-01"
    - `expiration_date` (DateField, db_index=True)
    - `received_date` (DateField, auto_now_add=True)
    - `initial_quantity` (PositiveIntegerField)
    - `remaining_quantity` (PositiveIntegerField)
    - `unit_cost` (DecimalField, max_digits=10, decimal_places=2, null=True)
    - `status` (CharField, choices: `ACTIVE`, `WARNING`, `CRITICAL`, `EXPIRED`, `DEPLETED`, `DISPOSED`, default=`ACTIVE`)
  - [ ] Model Düzeyinde Kısıtlar (Constraints & Indexes):
    - `UniqueConstraint(fields=['product', 'lot_number'], name='unique_product_lot')`
    - `models.Index(fields=['expiration_date', 'status'], name='idx_batch_exp_status')`
- [ ] **2.3. Stok Hareketleri Modeli (`StockMovement`)**
  - [ ] `id` (UUIDField, primary_key=True)
  - [ ] `lot_batch` (ForeignKey -> LotBatch, related_name='movements')
  - [ ] `movement_type` (Choices: `IN_PURCHASE`, `OUT_SALE`, `OUT_WASTE_EXPIRED`, `OUT_DAMAGED`, `ADJUSTMENT`)
  - [ ] `quantity` (IntegerField)
  - [ ] `reference_no` (CharField, blank=True) -> Fatura no veya Kasa fiş no
  - [ ] `created_at` (DateTimeField, auto_now_add=True)
- [ ] **2.4. Migrasyonların Oluşturulması ve Doğrulanması**
  - [ ] `python manage.py makemigrations` komutunun çalıştırılması.
  - [ ] `python manage.py migrate` ile PostgreSQL tablolarının oluşturulması.
  - [ ] İndekslerin PostgreSQL içinde doğrulanması (`\d inventory_lotbatch`).

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 02'ye geçtik.
'phases/phase_02_database_schema_and_migrations.md' gereksinimlerini oku.
Lütfen 'backend/apps/catalog/models.py' ve 'backend/apps/inventory/models.py' dosyalarını oluştur.
UUID primary key, EAN-13 regex validasyonu ve belirtilen composite indeksleri ekle.
Sadece model kodlarını üret.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. PostgreSQL içinde tablolar ve composite index'ler eksiksiz oluşmalı.
2. Aynı barkod ve aynı LOT numarasına sahip ikinci bir kayıt girildiğinde DB kısıtı (UniqueConstraint) hata fırlatmalıdır.
