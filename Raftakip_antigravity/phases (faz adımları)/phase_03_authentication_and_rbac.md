# Faz 03: Kimlik Doğrulama, Kullanıcı Yönetimi & RBAC
# Kapsam: JWT, Rol Bazlı İzinler, Özel Kullanıcı Modeli & Güvenlik

> **Ön Koşul:** Faz 01, Faz 02  
> **Hedef:** Mağaza yöneticisi ve reyon personeli rollerine göre ayrıştırılmış, güvenli JWT tabanlı kimlik doğrulama katmanının kurulması.  
> **Token İpucu:** Sadece `apps/authentication` modülüne odaklanın; stok veya ürün view'larına geçmeyin.

---

## 🎯 Kriter Değerlendirmesi
- **Güvenlik:** Kısa ömürlü Access Token (15 dk), Token Rotation, Blacklist, parola güçlülüğü kontrolü, IDOR koruması.
- **Hız/Performans:** Hafif JWT payload (yalnızca `user_id`, `role`, `email`), DB sorgusu yapmadan token üzerinden rol doğrulaması.
- **Hocanın Kriteri:** Personel ve Yönetici yetkilerinin kesin çizgilerle ayrılması.

---

## 📋 TODO Kontrol Listesi

- [ ] **3.1. Özel Kullanıcı Modeli (`CustomUser`)**
  - [ ] `AbstractUser` üzerinden türetilmiş `CustomUser` modeli:
    - `id` (UUIDField, primary_key=True)
    - `email` (EmailField, unique=True) -> Kullanıcı adı yerine e-posta ile giriş
    - `first_name` & `last_name` (CharField)
    - `phone_number` (CharField, blank=True)
    - `role` (Choices: `ADMIN` [Sistem Yöneticisi], `MANAGER` [Mağaza Müdürü], `STAFF` [Reyon/Kasa Personeli])
    - `is_active` (BooleanField, default=True)
  - [ ] `settings.py` içinde `AUTH_USER_MODEL = 'authentication.CustomUser'` tanımı.
- [ ] **3.2. SimpleJWT Yapılandırması**
  - [ ] Access token ömrü: 15 dakika.
  - [ ] Refresh token ömrü: 7 gün.
  - [ ] `ROTATE_REFRESH_TOKENS = True` ve `BLACKLIST_AFTER_ROTATION = True`.
  - [ ] Token içine özel claim'lerin (`role`, `full_name`) eklenmesi (`CustomTokenObtainPairSerializer`).
- [ ] **3.3. Rol Bazlı İzin Sınıfları (`permissions.py`)**
  - [ ] `IsStoreManager`: Yalnızca `role in ['ADMIN', 'MANAGER']` olan kullanıcılar.
  - [ ] `IsStaffUser`: Yalnızca `role in ['ADMIN', 'MANAGER', 'STAFF']` olan kullanıcılar.
  - [ ] `ReadOnlyOrManager`: Herkes okuyabilir (GET), yalnızca müdür değiştirebilir (POST/PUT/DELETE).
- [ ] **3.4. Kimlik Doğrulama API Uç Noktaları**
  - [ ] `POST /api/v1/auth/login/`: E-posta ve şifre ile JWT (access + refresh) alma.
  - [ ] `POST /api/v1/auth/token/refresh/`: Refresh token ile yeni access token üretme.
  - [ ] `POST /api/v1/auth/logout/`: Refresh token'ı kara listeye (blacklist) alma.
  - [ ] `GET /api/v1/auth/me/`: Giriş yapmış kullanıcının profil ve rol bilgilerini getirme.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 03'e geçtik.
'phases/phase_03_authentication_and_rbac.md' gereksinimlerini oku.
'backend/apps/authentication/' altında CustomUser modelini, CustomTokenObtainPairSerializer'ı ve permissions.py dosyasını kodla.
Rol bazlı erişim kontrolünü (Admin, Manager, Staff) katı kurallarla uygula.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. `/api/v1/auth/login/` uç noktası geçerli kullanıcıda JWT tokenları ve `role` bilgisini dönmeli.
2. `STAFF` rolündeki bir kullanıcının JWT'si ile yönetici izinli bir uç noktaya gidildiğinde `403 Forbidden` yanıtı alınmalıdır.
