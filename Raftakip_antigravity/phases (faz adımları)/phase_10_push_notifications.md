# Faz 10: Anlık Bildirim Sistemi (Push & In-App Alerts)
# Kapsam: Firebase Cloud Messaging (FCM), WebSocket / In-App Bildirimler

> **Ön Koşul:** Faz 08, Faz 09  
> **Hedef:** PDF isterlerindeki "Son kullanma tarihi yaklaşan ürünler ve görevler için çalışan veya yöneticilere bildirim gönderme" altyapısının kurulması.  
> **Token İpucu:** Sadece bildirim servisi ve cihaz token eşleme modellerine odaklanın.

---

## 🎯 Kriter Değerlendirmesi
- **Hız/Performans:** Asenkron bildirim gönderimi (HTTP isteğini bekletmez).
- **UI/UX:** Mobil bildirimlerde ses, titreşim ve öncelik bayrakları (`priority: high`).
- **Hocanın Kriteri:** Zamanında bildirim ile gıda kaybının engellenmesi.

---

## 📋 TODO Kontrol Listesi

- [ ] **10.1. Cihaz Token Modeli (`apps/notifications/models.py`)**
  - [ ] `UserDevice` Modeli:
    - `user` (ForeignKey -> CustomUser)
    - `fcm_token` (CharField, max_length=255, unique=True)
    - `device_type` (Choices: `ANDROID`, `IOS`, `WEB`)
    - `is_active` (BooleanField, default=True)
- [ ] **10.2. Bildirim Servis Katmanı (`services/notification_service.py`)**
  - [ ] Firebase Admin SDK veya REST API ile FCM gönderim servisi:
    - `send_critical_expiry_alert(batch, target_users)`: "DİKKAT: [Ürün Adı] ürününün SKT'sine 2 gün kaldı! Raftan ayırın veya sarı etiket uygulayın."
    - `send_new_task_notification(task)`: "Yeni Görev: Size [Reyon Adı] için raf düzenleme görevi atandı."
  - [ ] Mock / Local Modu: Geliştirme ortamında gerçek FCM anahtarı olmadan konsola veya loga yazarak testi kolaylaştırma.
- [ ] **10.3. Cihaz Kayıt API Uç Noktası**
  - [ ] `POST /api/v1/notifications/register-device/`: Flutter uygulamasının aldığı FCM token'ı sunucuya kaydetmesi.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 10'u kodluyoruz.
'phases/phase_10_push_notifications.md' dosyasını incele.
'backend/apps/notifications/' altında UserDevice modelini ve Firebase Cloud Messaging gönderim servisini (mock modu destekli) oluştur.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. Mobil cihazdan gönderilen FCM token başarıyla kullanıcıyla eşleşmelidir.
2. Kritik SKT görevi oluştuğunda ilgili personele bildirim paketi hazırlanıp tetiklenmelidir.
