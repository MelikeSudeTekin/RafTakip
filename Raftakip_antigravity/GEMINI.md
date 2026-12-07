# RafTakip - Antigravity Agent Rules (GEMINI.md)
# Proje: RafTakip (Akıllı Son Kullanma Tarihi ve Stok Takip Sistemi)
# Kapsam: Web (Django REST Framework) + Mobil (Flutter) + Veritabanı (PostgreSQL)

Bu dosya, Google Antigravity yapay zeka asistanının bu projede çalışırken uyması ZORUNLU olan kuralları ve ilkeleri belirler.

---

## 1. TEMEL MİMARİ VE TOKEN KULLANIM KURALLARI (TOKEN-FRIENDLY POLICY)

Antigravity ile geliştirme yaparken context window (bağlam penceresi) verimliliği en kritik önceliktir. Model halüsinasyonlarını önlemek ve maliyeti/gecikmeyi en aza indirmek için şu kurallara kesinlikle uyulacaktır:

1. **Atomik Değişiklik İlkesi (Small Diffs Only):**
   - Tüm dosyayı yeniden yazdırmak yerine yalnızca değişen blokları hedef alan `edit_file` mantığı kullanılmalıdır.
   - Tek bir promptta birden fazla büyük modülü baştan yazmaya çalışma; her adımı bir veya iki dosyaya odaklanacak mikro görevlere böl.
2. **Kademeli Yükleme (Progressive Disclosure):**
   - Bir kural veya dokümantasyon dosyası 24.000 byte sınırını aşmamalıdır.
   - Detaylı domain kuralları `.agents/rules/` altındaki modüllere ayrılmalı ve yalnızca ihtiyaç anında referans verilmelidir.
3. **Temiz ve Öz Kod (No Boilerplate Bloat):**
   - Gereksiz açıklama yorumları, tekrarlayan kod blokları ve kullanılmayan importlar silinmelidir.
   - Var olan kodları silmeden veya değiştirmeden önce dosyanın o kısmını oku, varsayım yapma.
4. **Antigravity Slash Komutlarının Aktif Kullanımı:**
   - Karmaşık mimari adımlarda `/plan` modu ile önce plan netleştirilmeli, ardından koda geçilmelidir.
   - Uzun süren oturumlarda context dolmaya başladığında `/compact` komutu önerilmelidir.
   - Otonom arka plan görevleri için `/goal` ve periyodik işlemler için `/schedule` kullanılmalıdır.

---

## 2. GÜVENLİK STANDARTLARI (SECURITY FIRST)

1. **Kimlik Doğrulama ve Yetkilendirme (Auth & RBAC):**
   - API uç noktaları JWT (JSON Web Tokens) ile korunmalıdır. Access token süresi kısa (örn. 15 dk), Refresh token süresi kontrollü tutulmalıdır.
   - Rol Bazlı Erişim Kontrolü (RBAC) zorunludur:
     - `ADMIN / YÖNETİCİ`: Kullanıcı yönetimi, toplu stok düzenleme, fire/rapor silme ve POS entegrasyon ayarları.
     - `ÇALIŞAN / PERSONEL`: Yalnızca barkod okuma, raf durumu güncelleme, görev tamamlama ve stok girişi.
2. **Girdi Doğrulama ve Sanitizasyon:**
   - Barkod numaraları, parti (LOT) kodları ve miktar bilgileri hem Django Serializer düzeyinde hem de Flutter UI düzeyinde katı regex ve tip doğrulamalarından geçirilmelidir.
   - Asla SQL query'leri format string ile birleştirilmemelidir; Django ORM parametrik sorguları kullanılmalıdır.
3. **Gizli Bilgi ve Anahtar Yönetimi:**
   - API anahtarları, DB parolaları ve JWT secret değerleri ASLA kod içinde hardcoded bırakılmamalıdır; `.env` dosyasından okunmalıdır.
4. **Denetim İzi (Audit Log):**
   - Her stok hareketi, SKT değişikliği ve görev tamamlanması `AuditLog` tablosuna `user_id`, `action`, `timestamp`, `ip_address` ve `payload_diff` ile kaydedilmelidir.

