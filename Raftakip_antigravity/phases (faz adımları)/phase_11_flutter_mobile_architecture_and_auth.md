# Faz 11: Flutter Mobil Mimari, Durum Yönetimi & Güvenli Giriş
# Kapsam: Flutter 3.x, Feature-First Mimari, Riverpod, Dio & Secure Storage

> **Ön Koşul:** Faz 01, Faz 03  
> **Hedef:** Market çalışanının kullanacağı Android/iOS mobil uygulamasının temel mimarisinin ve güvenli oturum açma akışının kurulması.  
> **Token İpucu:** Sadece `mobile/lib/core` ve `mobile/lib/features/auth` dizinlerine odaklanın.

---

## 🎯 Kriter Değerlendirmesi
- **Güvenlik:** JWT tokenlarının bellekte veya güvensiz SharedPreferences'ta değil, `flutter_secure_storage` (Android Keystore / iOS Keychain) içinde şifreli tutulması.
- **Hız/Performans:** Dio HTTP istemcisinde connection pooling ve otomatik token yenileme (Interceptor).
- **UI/UX:** Modern, sade, personelin gözünü yormayan temiz giriş ekranı.

---

## 📋 TODO Kontrol Listesi

- [ ] **11.1. Feature-First Klasör Hiyerarşisi**
  - [ ] `mobile/lib/core/` (network, constants, storage, theme).
  - [ ] `mobile/lib/features/` (auth, scanner, inventory, tasks).
- [ ] **11.2. Ağ Katmanı ve Dio Interceptor (`core/network/api_client.dart`)**
  - [ ] Base URL konfigürasyonu (`http://10.0.2.2:8000/api/v1/` Android Emulator veya yerel IP).
  - [ ] `AuthInterceptor`:
    - Giden her isteğe `Authorization: Bearer <access_token>` ekleme.
    - `401 Unauthorized` hatası alındığında otomatik refresh token ile yeni access token alma ve başarısız isteği tekrar deneme (Retry).
- [ ] **11.3. Şifreli Depolama Servisi (`core/storage/secure_storage.dart`)**
  - [ ] `saveTokens(access, refresh)`
  - [ ] `getAccessToken()`, `getRefreshToken()`
  - [ ] `clearTokens()` (Logout durumunda)
- [ ] **11.4. Giriş Ekranı ve Riverpod Auth State (`features/auth/`)**
  - [ ] Giriş Formu: E-posta ve Parola alanları, göster/gizle ikonu, validasyon kuralları.
  - [ ] `AuthNotifier`: Giriş, çıkış ve oturum durumu (`unauthenticated`, `authenticating`, `authenticated`).
  - [ ] Başarılı girişte rol kontrolü ve ana sayfaya (Scanner ekranına) yönlendirme.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 11'e geçtik (Flutter tarafı).
'phases/phase_11_flutter_mobile_architecture_and_auth.md' dosyasını oku.
'mobile/lib/core/' altında Dio istemcisini (401 token refresh interceptor ile) ve flutter_secure_storage sarmalayıcısını kodla.
Ardından 'features/auth/' altında Riverpod tabanlı giriş ekranını oluştur.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. E-posta ve şifre girildiğinde Django backend'e istek gitmeli ve dönen JWT tokenları `flutter_secure_storage`'a kaydedilmelidir.
2. Uygulama kapatılıp tekrar açıldığında kayıtlı token varsa doğrudan ana ekrana yönlenmelidir.
