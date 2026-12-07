# Hız ve Performans Kuralları (Performance Rules)
# Kapsam: RafTakip PostgreSQL, Django API & Flutter

Bu doküman, yüksek hacimli market stok işlemlerinde sıfır gecikme ve optimum kaynak kullanımı kurallarını içerir.

---

## 1. Veritabanı ve İndeksleme Stratejisi (PostgreSQL)

1. **B-Tree İndeksler:**
   - `Product(barcode)`: Tekil (Unique) ve birincil arama indeksi.
   - `LotBatch(expiration_date, status)`: Süresi yaklaşan ürünleri sorgulayan cron ve liste istekleri için birleşik (composite) indeks.
   - `LotBatch(product_id, lot_number)`: Belirli bir ürünün parti sorguları için birleşik indeks.
   - `StockMovement(created_at, store_id)`: Tarihsel hareket raporları için indeks.
2. **N+1 Sorgu Önleme Politikası:**
   - Tüm ViewSet ve API sorgularında:
     - `ForeignKey` ve `OneToOne` ilişkiler için: `select_related('product', 'store', 'created_by')`
     - `ManyToMany` ve ters `ForeignKey` ilişkiler için: `prefetch_related('batches', 'tasks')`
   - Test aşamasında `django-assert-num-queries` ile sorgu sayıları sınırlandırılacaktır.
3. **FEFO (First-Expired, First-Out) Sıralaması:**
   - Stok partileri listelenirken ve satış anında otomatik düşülürken:
     `queryset.filter(status='ACTIVE', remaining_quantity__gt=0).order_by('expiration_date', 'id')`
   - Bu sorgu indeks üzerinde (`expiration_date`) çalışmalı, disk taraması yapmamalıdır.

---

## 2. Asenkron İşlemler ve Arka Plan Görevleri

1. **SKT Tarama Motoru:**
   - Her gece ve vardiya başlangıcında (günde 2 kez) çalışan SKT tarama mekanizması ana web thread'ini meşgul edemez.
   - Celery / Django-Q veya hafif `management command` + cron ile arka planda yürütülecektir.
   - 7 gün ve 3 gün kriterine uyan partiler tespit edilip toplu (bulk) olarak `Task` ve `Notification` kayıtları oluşturulacaktır (`bulk_create`).
2. **Toplu Veri İşleme (Bulk Operations):**
   - Tek tek `.save()` çağırmak yerine `bulk_create()` ve `bulk_update(fields=[...])` kullanılmalıdır.

---

## 3. Önbellekleme (Caching)

- **Redis Cache-Aside:**
  - Değişmeyen ürün katalog verisi (ürün adı, kategori, üretici) 1 saat süreyle Redis'te önbelleğe alınacaktır.
  - Anahtar formatı: `product:barcode:<barcode_no>`
  - Yeni parti eklendiğinde veya ürün güncellendiğinde ilgili anahtar anında geçersiz kılınacaktır (cache invalidation).

---

## 4. Flutter Mobil İstemci Optimizasyonu

1. **Kamera & Barkod Okuma:**
   - `mobile_scanner` kütüphanesinde `detectionTimeoutMs: 1000` veya debounce uygulanacaktır.
   - Kamera çözünürlüğü orta düzeyde (720p) tutulacak; aşırı yüksek çözünürlük pil tüketimini ve gecikmeyi artırır.
2. **State & Bellek:**
   - Liste görünümünde `ListView.builder` ile tembel yükleme (lazy loading) yapılacaktır.
   - Gereksiz widget rebuild'leri önlemek için `const` constructor'lar kullanılmalıdır.
