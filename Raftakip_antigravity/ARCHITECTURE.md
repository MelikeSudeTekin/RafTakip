# RafTakip - Sistem Mimarisi ve Tasarım Dokümanı (ARCHITECTURE.md)

Bu doküman; RafTakip sisteminin mimari bileşenlerini, veri modellerini, FEFO (First-Expired, First-Out) stok mantığını ve uçtan uca veri akışını gösterir.

---

## 1. Yüksek Seviye Sistem Mimarisi

```mermaid
flowchart TD
    subgraph ClientLayer["İstemci Katmanı (Clients)"]
        Mobile["📱 Mobil Uygulama (Flutter)<br/>- Reyon Personeli<br/>- Barkod Okuyucu / Kamera<br/>- Görev Tamamlama"]
        WebDashboard["💻 Web Yönetici Paneli<br/>- Mağaza Müdürü<br/>- SKT Risk Isı Haritası<br/>- Fire & Performans Raporları"]
    end

    subgraph APILayer["API & Güvenlik Katmanı"]
        Nginx["Nginx Reverse Proxy / SSL"]
        RateLimit["Rate Limiting & CORS"]
        JWTAuth["JWT Kimlik Doğrulama & RBAC"]
    end

    subgraph ServiceLayer["Uygulama Katmanı (Django REST Framework)"]
        BarcodeService["Barkod & Katalog Servisi"]
        FEFOService["FEFO Stok Düşme & LOT Motoru"]
        TaskService["Görev & Personel Atama"]
        AuditService["Değişmez Denetim İzi (AuditLog)"]
    end

    subgraph WorkerLayer["Asenkron & Arka Plan İşlemleri"]
        CeleryWorker["⏰ Celery / Cron Worker<br/>- Günlük 2x SKT Taraması<br/>- Otomatik Uyarı Üretimi"]
        FCMService["🔔 Push Bildirim Motoru (FCM)"]
    end

    subgraph DataLayer["Veri Katmanı"]
        Postgres[(PostgreSQL 16 DB<br/>Parti, Ürün, Görev, Log)]
        Redis[(Redis 7 Cache<br/>Ürün Bilgisi, Oturum)]
    end

    Mobile -->|HTTPS / REST API| Nginx
    WebDashboard -->|HTTPS / REST API| Nginx
    Nginx --> RateLimit --> JWTAuth
    JWTAuth --> ServiceLayer

    BarcodeService <--> Redis
    ServiceLayer <--> Postgres
    CeleryWorker --> Postgres
    CeleryWorker --> FCMService
    FCMService -.->|Push Uyarı| Mobile
```

---

## 2. FEFO (First-Expired, First-Out) Stok Akış Şeması

Aynı barkoda sahip farklı son kullanma tarihli partilerin yönetimi:

```mermaid
sequenceDiagram
    autonumber
    actor Personel as Kasiyer / Personel
    participant Mobile as Mobil / POS Arayüzü
    participant API as Django FEFO Motoru
    participant DB as PostgreSQL (LotBatch)
    participant Audit as AuditLog

    Personel->>Mobile: Ürün barkodunu okutur (Örn: Sütaş Süt 1L)
    Mobile->>API: POST /api/v1/inventory/stock-out (barcode, qty: 2)
    API->>DB: Aktif partileri sorgula (status=ACTIVE, qty > 0 ORDER BY expiration_date ASC)
    Note over API,DB: FEFO: En yakın SKT'li LOT ilk sıradadır.
    DB-->>API: LOT-A (SKT: 3 Gün, Kalan: 1), LOT-B (SKT: 10 Gün, Kalan: 10)
    API->>API: Hesaplama: LOT-A'dan 1 adet düş (Kalan: 0, Status: DEPLETED)<br/>LOT-B'den 1 adet düş (Kalan: 9)
    API->>DB: Transaction Commit (select_for_update)
    API->>Audit: Kayıt aç (User X, 2 adet düştü, LOT-A ve LOT-B)
    API-->>Mobile: 200 OK (Kalan toplam stok: 9, Düşülen LOT detayları)
    Mobile-->>Personel: Başarılı işlem onayı ve güncel stok durumu
```

---

## 3. Veritabanı İlişki Şeması (ER Diyagramı)

