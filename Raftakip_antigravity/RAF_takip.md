# RAF_TAKIP | Proje Tanımı ve Gereksinimler

## Problem
Aynı barkoda sahip ürünler farklı tarihlerde ve LOT/parti numaralarıyla teslim edilir. Toplam stok sayısı, hangi partinin önce tüketilmesi gerektiğini göstermez. Yoğun marketlerde elle SKT kontrolü zaman alır; yaklaşan tarihler gözden kaçabilir, ürün kaybı artabilir.

## Çözüm
RafTakip ürün, barkod, LOT, SKT ve adet bilgisini birlikte yönetir. FEFO (First-Expired, First-Out) ile tarihi en yakın parti önceliklendirilir. Sistem 7 gün kala uyarı, 3 gün kala kritik uyarı üretir; personele kontrol/öne alma/raftan ayırma görevi verir. Kritik işlemler kullanıcı ve zaman bilgisiyle kaydedilir.

## Hedef kitle
- Birincil: market yöneticileri, mağaza müdürleri, reyon ve stok kabul çalışanları.
- İkincil: küçük/orta ölçekli market zincirleri.
- Kullanım: paketli ürün yoğunluğu ve SKT takibi ihtiyacı yüksek mağazalar.

## Kullanıcı rolleri
- ADMIN: sistem/mağaza yapılandırması ve kullanıcı yönetimi.
- MANAGER: stok, görev, rapor ve mağaza operasyonu.
- STAFF: yetkili ürün/parti işlemleri, barkod tarama ve görev tamamlama.
Yetki kontrolü her zaman backend'de yapılır.

## Fonksiyonel kapsam
### MVP
- Giriş, kullanıcı/rol yönetimi.
- Kategori ve ürün kataloğu, barkod doğrulama.
- LOT/parti bazlı stok kabulü ve stok düzeltme.
- 7/3 gün SKT uyarıları.
- Atomik FEFO stok çıkışı (ilk sürümde sistem içi işlem).
- Personel görevleri ve işlem geçmişi.
- Yönetici web paneli, KPI ve temel CSV raporu.
- API dokümantasyonu, test ve Docker geliştirme ortamı.

### Sonraki sürümler
- Flutter kamera barkod tarama ve push bildirim.
- OCR ile tarih/LOT okuma; personel onayı olmadan kayıt kesinleştirilmez.
- POS/kasa entegrasyonu; sağlayıcı API ve sandbox doğrulamasından sonra.
- Çok mağazalı raporlama, indirim önerisi ve fire analizi.

## Çözüm mimarisi
- Backend/API: Python + Django + Django REST Framework; domain kuralları servis katmanında.
- Veritabanı: PostgreSQL; ürün, parti, stok hareketi, görev ve audit kayıtları.
- Cache: Redis.
- Web: Django Templates + HTMX + Bootstrap; yönetici paneli.
- Mobil: Flutter; aynı REST API'yi kullanır.
- Operasyon: Docker Compose; sırlar .env/secret manager içinde.

## Temel iş kuralları
- Stok negatif olamaz; miktarlar pozitif tam sayıdır.
- Aynı ürünün farklı LOT/SKT kayıtları ayrı partilerdir.
- Geçmiş SKT'li parti normal satış/çıkışa uygun değildir.
- FEFO sırası: expiration_date ASC, received_at ASC, id ASC.
- Stok yazımları transaction + satır kilidiyle atomik yapılır.
- SKT eşikleri yapılandırılabilir; varsayılan 7 ve 3 gündür.
- Tarihler mağaza saat diliminde değerlendirilir; saklama standardı UTC'dir.
- Uyarı üretimi idempotent olmalıdır.

## Beklenen kazanımlar ve ölçütler
- SKT yaklaşan partiler tek ekranda görünür.
- Manuel raf kontrolü ve gözden kaçan partiler azalır.
- LOT bazında stok hareketi izlenir.
- Görevler sorumlu ve tamamlanma zamanı ile takip edilir.
- Yönetici stok, risk ve fire görünürlüğü kazanır.
**MVP kabulü:** 7/3 gün eşikleri, FEFO sırası, negatif stok engeli, rol dışı erişim reddi ve audit kaydı testlerle kanıtlanır.

## Kapsam dışı / açık kararlar
- İlk sürümde gerçek POS bağlantısı garanti edilmez.
- OCR sonucu mutlaka personelce doğrulanır.
- İndirim/raftan ayırma kararı market prosedürüne tabidir.
- Veri modeli store_id ile çok mağazaya genişlemeye hazır tutulur.
