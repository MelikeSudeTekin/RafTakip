# Faz 16: Testler, Performans Yük Testi, Güvenlik Denetimi & Hoca Sunumu
# Kapsam: PyTest, Flutter Test, Locust Yük Testi, Bandit Güvenlik Taraması, Canlı Demo

> **Ön Koşul:** Faz 01 - Faz 15 arası tüm fazlar  
> **Hedef:** Sistemin üretime ve akademik proje değerlendirmesine hazır hale getirilmesi, güvenlik açıklarının taranması, yük altında hız testlerinin yapılması ve canlı jüri/hoca sunum senaryosunun hazırlanması.  
> **Token İpucu:** Test dosyalarını parça parça oluşturun; önce FEFO testlerini, ardından auth testlerini yazdırın.

---

## 🎯 Kriter Değerlendirmesi
- **Güvenlik Denetimi:** `bandit` ile Python statik güvenlik analizi, `safety` ile bağımlılık açığı taraması, OWASP API Top 10 kontrolleri.
- **Hız ve Performans:** 100 eşzamanlı personelin barkod okutma senaryosunda ortalama yanıt süresinin < 80ms olduğunun k6/Locust ile ispatlanması.
- **Hocanın Kriteri:** Projenin hatasız, jüri önünde canlı çalıştırılabilir ve tüm isterleri karşılayan bir prototip olduğunu kanıtlamak.

---

## 📋 TODO Kontrol Listesi

- [ ] **16.1. Backend Otomatik Testleri (`backend/tests/`)**
  - [ ] `test_fefo_engine.py`:
    - Aynı barkodlu 3 farklı parti (SKT: 2 gün, 5 gün, 20 gün) oluşturma.
    - Satış yapıldığında en yakın SKT'li partiden başlandığının matematiksel doğrulanması.
    - Yetersiz stokta transaksiyonun geri alınması (Rollback testi).
  - [ ] `test_auth_and_rbac.py`:
    - JWT ile giriş, token refresh ve logout blacklist testi.
    - Personelin yönetici paneline erişmeye çalıştığında `403 Forbidden` alması testi.
  - [ ] `test_skt_rules.py`:
    - 7 gün kala `WARNING`, 3 gün kala `CRITICAL`, günü dolduğunda `EXPIRED` durumuna geçiş testleri.
- [ ] **16.2. Yük ve Performans Testi (Load Testing)**
  - [ ] `locustfile.py`:
    - Senaryo: 100 eşzamanlı reyon çalışanının sürekli barkod sorgulaması (`/catalog/products/barcode/<id>/`) ve parti durumu güncellemesi.
    - Hedef: Ortalama yanıt süresi < 80ms, %99 persentil < 150ms, hata oranı %0.
- [ ] **16.3. Güvenlik Denetimi (Security Audit)**
  - [ ] `bandit -r backend/` ile güvenlik açığı taraması (SQL Injection, Hardcoded Secrets, Insecure Hash).
  - [ ] Rate Limiting doğrulaması: Aynı IP'den dakikada 120'den fazla istek geldiğinde `429 Too Many Requests` döndürme.
  - [ ] CORS ve SSL/TLS başlıklarının (HSTS, X-Frame-Options) doğrulanması.
- [ ] **16.4. Canlı Hoca ve Jüri Sunum Senaryosu (5 Dakikalık Demo)**
  - [ ] **Dakika 1 (Giriş):** Market çalışanı mobil uygulamaya giriş yapar, elindeki yoğurt ürününün barkodunu kamerayla okutur.
  - [ ] **Dakika 2 (Parti Ayrıştırma):** Ekranda aynı barkoda ait 2 farklı parti görünür (Biri yeşil 15 gün sonra, biri kırmızı 2 gün sonra).
  - [ ] **Dakika 3 (Aksiyon):** Personel 2 gün kalmış kırmızı parti için "İndirime Al / Raf Önüne Çek" görevini mobil ekrandan tek tuşla tamamlar.
  - [ ] **Dakika 4 (Yönetici Paneli):** Yönetici web paneli açılır; az önce personelin yaptığı işlemin AuditLog'a saniyesinde düştüğü ve SKT Isı Haritası'ndaki riskin azaldığı gösterilir.
  - [ ] **Dakika 5 (FEFO Satışı):** Kasa satışı simüle edilir; sistemin arka planda otomatik olarak son kullanma tarihi en yakın partiden stoğu düştüğü kanıtlanır.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 16'dayız (Son Faz).
'phases/phase_16_testing_performance_and_security_audit.md' dosyasını incele.
'backend/tests/test_fefo_engine.py' dosyasını yaz.
Aynı barkod, farklı SKT partileri için FEFO algoritmasının doğru çalıştığını doğrulayan kapsamlı pytest senaryolarını kodla.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. `pytest` komutu çalıştırıldığında tüm testler (FEFO, RBAC, SKT Cron) yeşil (%100 Pass) olmalıdır.
2. `bandit -r backend/` komutunda hiçbir yüksek/orta öncelikli güvenlik açığı çıkmamalıdır.
3. 5 dakikalık canlı demo senaryosu takılmadan, sıfır hatayla baştan sona icra edilebilmelidir.