```mermaid
erDiagram
    CUSTOM_USER ||--o{ LOT_BATCH : creates
    CUSTOM_USER ||--o{ STAFF_TASK : assigned_to
    CUSTOM_USER ||--o{ AUDIT_LOG : triggers
    
    CATEGORY ||--o{ PRODUCT : contains
    PRODUCT ||--o{ LOT_BATCH : has_batches
    LOT_BATCH ||--o{ STOCK_MOVEMENT : records
    LOT_BATCH ||--o{ STAFF_TASK : targets

    CUSTOM_USER {
        uuid id PK
        string email UK
        string full_name
        string role "ADMIN, MANAGER, STAFF"
        boolean is_active
        datetime date_joined
    }

    CATEGORY {
        int id PK
        string name
        string code UK
        int critical_days_threshold "Varsayılan: 3"
        int warning_days_threshold "Varsayılan: 7"
    }

    PRODUCT {
        uuid id PK
        string barcode UK "EAN-13, B-Tree Index"
        string name
        string brand
        int category_id FK
        int min_stock_threshold
    }

    LOT_BATCH {
        uuid id PK
        uuid product_id FK
        string lot_number "LOT-YYYYMMDD-XX"
        date expiration_date "Indexli"
        date received_date
        int initial_quantity
        int remaining_quantity
        string status "ACTIVE, CRITICAL, EXPIRED, DEPLETED, DISPOSED"
        uuid created_by FK
        datetime created_at
    }

    STAFF_TASK {
        uuid id PK
        uuid lot_batch_id FK
        uuid assigned_to FK
        string task_type "PULL_FRONT, APPLY_DISCOUNT, REMOVE_FROM_SHELF"
        string status "PENDING, IN_PROGRESS, COMPLETED"
        datetime due_date
        datetime completed_at
    }

    STOCK_MOVEMENT {
        uuid id PK
        uuid lot_batch_id FK
        string movement_type "IN, OUT_SALE, OUT_FIRE, ADJUSTMENT"
        int quantity
        string note
        datetime created_at
    }

    AUDIT_LOG {
        uuid id PK
        uuid user_id FK
        string action
        string model_name
        string object_id
        json changes_diff
        string ip_address
        datetime timestamp
    }
```

---

## 4. Modern Proje Dizin Yapısı (Recommended Folder Skeleton)

```text
raftakip/
├── .agents/                      # Antigravity Kural ve Ajan Yapılandırması
│   └── rules/
│       ├── security.md           # Güvenlik ve RBAC kuralları
│       ├── performance.md        # Veritabanı, N+1 ve FEFO kuralları
│       └── token_optimization.md # Token dostu prompt ilkeleri
├── backend/                      # Django REST Framework Backend
│   ├── manage.py
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── config/                   # Çekirdek Django Ayarları
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── apps/
│   │   ├── authentication/       # Özel Kullanıcı, JWT, Roller
│   │   ├── catalog/              # Kategori ve Ürün Modelleri
│   │   ├── inventory/            # LotBatch, Stok Giriş/Çıkış, FEFO Servisi
│   │   ├── tasks/                # Personel Görev Motoru
│   │   └── audit/                # Değişmez Denetim İzi Kayıtları
│   └── scripts/
│       └── check_expirations.py  # SKT Uyarı Motoru Komutu
├── mobile/                       # Flutter Mobil Uygulaması
│   ├── pubspec.yaml
│   └── lib/
│       ├── main.dart
│       ├── core/                 # Ağ (Dio), Depolama, Temalar
│       └── features/
│           ├── auth/             # Giriş Ekranı
│           ├── scanner/          # Hızlı Barkod Okuyucu Ekranı
│           ├── inventory/        # Ürün ve LOT Detay Görünümü
│           └── tasks/            # Personel Görev Listesi
├── docs/                         # Şemalar ve API Dokümantasyonu
├── .env.example                  # Çevre değişkenleri şablonu
├── docker-compose.yml            # PostgreSQL + Redis + Backend Servisleri
├── GEMINI.md                     # Antigravity Ana Kuralları
├── ROADMAP.md                    # TODO Yol Haritası
├── ARCHITECTURE.md               # Mimari Tasarım Belgesi
└── README.md                     # Proje Tanıtımı & Hızlı Başlangıç
```
