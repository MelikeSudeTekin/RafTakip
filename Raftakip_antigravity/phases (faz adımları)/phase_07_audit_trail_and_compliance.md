# Faz 07: Değişmez Denetim İzi (Audit Trail) & Güvenlik Kayıtları
# Kapsam: AuditLog Modeli, Django Signals, Kim-Ne-Zaman-Ne-Yaptı Takibi

> **Ön Koşul:** Faz 02, Faz 03, Faz 06  
> **Hedef:** PDF isterlerindeki "Bir ürün üzerinde yapılan işlemin kim tarafından ve ne zaman yapıldığının kayıt altında tutulması" kuralının sağlanması.  
> **Token İpucu:** Sadece `apps/audit` uygulaması ile çalışın.

---

## 🎯 Kriter Değerlendirmesi
- **Güvenlik:** Denetim kayıtlarının API üzerinden ASLA silinememesi veya güncellenememesi (`Immutable / Append-Only`).
- **Hız/Performans:** Log kaydı oluştururken asenkron veya hafif JSON farkı (`diff`) alma mekanizması.
- **Hocanın Kriteri:** Şeffaf personel aktivite izleme ve kayıp önleme.

---

## 📋 TODO Kontrol Listesi

- [ ] **7.1. Denetim Modeli (`apps/audit/models.py`)**
  - [ ] `AuditLog` Modeli:
    - `id` (UUIDField, primary_key=True)
    - `user` (ForeignKey -> CustomUser, null=True, on_delete=SET_NULL)
    - `action` (CharField: `LOT_CREATED`, `SKT_UPDATED`, `STOCK_IN`, `STOCK_OUT`, `TASK_COMPLETED`, `DISPOSED`)
    - `target_model` (CharField: 'LotBatch', 'Product', 'StaffTask')
    - `target_id` (CharField)
    - `changes` (JSONField): `{'old_quantity': 10, 'new_quantity': 5, 'reason': 'Sale'}`
    - `ip_address` (GenericIPAddressField, null=True)
    - `user_agent` (TextField, blank=True)
    - `created_at` (DateTimeField, auto_now_add=True, db_index=True)
- [ ] **7.2. Otomatik Sinyal ve Middleware Dinleyicileri**
  - [ ] İstek IP'sini ve oturum açan kullanıcıyı thread-local olarak yakalayan hafif `AuditMiddleware`.
  - [ ] `LotBatch` ve `StaffTask` durum değişikliklerinde otomatik `AuditLog` oluşturan Django sinyalleri (`post_save`).
- [ ] **7.3. Yönetici Denetim İzi API Uç Noktaları**
  - [ ] `GET /api/v1/audit/logs/`:
    - Yalnızca `ADMIN` ve `MANAGER` yetkisinde erişim.
    - Tarih aralığı, kullanıcı ve eylem tipine göre filtreleme.
    - Kesinlikle `POST`, `PUT`, `DELETE` metodlarına kapalı (Read-Only).

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 07'yi kodlayacağız.
'phases/phase_07_audit_trail_and_compliance.md' gereksinimlerini oku.
'backend/apps/audit/' altında salt-okunur (read-only) AuditLog modelini, sinyal dinleyicilerini ve yönetici listeleme view'ını oluştur.
Hiçbir silme/güncelleme API'si ekleme.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. Bir partinin stoğu düşüldüğünde veya SKT'si değiştirildiğinde anında `AuditLog` tablosuna ilgili kullanıcı ve JSON diff ile kayıt düşmelidir.
2. API üzerinden `DELETE /api/v1/audit/logs/1/` isteği atıldığında `405 Method Not Allowed` dönmelidir.
