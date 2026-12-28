# RafTakip — Market SKT ve LOT Bazlı Stok Takip Sistemi

**RafTakip**, market ve perakende mağazalarında ürünlerin **barkod, LOT/parti, son kullanma tarihi (SKT) ve adet** bilgilerini birlikte izleyen web ve mobil destekli stok takip sistemidir.

---

## Problem ve Çözüm

### Problem
Aynı barkoda sahip ürünler mağazaya farklı tarihlerde ve farklı partiler (LOT) halinde gelir. Yalnızca ürün adı, barkod ve toplam stok adedi tutmak; hangi partinin raftan önce çıkması gerektiğini göstermez. Yoğun mağazalarda rafların elle kontrolü zaman alır, SKT'si yaklaşan ürünler gözden kaçar ve fire/imha kayıpları artar.

### Çözüm
- **LOT / Parti Bazlı İzleme:** Her ürün teslimatı ayrı bir parti, gelen adet, kalan adet ve SKT ile kaydedilir.
- **Deterministik FEFO Çıkışı:** Stok çıkışı her zaman `expiration_date ASC, received_at ASC, id ASC` sırasıyla en yakın SKT'li aktif partiden otomatik yapılır; eşzamanlı işlemlerde veritabanı kilidiyle negatif stok engellenir.
- **7 / 3 Gün SKT Uyarı Motoru:** Mağaza yapılandırmasına göre varsayılan 7 gün kala **Uyarı**, 3 gün kala **Kritik** alarm üretilir; SKT'si geçmiş partiler satışa uygun aktif stoktan ayrılır.
- **Görev Yönetimi & Denetim İzi:** Yöneticiler personele raf kontrolü, indirim veya toplama görevi atar; tüm stok ve görev hareketleri `AuditLog` ile kayıt altına alınır.

---

## Hedef Kitle

- **Birincil:** Market yöneticileri, mağaza müdürleri, reyon çalışanları ve stok kabul personeli.
- **İkincil:** Birden fazla şubesi/mağazası bulunan küçük ve orta ölçekli perakende işletmeleri.

---

## Temel Özellikler

- **Rol Bazlı Yetkilendirme (RBAC):** `ADMIN`, `MANAGER` ve `STAFF` rolleri için sunucu tarafında doğrulanan JWT (mobil) ve oturum (web) yetkilendirmesi.
- **Yönetici Web Paneli:** Django Templates + HTMX + Bootstrap 5 ile SKT risk özeti, LOT kabulü, FEFO çıkışı, fire/düzeltme, görev yönetimi ve CSV dışa aktarım (`/reports/expiry-waste.csv`).
- **Flutter Saha Uygulaması:** Kamera ile barkod tarama (`mobile_scanner`), kamera yoksa manuel barkod girişi, hızlı LOT kabulü, FEFO stok çıkışı ve yetkili kullanıcılar için Fire/Düzelt işlemi.
- **REST API & Dokümantasyon:** `/api/v1/` altında OpenAPI 3 şeması, Swagger UI (`/api/v1/docs/`) ve ReDoc (`/api/v1/redoc/`).
- **Entegrasyon Hazırlığı:** Bildirim (`notifications`) ile OCR/POS adaptörleri (`integrations`) için genişletilebilir servis katmanı.

---

## Teknoloji Yığını

| Katman | Teknoloji |
|---|---|
| **Backend & API** | Python 3.14, Django 5.2 LTS, Django REST Framework 3.18, SimpleJWT, `drf-spectacular` |
| **Web Arayüzü** | Django Templates, HTMX 2.0, Bootstrap 5.3 |
| **Mobil Uygulama** | Flutter 3.50 (Dart 3.14), Riverpod 3, Dio 5, `mobile_scanner` 7, `flutter_secure_storage` |
| **Veritabanı & Önbellek** | PostgreSQL 18.7, Redis 8.4 (yerel geliştirme için opsiyonel SQLite desteği) |
| **Konteyner & Kalite** | Docker Compose, `pytest`, `pytest-django`, `ruff` |

---

## Proje Yapısı

