# RAF_takip | Proje Tanımı ve Çözüm Mimarisi

> Durum: Başlangıç taslağı | Kaynak: `Market_SKT_Takip_Projesi_On_Hazirlik.pdf` (3 sayfa)

## 1. Problem tanımı
Marketlerde aynı barkoda sahip ürünler farklı tarihlerde teslim alınabilir. Yalnızca ürün/barkod ve toplam stok adediyle takip, hangi ürün grubunun önce tüketilmesi gerektiğini göstermez. Yoğun mağazalarda rafların elle kontrolü zaman alır ve SKT yaklaşan ürünler gözden kaçabilir.

## 2. Çözüm
RafTakip; ürünleri barkodla tanımlar, stokları parti/LOT bazında ayırır ve her parti için SKT ile miktar tutar. Sistem belirlenen eşiklere göre uyarı üretir; çalışanlara kontrol, öne alma veya raftan ayırma görevleri atanabilir. İşlemler kullanıcı ve zaman bilgisiyle denetlenebilir.

## 3. Hedef kitle
- Birincil: Market yöneticileri ve mağaza çalışanları.
- İşletme ölçeği: Önce tek mağaza prototipi; veri modeli çok mağazaya genişlemeye uygun.
- Kullanım: Yönetici web paneli; çalışan mobil uygulaması.

## 4. Beklenen kazanımlar
- SKT yaklaşan ürünlerin daha erken fark edilmesi.
- Manuel raf kontrol yükünün azalması.
- Aynı barkodun farklı LOT/SKT gruplarının karışmaması.
- Stok hareketleri ve çalışan işlemlerinin izlenebilmesi.
- Fire ve stok durumunun raporlanabilmesi.
- POS/OCR gibi sonraki entegrasyonlara açık temel.

## 5. MVP kapsamı
**Dahil**
- Kullanıcı, rol ve mağaza temeli.
- Ürün kataloğu ve barkod alanı.
- LOT bazlı stok partisi: ürün, LOT, SKT, miktar, mağaza.
- Stok giriş/çıkış/düzeltme hareketleri.
- SKT eşikleri ve uyarı listesi.
- Görev atama/tamamlama.
- İşlem/audit kaydı.
- Yönetici web paneli ve çalışan mobil akışlarının ilk sürümü.

**MVP dışında**
- Gerçek POS entegrasyonu.
- Ambalajdan otomatik OCR ile tarih/LOT çıkarımı.
- Otomatik indirim önerisi.
- Gelişmiş tahminleme ve çok mağazalı merkezi raporlama.

## 6. Çözüm mimarisi
```
Flutter mobil uygulama ─┐
                       ├─ HTTPS / JSON API ─ Django + DRF ─ PostgreSQL
Django web yönetim ────┘                         │
                                                ├─ SKT kontrol/uyarı servisi
                                                ├─ Görev ve işlem kayıtları
                                                └─ Raporlama sorguları
```

- **Backend:** İş kuralları, yetkilendirme, API, stok ve SKT süreçlerinin tek doğruluk kaynağı.
- **Web:** Django Admin ile güvenli operasyon başlangıcı; ihtiyaç oldukça özel dashboard ekranları.
- **Mobil:** Flutter ile barkod bulma/okutma, stok işlemi, uyarı ve görev akışları.
- **Veri:** PostgreSQL ilişkisel model; stok hareketleri kayıtlı ve izlenebilir.
- **Entegrasyon sınırı:** POS ve OCR doğrudan çekirdek modele bağlanmaz; ileride ayrı adaptör/servis olarak eklenir.

## 7. Temel veri kavramları
- `Store`: mağaza.
- `User / Membership / Role`: kullanıcı ve mağaza kapsamındaki yetki.
- `Product`: barkod, ad, kategori, birim.
- `StockLot`: ürün, mağaza, LOT, SKT, mevcut miktar.
- `StockMovement`: giriş, satış/çıkış, fire, düzeltme ve kaynak kaydı.
- `ExpiryAlert`: eşik, önem, durum ve ilgili parti.
- `Task`: sorumlu, işlem türü, durum ve son tarih.
- `AuditLog`: aktör, eylem, zaman ve hedef kayıt.

