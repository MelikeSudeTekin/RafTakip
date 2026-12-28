# RAF_TAKIP | Proje Tanımı ve Ürün Gereksinimleri

## 1. Proje özeti
**RafTakip**, marketlerde ürünlerin barkod, LOT/parti, son kullanma tarihi (SKT) ve adet bilgilerini birlikte izleyen web + mobil destekli stok takip sistemidir.

## 2. Problem tanımı
Aynı barkoda sahip ürünler farklı tarihlerde ve farklı partiler halinde gelir. Yalnızca ürün adı/barkod ve toplam stok sayısı tutmak, hangi partinin önce tüketilmesi gerektiğini göstermez. Yoğun mağazalarda rafların elle kontrolü zaman alır; SKT yaklaşan ürünler gözden kaçabilir. Sonuç: operasyon yükü, gereksiz ürün kaybı ve izlenebilirlik eksikliği.

## 3. Çözüm ve değer önerisi
- Ürünleri barkodla tanımla; her teslimatı ayrı LOT/parti olarak kaydet.
- Her partide SKT, gelen adet, kalan adet, kabul tarihi ve durum tut.
- FEFO (First-Expired, First-Out) ile SKT'si en yakın partiyi önce öner/azalt.
- Varsayılan eşikler: 7 gün kala uyarı, 3 gün kala kritik uyarı; geçmiş tarihli ürün ayrı durum.
- Çalışana görev ata: kontrol et, raf önüne al, market prosedürüne göre raftan ayır.
- Her stok/görev değişikliğini kullanıcı ve zaman bilgisiyle denetim izine yaz.
- Yöneticiye risk, stok, görev ve fire raporu sun.

## 4. Hedef kitle
**Birincil:** Market yöneticileri, mağaza müdürleri, reyon çalışanları ve stok kabul personeli.
**İkincil:** Birden fazla mağazası olan küçük/orta ölçekli market işletmeleri.
**Kullanım bağlamı:** Paketli ürün yoğunluğu yüksek, SKT takibinin düzenli yapılması gereken mağazalar.

## 5. Kullanıcı rolleri
- `ADMIN`: sistem/mağaza yapılandırması ve kullanıcı yönetimi.
- `MANAGER`: mağaza stokları, raporlar, görev atama ve operasyon kontrolü.
- `STAFF`: kendisine izin verilen ürün/parti işlemleri, barkod tarama ve görev tamamlama.
Yetkiler sunucuda doğrulanır; arayüzde gizlemek tek başına güvenlik değildir.

## 6. Fonksiyonel kapsam
### MVP
- Kimlik doğrulama ve rol bazlı yetkilendirme
- Kategori ve ürün kataloğu; barkod benzersizliği/doğrulaması
- LOT/parti bazlı stok kabulü ve stok düzeltme
- SKT durum hesaplama ve 7/3 gün uyarı listesi
- FEFO tabanlı stok çıkışı (ilk sürümde uygulama içi test/manuel işlem)
- Personel görevi, görev durumu ve işlem geçmişi
- Yönetici web paneli, temel KPI ve CSV raporu
- API dokümantasyonu, testler ve Docker geliştirme ortamı

### Sonraki sürüm
- Flutter mobil uygulaması, kamera barkod tarama ve push bildirim
- OCR ile ambalaj tarih/LOT okuma (insan doğrulaması zorunlu)
- POS/kasa entegrasyonu (sağlayıcı API'si ve mutabakat tasarımı doğrulandıktan sonra)
- Çok mağazalı raporlama, indirim önerisi ve fire analizi

## 7. İş kuralları
- Stok adedi negatif olamaz; tüm miktarlar tam sayı ve pozitif olmalıdır.
- Aynı ürünün farklı LOT/SKT kayıtları ayrı partilerdir.
- Geçmiş SKT'li parti satışa/normal stok çıkışına uygun kabul edilmez; istisna yalnızca yetkili ve kayıtlı düzeltme akışıdır.
- FEFO sıralaması `expiration_date ASC, received_at ASC, id ASC` şeklinde deterministiktir.
- Kritik stok çıkışları transaction + satır kilidiyle atomik yapılır.
- SKT eşikleri mağaza yapılandırmasından okunur; varsayılanlar 7 ve 3 gündür.
- Tarih karşılaştırmaları mağazanın tanımlı saat dilimiyle yapılır; UTC saklama ve açık dönüşüm uygulanır.
- Bildirim tekrarları idempotent anahtarla engellenir.

## 8. Çözüm mimarisi
- **Backend/API:** Python + Django + Django REST Framework; iş kuralları servis katmanında.
- **Veritabanı:** PostgreSQL; ürün, parti, stok hareketi, görev ve audit kayıtları.
- **Önbellek/iş kuyruğu:** Redis; yalnızca cache ve gerektiğinde arka plan işlerinde.
- **Web:** Django Templates + HTMX + erişilebilir HTML/CSS; yönetici paneli.
- **Mobil:** Flutter; aynı REST API'yi kullanır.
- **Operasyon:** Docker Compose ile yerel servisler; `.env` ile sırlar.
- **Gelecek entegrasyonlar:** FCM bildirim, OCR adaptörü, POS sağlayıcı adaptörü.

## 9. Kazanımlar ve başarı ölçütleri
- SKT yaklaşan partilerin tek ekranda görülebilmesi.
- Manuel raf kontrolü yükünün ve gözden kaçan partilerin azaltılması.
- LOT bazında izlenebilir stok hareketi.
- Görevlerin sorumlu ve tamamlanma zamanı ile takip edilmesi.
- Raporlarda stok, risk ve fire görünürlüğü.
**Ölçülebilir MVP kabulü:** 7/3 gün eşikleri doğru hesaplanır; FEFO sırası testle kanıtlanır; eşzamanlı stok çıkışında negatif stok oluşmaz; rol dışı API erişimi reddedilir; kritik işlemler audit kaydı üretir.

## 10. Kapsam dışı / varsayımlar
- İlk sürümde gerçek POS bağlantısı garanti edilmez; sağlayıcı dokümanı ve test ortamı gerekir.
- OCR sonucu otomatik kesin veri sayılmaz; personel onayı olmadan LOT/SKT kaydı kesinleştirilmez.
- İndirim/raftan ayırma kararları market prosedürüne ve yetkili personele aittir.
- Donanım barkod okuyucu zorunlu değildir; mobil kamera sonraki fazdır.

## 11. Açık kararlar
- Mağaza/şube hiyerarşisi MVP'de tek mağaza mı, çok mağaza mı? Veri modeli `store_id` alanını genişlemeye hazır tutar.
- Web paneli MVP'de Django Templates + HTMX olarak sabitlenir.
- POS sağlayıcısı ve OCR motoru, entegrasyon fazında teknik keşifle seçilir.
