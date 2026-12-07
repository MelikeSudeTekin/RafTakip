# Faz 14: Yönetici Web Paneli, KPI Göstergeleri & Raporlama
# Kapsam: Web Dashboard, SKT Risk Isı Haritası, Fire Analizi & Personel Takibi

> **Ön Koşul:** Faz 03, Faz 06, Faz 07, Faz 08  
> **Hedef:** PDF isterlerindeki "Yönetici paneli ve raporlama: Yönetici; tarihi yaklaşan ürünleri, stok durumlarını, görevleri ve fire bilgilerini tek ekrandan takip edebilecektir" özelliğinin web arayüzünde eksiksiz sunulması.  
> **Token İpucu:** Sadece yönetici paneli view'ları, şablonları veya frontend bileşenlerine odaklanın.

---

## 🎯 Kriter Değerlendirmesi
- **UI/UX Kullanıcı Deneyimi:** 
  - Yönetici için özet KPI metrik kartları (Bugün süresi dolacaklar, 3 gün kalanlar, kurtarılan stok değeri).
  - Reyon bazlı görsel SKT risk dağılımı (Isı Haritası / Bar Chart).
  - Hızlı arama, kategoriye ve mağazaya göre çoklu filtreleme.
- **Hız/Performans:** Özet istatistik sorgularında PostgreSQL `COUNT` ve `SUM` aggregate sorgularının indeksler üzerinden çalıştırılması; dashboard verisinin 5 dakika süreyle önbelleğe alınması.
- **Güvenlik:** Yalnızca `ADMIN` ve `MANAGER` rolündeki kullanıcıların panele erişebilmesi.

---

## 📋 TODO Kontrol Listesi

- [ ] **14.1. Yönetici İstatistik ve Özet API'si (`apps/inventory/api/dashboard_views.py`)**
  - [ ] `GET /api/v1/manager/dashboard-summary/`:
    - `critical_lots_count`: SKT ≤ 3 gün kalan aktif parti sayısı.
    - `warning_lots_count`: 3 < SKT ≤ 7 gün kalan aktif parti sayısı.
    - `expired_lots_count`: Süresi geçmiş ve henüz raftan ayrılmamış parti sayısı.
    - `at_risk_inventory_value`: Risk altındaki ürünlerin toplam maliyet/satış değeri (TL).
    - `pending_tasks_count`: Personelin henüz tamamlamadığı açık görev sayısı.
- [ ] **14.2. SKT Risk Isı Haritası ve Reyon Analitiği**
  - [ ] `GET /api/v1/manager/category-risk-breakdown/`:
    - Reyon/Kategori bazında süresi yaklaşan ürün dağılımı (Örn: Süt Ürünleri: %45 risk, Şarküteri: %30, Unlu Mamuller: %25).
- [ ] **14.3. Fire (İmha) ve Kayıp Önleme Raporlama Modülü**
  - [ ] `GET /api/v1/manager/waste-reports/`:
    - Belirli tarih aralığında çöpe giden (fireye ayrılan) ürün miktarı ve maliyeti.
    - Önceden tespit edilip sarı etiket/indirim ile satılarak kurtarılan ürünlerin oranı (% kurtarma başarısı).
    - En çok fire veren ürün ve tedarikçi listesi.
- [ ] **14.4. Modern Web Arayüzü (Django Template / Tailwind / React)**
  - [ ] Üst Bar: Giriş yapan yönetici profili, mağaza seçimi, acil durum bildirim çanı.
  - [ ] 4 Ana Metrik Kartı (Kritik Parti, Uyarı Parti, Açık Görev, Kurtarılan Tutar).
  - [ ] Filtrelenebilir ve sıralanabilir dinamik Parti Tablosu:
    - Renk etiketleri (🟢🟡🔴⚫).
    - Tablodan tek tıkla personele görev atama modalı ("Bu partiyi raftan ayırması için Ahmet'e görev ata").

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 14'ü uyguluyoruz.
'phases/phase_14_manager_web_dashboard.md' dosyasındaki gereksinimleri incele.
'backend/apps/inventory/api/dashboard_views.py' dosyasında yönetici dashboard özet metriklerini (KPI'lar, kategori risk dağılımı, fire analitiği) hesaplayan aggregate API'yi kodla.
Yalnızca IsStoreManager yetkisine açık olsun.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. `/api/v1/manager/dashboard-summary/` uç noktası tek istekte tüm özet KPI sayılarını < 50ms sürede döndürmelidir.
2. Personel rolündeki bir kullanıcı bu uç noktayı çağırdığında `403 Forbidden` almalı; yalnızca yöneticiler erişebilmelidir.