---

## 3. HIZ VE PERFORMANS STANDARTLARI (SPEED & PERFORMANCE)

1. **Veritabanı ve Sorgu Optimizasyonu (PostgreSQL):**
   - Kritik alanlarda indeksleme şarttır: `(barcode)`, `(expiration_date, status)`, `(product_id, lot_number)`.
   - Django ORM'de N+1 sorgu problemi kesinlikle önlenmelidir: İlişkili sorgularda `select_related()` (ForeignKey) ve `prefetch_related()` (ManyToMany) kullanılmalıdır.
   - Sayfalama (Pagination): Tüm liste uç noktalarında varsayılan 20 kayıtlık `PageNumberPagination` veya `CursorPagination` zorunludur.
2. **FEFO (First-Expired, First-Out) Sorgu Hızı:**
   - Stok partileri taranırken sistem daima son kullanma tarihi en yakın olan partiyi ilk sırada döndürmelidir: `.order_by('expiration_date', 'id')`.
3. **Önbellekleme (Caching):**
   - Sık taranan ürün bilgileri (barkod, isim, kategori) Redis ile önbelleğe alınmalıdır (Cache-aside pattern).
4. **Mobil Performans (Flutter):**
   - Barkod tarama motoru kamera akışını boğmamalıdır (`mobile_scanner` ile throttling/debounce: saniyede max 2-3 kare analiz).
   - Ekran yeniden çizimlerini (rebuild) asgariye indirmek için `const` constructor'lar ve hafif state management (Riverpod/Bloc) tercih edilmelidir.

---

## 4. UI VE KULLANICI DENEYİMİ STANDARTLARI (UI/UX)

1. **Görsel Durum & Renk Hiyerarşisi:**
   - Market ortamında personelin ekranı 1 saniye içinde anlayabilmesi için evrensel SKT renk kodları:
     - 🟢 **Güvenli (Safe):** SKT > 7 gün (Normal görünüm)
     - 🟡 **Uyarı (Warning):** 3 gün < SKT ≤ 7 gün (Sarı etiket / Raf önüne çek uyarısı)
     - 🔴 **Kritik Acil (Critical):** 0 gün < SKT ≤ 3 gün (Kırmızı etiket / İndirime al veya acil aksiyon)
     - ⚫ **Tarihi Geçmiş (Expired):** SKT ≤ 0 gün (Raftan derhal ayır / İmha)
2. **Mobil Saha Ergonomisi:**
   - Tek elle kullanıma uygun buton yerleşimi (ekranın alt yarısında aksiyon butonları).
   - Başarılı barkod okumada haptic titreşim (titreşimli geri bildirim) ve hafif bip sesi.
   - Barkod kamerası açıkken hızlı "Parti Ekle" ve "Stok Düş" kısayolları.
3. **Yönetici Paneli Ergonomisi:**
   - Özet KPI kartları (Bugün süresi dolacaklar, 3 gün kalanlar, toplam aktif LOT adedi).
   - Tek tıkla reyon personeline görev atama ("Süt reyonundaki 10 adet parti için raf önüne alma görevi ata").

---

## 5. KODLAMA DİLİ VE ŞABLON KURALLARI

1. **Python / Django:**
   - PEP 8 standartları, tip ipuçları (type hints: `def check_lot(lot: LotBatch) -> bool:`).
   - API yanıtları standart JSON zarfında (envelope) dönmelidir:
     ```json
     {
       "success": true,
       "data": { ... },
       "message": "İşlem başarılı",
       "errors": null
     }
     ```
   - OpenAPI / Swagger dokümantasyonu `drf-spectacular` ile otomatik oluşturulmalıdır.
2. **Flutter / Dart:**
   - Clean Architecture veya Feature-first klasör yapısı (`features/scanner`, `features/inventory`, `features/tasks`).
   - Null safety zorunludur.
   - Bütün kullanıcı hataları anlamlı Türkçe hata mesajlarıyla SnackBar veya Dialog olarak gösterilmelidir.
