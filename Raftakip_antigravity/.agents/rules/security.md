# Güvenlik ve Uyumluluk Kuralları (Security Rules)
# Kapsam: RafTakip Backend & Mobil API

Bu kurallar, RafTakip projesinin geliştirilmesi ve veri güvenliğinin sağlanması için geçerlidir.

---

## 1. Kimlik Doğrulama ve Oturum Yönetimi
- **JWT Standardı:** `djangorestframework-simplejwt` kütüphanesi kullanılacaktır.
- **Token Ömrü:**
  - Access Token: Maksimum 15 dakika.
  - Refresh Token: Maksimum 7 gün, her yenilemede rotasyon (`ROTATE_REFRESH_TOKENS = True`).
  - Blacklist: Çıkış yapan (logout) veya yetkisi alınan kullanıcıların refresh token'ları kara listeye alınacaktır (`BLACKLIST_AFTER_ROTATION = True`).
- **Parola Politikası:** Minimum 8 karakter, en az 1 büyük harf, 1 rakam ve 1 özel karakter kuralı Django Auth Validator ile uygulanacaktır.

---

## 2. Rol Bazlı Yetkilendirme (RBAC)
- Her API Endpoint'inde izin sınıfları (`permission_classes`) açıkça belirtilmelidir:
  - `IsAuthenticated`: Giriş yapmış tüm personel.
  - `IsManagerOrAdmin`: Yalnızca mağaza müdürleri ve sistem yöneticileri (Raporlama, silme, kullanıcı atama).
  - `IsStaffUser`: Reyon personeli ve kasiyerler (Stok okuma, parti güncelleme).
- **IDOR (Insecure Direct Object Reference) Koruması:** Kullanıcı sadece kendi yetkili olduğu mağaza/şube (`store_id`) verilerine erişebilir; Queryset'ler daima `store_id` ile filtrelenmelidir.

---

## 3. Giriş Validasyonu ve Enjeksiyon Koruması
- **Barkod Validasyonu:** EAN-13, EAN-8 ve CODE-128 formatlarına uygun regex kontrolü yapılmalı, tanımsız karakterler reddedilmelidir.
- **LOT Kodu:** Alfanümerik format (`^[A-Z0-9\-_]{2,30}$`) doğrulaması yapılmalıdır.
- **SQL Injection:** Ham SQL sorguları (`connection.cursor()`, `.raw()`) KESİNLİKLE yasaktır. Tamamen Django ORM ve parametrik sorgular kullanılacaktır.
- **XSS Koruması:** Tüm text alanları HTML escape işlemlerine tabi tutulmalıdır.

---

## 4. Denetim İzi ve Değişmezlik (Audit Logging)
- `AuditLog` modeli ile aşağıdaki veriler kaydedilmelidir:
  - `user`: İşlemi yapan kullanıcı
  - `action`: `CREATE_LOT`, `UPDATE_SKT`, `STOCK_IN`, `STOCK_OUT`, `DISPOSE_FIRE`, `TASK_COMPLETE`
  - `model_name` & `object_id`: Etkilenen kayıt
  - `changes`: Değişiklik öncesi ve sonrası JSON farkı (`diff`)
  - `timestamp`: UTC zaman damgası
  - `ip_address`: Kullanıcı IP'si
- AuditLog kayıtları API üzerinden ASLA güncellenemez veya silinemez (`read-only`).

---

## 5. Çevre Değişkenleri ve Gizli Anahtarlar
- Gizli anahtarlar `python-decouple` veya `django-environ` ile yönetilecektir.
- Versiyon kontrolüne (`git`) `.env` dosyası KESİNLİKLE gönderilmeyecek, yalnızca `.env.example` paylaşılacaktır.
