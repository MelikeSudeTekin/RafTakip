# RafTakip | Sunum ve Demo Senaryosu (Faz 16)

## Ön Hazırlık
1. Servisleri başlat:
   ```bash
   docker compose up -d --build
   ```
2. Demo verisini yükle (idempotent):
   ```bash
   cd backend
   python manage.py seed_demo_data
   ```
   Oluşturulan demo mağaza: `DEMO-01`
   Oluşturulan demo kullanıcılar: `demo_admin`, `demo_manager`, `demo_staff` (yerel seed komutu çıktısındaki kimlik bilgileriyle).

## Canlı Sunum Akışı (5-7 Dakika)
1. **Sağlık & API Sözleşmesi:**
   - `GET /api/v1/health/` ve `GET /api/v1/ready/` uçlarının `200` döndüğünü göster.
   - `/api/v1/docs/` üzerinden Swagger UI ile API uçlarını tanıt.
2. **Yönetici Web Paneli (`/dashboard/`):**
   - `demo_manager` ile giriş yap; kritik (<=3 gün) ve yaklaşan (<=7 gün) SKT uyarı özetlerini göster.
3. **Barkod & LOT Kabulü:**
   - `/api/v1/catalog/products/lookup/` veya mobil tarama akışından ürün bul, `/api/v1/inventory/lots/intake/` ile yeni LOT kabulü yap.
4. **Atomik FEFO Stok Çıkışı:**
   - `/api/v1/inventory/fefo-out/` ile stok düşümü yap; en yakın SKT'li LOT'un önce düştüğünü ve `audit` kaydının oluştuğunu göster.
5. **SKT Taraması & Personel Görevi:**
   - Yaklaşan SKT uyarısından personele görev atama ve `demo_staff` tarafından görevin tamamlanması akışını göster.
6. **OCR & POS Entegrasyon Yol Haritası:**
   - [ocr_pos_discovery.md](ocr_pos_discovery.md) belgesindeki sonraki faz entegrasyon mimarisini özetle.
