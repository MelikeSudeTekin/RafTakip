# Faz 04: Ürün Kataloğu, Barkod Doğrulama & Redis Önbellek
# Kapsam: Ürün/Kategori CRUD, EAN-13 Validatörü, Cache-Aside Mimarisi

> **Ön Koşul:** Faz 02, Faz 03  
> **Hedef:** Barkod taramalarında mikro-saniye seviyesinde yanıt veren, Redis ile önbelleğe alınmış ürün kataloğu servisinin geliştirilmesi.  
> **Token İpucu:** Sadece `apps/catalog` dizini ile çalışın.

---

## 🎯 Kriter Değerlendirmesi
- **Hız/Performans:** Redis Cache-Aside deseni ile sık sorgulanan barkodların doğrudan bellekten (RAM) döndürülmesi (<5ms yanıt).
- **Güvenlik:** EAN-13 kontrol basamağı (checksum) algoritması ile sahte barkodların engellenmesi.
- **Modern Şablon:** Standart RESTful ViewSet, `drf-spectacular` şema anotasyonları.

---

## 📋 TODO Kontrol Listesi

- [ ] **4.1. Barkod Algoritması ve Validatörü (`validators.py`)**
  - [ ] EAN-13 kontrol basamağı doğrulama fonksiyonu:
    - İlk 12 hanenin ağırlıklı toplamı ve mod 10 algoritması.
    - Geçersiz barkod girişlerinde `serializers.ValidationError("Geçersiz EAN-13 barkod formatı.")` fırlatılması.
- [ ] **4.2. Katalog Serializer'ları (`serializers.py`)**
  - [ ] `CategorySerializer`: Kategori adı, kodu, eşik günleri.
  - [ ] `ProductSerializer`: Barkod, isim, kategori detayları, toplam aktif parti adedi (read-only hesaplanan alan).
- [ ] **4.3. Redis Cache Servis Katmanı (`services/cache_service.py`)**
  - [ ] `get_cached_product(barcode)`:
    - Redis'te `product:barcode:<barcode>` anahtarını kontrol et.
    - Varsa JSON'dan serialize edip döndür (Cache Hit).
    - Yoksa veritabanından getir, Redis'e 3600 saniye (1 saat) TTL ile yaz (Cache Miss).
  - [ ] `invalidate_product_cache(barcode)`:
    - Ürün güncellendiğinde veya silindiğinde önbellek anahtarını temizle.
- [ ] **4.4. API ViewSet ve Uç Noktaları (`views.py`)**
  - [ ] `GET /api/v1/catalog/products/barcode/<barcode>/`: Barkod ile hızlı ürün sorgusu (Önbellekli).
  - [ ] `POST /api/v1/catalog/products/`: Yeni ürün tanımı (Sadece Yönetici yetkisinde).
  - [ ] `GET /api/v1/catalog/categories/`: Kategori listesi.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 04'ü uyguluyoruz.
'phases/phase_04_product_catalog_and_caching.md' gereksinimlerini oku.
'backend/apps/catalog/' altında EAN-13 checksum validatörünü, Category/Product ViewSet'lerini ve Redis Cache-Aside servisini oluştur.
Hız kriterine uygun olarak cache hit/miss mantığını işlet.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. Geçersiz bir barkod numarası (örn: `123456`) girildiğinde validatör hata vermeli.
2. Barkod ile sorgu yapıldığında ikinci istekte Redis loglarında cache hit gözlemlenmeli ve yanıt süresi < 10ms olmalıdır.