## 8. Kritik iş kuralları
- Stok miktarı negatif olamaz.
- Her stok hareketi ilgili mağaza ve partiye bağlı olmalıdır.
- Aynı barkod, farklı LOT veya SKT kayıtlarını birleştirmez.
- SKT geçmiş partiler ayrı ve belirgin durumla gösterilir; otomatik imha/satış kararı verilmez.
- Kritik stok değişimleri transaction içinde yapılır.
- Kullanıcı yalnızca yetkili olduğu mağaza verisine erişir.
- Uyarı üretimi tekrarlanabilir olmalı; aynı parti/eşik için gereksiz mükerrer kayıt oluşmamalıdır.

## 9. Teknoloji ve sürüm sabitleme
| Katman | Teknoloji | Sabit sürüm |
|---|---|---:|
| Backend dili | Python | 3.14.11 |
| Backend framework | Django LTS | 5.2.20 |
| API | Django REST Framework | 3.18.3 |
| Veritabanı | PostgreSQL | 18.7 |
| Mobil | Flutter | 3.50.3 |
| Mobil dili | Dart | 3.14.3 (Flutter ile gelen) |
| Web yönetim | Django Admin / Django Templates | Django 5.2.20 |
| API biçimi | REST / JSON | v1 sözleşmesi |
| Sürüm kontrolü | Git + GitHub | GitHub repo |

Sürümler 14 Aralık 2026 itibarıyla resmi/maintainer yayın bilgileri kontrol edilerek seçildi. Django 5.2 LTS, Python 3.14'ü destekler; DRF 3.18.3, Django 5.2 serisini destekler. Bağımlılıklar lock dosyalarıyla ayrıca sabitlenecek. Büyük sürüm yükseltmesi yalnızca ayrı bir görev ve test geçişiyle yapılır.

## 10. Kalite hedefleri
- Güvenlik: rol/mağaza bazlı erişim, güvenli oturum/token yönetimi, gizli bilgileri repoya koymama.
- Performans: sayfalama, indeks, N+1 sorgu kontrolü, arka plan işi gerektiğinde ölçümle ekleme.
- UX: barkodla hızlı erişim, az adımlı görev tamamlama, anlaşılır SKT önceliği.
- Görsel kalite: tutarlı tasarım sistemi, erişilebilir kontrast, responsive web ve mobil.
- Test: kritik stok/SKT kuralları otomatik test edilmeden tamamlandı sayılmaz.

## 11. Başarı ölçütleri
- Farklı SKT'li aynı barkod partileri doğru ayrılır.
- Giriş/çıkış hareketleri stok miktarını doğru günceller.
- Eşik günlerinde uyarı bir kez ve doğru öncelikte üretilir.
- Yetkisiz kullanıcı başka mağazanın verisini okuyamaz/değiştiremez.
- Görev ve stok işlemleri aktör/zaman bilgisiyle izlenir.
- MVP uçtan uca demo senaryosu test ortamında tamamlanır.

## 12. Açık kararlar
- İlk pilot tek mağaza mı, birden fazla mağaza mı olacak?
- Roller ve mağaza üyelikleri: yönetici, çalışan, depo sorumlusu ayrımı.
- SKT uyarı eşikleri varsayılan 7/3 gün mü, mağaza bazlı ayarlanabilir mi?
- Bildirim kanalı ilk sürümde uygulama içi mi, push/e-posta da gerekli mi?
- POS sağlayıcısı ve entegrasyon protokolü (MVP sonrası).
- Barkod standardı ve mobil cihaz/okuyucu gereksinimleri.

Bu kararlar faz dosyalarında TODO olarak tutulur; kaynak belgede olmayan varsayımlar kesin gereksinim sayılmaz.

## 13. Kaynak ve sürüm referansları
- Proje gereksinimleri: hazırlık PDF'i, s.1-3.
- Django 5.2 LTS ve Python uyumluluğu: https://docs.djangoproject.com/en/5.2/releases/5.2/
- Django 5.2.20: https://docs.djangoproject.com/en/5.2/releases/5.2.20/
- DRF yayınları: https://www.django-rest-framework.org/community/release-notes/
- Python 3.14.11: https://www.python.org/downloads/release/python-31411/
- PostgreSQL destek politikası: https://www.postgresql.org/support/versioning/
- Flutter 3.50: https://flutter.dev/blog/whats-new-in-flutter-3-50
- Flutter/Dart sürüm geçmişi: https://awesomeflutter.com/releases/