```text
RafTakip/
├── backend/                  # Django backend, REST API ve Web Yönetici Paneli
│   ├── apps/
│   │   ├── accounts/         # Kullanıcı modeli, JWT auth ve rol izinleri
│   │   ├── stores/           # Mağaza yapılandırması ve SKT eşik günleri
│   │   ├── catalog/          # Kategori, ürün ve barkod arama
│   │   ├── inventory/        # LOT kabulü, atomik FEFO çıkışı, SKT tarama ve uyarılar
│   │   ├── audit/            # Değişmez denetim izi (AuditLog)
│   │   ├── tasks/            # Personel görev atama ve durum akışı
│   │   ├── notifications/    # Uygulama içi bildirimler
│   │   ├── integrations/     # OCR / POS keşif ve adaptör altyapısı
│   │   ├── web/              # Yönetici web paneli (Templates + HTMX)
│   │   └── core/             # Sağlık kontrolleri (/health, /ready), OpenAPI ve seed_demo_data
│   ├── config/               # Django ayarları (base, local, test, prod) ve URL yönlendirme
│   └── docs/                 # Yayın kontrol listesi, demo senaryosu ve OCR/POS keşif notları
├── mobile/                   # Flutter mobil uygulaması (Android & Web)
│   ├── lib/                  # Auth, barkod tarayıcı ve hızlı stok işlemleri
│   └── test/                 # Flutter birim ve widget testleri
├── phases/                   # 16 fazlık geliştirme yol haritası ve kabul kriterleri
├── docker-compose.yml        # PostgreSQL, Redis ve Django servis tanımı
├── .env.example              # Örnek ortam değişkenleri
├── KULLANIM_KILAVUZU.md      # Detaylı son kullanıcı ve operatör kılavuzu
└── ROADMAP.md                # Faz indeksi ve çalışma protokolü
```

---

## Hızlı Başlangıç

### 1. Docker Compose ile Çalıştırma (Önerilen)

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec backend python manage.py seed_demo_data
```

Servisler ayağa kalktığında:
- **Web Paneli:** `http://localhost:8000/`
- **Django Admin:** `http://localhost:8000/admin/`
- **Swagger API Dokümantasyonu:** `http://localhost:8000/api/v1/docs/`

### 2. Yerel Ortamda (Docker olmadan SQLite ile)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
$env:DJANGO_SETTINGS_MODULE="config.settings.local"
$env:DJANGO_USE_SQLITE="1"
.\.venv\Scripts\python manage.py migrate --noinput
.\.venv\Scripts\python manage.py seed_demo_data
.\.venv\Scripts\python manage.py runserver 0.0.0.0:8000
```

### 3. Flutter Mobil Uygulama & APK Derleme

```bash
cd mobile
flutter pub get
flutter test
# Gerçek Android cihazda aynı Wi-Fi üzerinden test etmek için:
flutter build apk --release --dart-define=API_BASE_URL=http://<BILGISAYAR_IP>:8000/api/v1
```

---

## Demo Hesapları ve Örnek Barkodlar

`seed_demo_data` komutu `DEMO-01` (**RafTakip Demo Market**) mağazasını ve aşağıdaki kullanıcıları oluşturur (**varsayılan parola:** `DemoPass123!`):

| Kullanıcı Adı | Rol | Kullanım Alanı |
|---|---|---|
| `demo_admin` | `ADMIN` | Tüm sistem yönetimi, Django Admin, Web Paneli ve Mobil Uygulama |
| `demo_manager` | `MANAGER` | Mağaza Web Paneli (`/dashboard/`, `/inventory/`, `/tasks/`) ve Mobil Uygulama |
| `demo_staff` | `STAFF` | Web'de Görevler (`/tasks/`), Mobilde barkod tarama ve hızlı stok işlemleri |

Örnek demo barkodları: `8690000000017` (*Gunluk Sut 1L*), `8690000000024` (*Suzme Yogurt 500g*), `8690000000031` (*Tam Bugday Biskuvi*).

---

## Test ve Kalite Kontrolleri

```bash
# Backend testleri ve lint
cd backend
pytest -q
ruff check .

# Mobil analiz ve testler
cd ../mobile
flutter analyze
flutter test
```

Detaylı ekran anlatımları ve adım adım kullanım senaryoları için [KULLANIM_KILAVUZU.md](KULLANIM_KILAVUZU.md) dosyasına bakabilirsiniz.
