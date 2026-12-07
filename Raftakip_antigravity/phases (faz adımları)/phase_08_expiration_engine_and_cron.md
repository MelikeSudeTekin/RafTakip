# Faz 08: Otomatik SKT Tarama Motoru & Arka Plan Cron
# Kapsam: 7 Gün Sarı, 3 Gün Kırmızı Kural Motoru, Celery / Cron

> **Ön Koşul:** Faz 02, Faz 05  
> **Hedef:** PDF isterlerindeki "Belirlenen süreye giren ürünler için sistem otomatik uyarı oluşturacaktır: 7 gün kala bilgilendirme, 3 gün kala öncelikli uyarı" kuralının arka planda otomatik çalıştırılması.  
> **Token İpucu:** Bu fazda bildirim (FCM) entegrasyonu yerine yalnızca veritabanı durum tarama motoruna odaklanın.

---

## 🎯 Kriter Değerlendirmesi
- **Hız/Performans:** Toplu güncelleme (`bulk_update`), ana HTTP istek thread'ini asla kilitlemeyen arka plan komutu.
- **Hocanın Kriteri:** Rafların tek tek elle kontrol edilmesine gerek bırakmayan otomatik kontrol sistemi.

---

## 📋 TODO Kontrol Listesi

- [ ] **8.1. SKT Durum Kural Motoru Mantığı (`services/expiration_scanner.py`)**
  - [ ] Bugünün tarihi (`today = timezone.now().date()`) baz alınarak:
    - `days_left = (batch.expiration_date - today).days`
    - Eğer `days_left <= 0`: Durum `EXPIRED` (Günü Geçmiş, Acil Raftan Ayır).
    - Eğer `0 < days_left <= 3`: Durum `CRITICAL` (Kırmızı Öncelikli Alarm).
    - Eğer `3 < days_left <= 7`: Durum `WARNING` (Sarı Bilgilendirme Alarmı).
    - Eğer `days_left > 7`: Durum `ACTIVE` (Güvenli).
- [ ] **8.2. Django Management Command Oluşturulması**
  - [ ] `python manage.py run_skt_check` komutu:
    - Veritabanındaki tüm aktif (`remaining_quantity > 0`) partileri sorgula.
    - Durumu değişen partileri tespit et.
    - `LotBatch.objects.bulk_update(changed_batches, ['status'])` ile tek SQL sorgusunda güncelle.
    - Konsola özet rapor yazdır: `"5 adet kritik, 12 adet uyarı, 2 adet süresi dolan parti tespit edildi."`
- [ ] **8.3. Celery / Linux Crontab Entegrasyonu**
  - [ ] Günde 2 kez (Örn: Sabah 07:00 ve Akşam 19:00 vardiya değişimlerinde) otomatik tetikleme konfigürasyonu.
  - [ ] Docker içinde Celery Beat veya hafif crontab yapılandırması.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 08'i kodlayacağız.
'phases/phase_08_expiration_engine_and_cron.md' dosyasını incele.
'backend/apps/inventory/management/commands/run_skt_check.py' dosyasını yaz.
Toplu güncelleme (bulk_update) kullanarak 7 gün ve 3 gün kurallarını çalıştır.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. SKT'sine 2 gün kalmış bir partinin `run_skt_check` çalıştırıldığında durumu otomatik olarak `CRITICAL` olmalıdır.
2. Dünün tarihine sahip bir partinin durumu otomatik olarak `EXPIRED` olmalıdır.
