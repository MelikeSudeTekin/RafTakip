# RafTakip | Detaylı Kullanım Kılavuzu

**RafTakip**, market ve perakende mağazalarında ürünlerin **barkod, LOT/parti, son kullanma tarihi (SKT)** ve stok miktarlarını tek merkezden yönetmek için geliştirilmiş web + mobil sistemdir.

Bu kılavuz; sistemi ilk kez kuracak geliştiriciler, mağaza yöneticileri (`MANAGER`/`ADMIN`) ve saha personeli (`STAFF`) için tüm ekranları ve iş kurallarını adım adım açıklar.

---

## 1. Sistem Nasıl Çalışır? (Temel Kavramlar)

1. **Ürün (Catalog):** Mağazada satılan her ürünün tekil bir **barkodu**, adı, kategorisi ve SKU kodu vardır.
2. **LOT / Parti (LotBatch):** Aynı ürün farklı tarihlerde ve farklı SKT'lerle mağazaya girer. Her teslimat ayrı bir **LOT** olarak kaydedilir (örn. `LOT-SUT-001`, SKT: `2027-01-15`, Miktar: `24`).
3. **Aktif Stok vs. SKT Geçmiş Stok:**
   - **Toplam Aktif Stok** yalnızca **SKT'si henüz geçmemiş** ve satılabilir partilerin toplamını gösterir.
   - SKT'si dolan bir parti rafta fiziksel olarak durmaya devam etse bile **SKT Geçmiş** durumuna geçer, aktif stoka eklenmez ve normal satış/FEFO çıkışıyla düşülemez.
4. **FEFO (First-Expired, First-Out):** Normal stok çıkışında sistem, hangi partiyi seçeceğinizi sormaz; **SKT'si en yakın aktif partiden başlayarak** otomatik düşüm yapar.
5. **SKT Uyarı Eşikleri:** Mağaza bazında tanımlanır (varsayılan: **7 gün kala Uyarı**, **3 gün kala Kritik**).

---

## 2. Kurulum ve İlk Çalıştırma

### Seçenek A: Docker Compose ile (PostgreSQL + Redis + Backend)
1. Kök dizinde `.env.example` dosyasını `.env` olarak kopyalayın ve `POSTGRES_PASSWORD` ile `DJANGO_SECRET_KEY` alanlarını doldurun.
2. Servisleri başlatın:
   ```bash
   docker compose up -d --build
   ```
3. Örnek verileri yükleyin:
   ```bash
   docker compose exec backend python manage.py seed_demo_data
   ```

### Seçenek B: Yerel Geliştirme (Docker olmadan SQLite ile)
Windows PowerShell üzerinden:
```powershell
$env:DJANGO_SETTINGS_MODULE="config.settings.local"
$env:DJANGO_USE_SQLITE="1"
backend\.venv\Scripts\python.exe backend\manage.py migrate --noinput
backend\.venv\Scripts\python.exe backend\manage.py seed_demo_data
backend\.venv\Scripts\python.exe backend\manage.py runserver 0.0.0.0:8000
```
> **Not:** `0.0.0.0:8000` ile başlatıldığında aynı Wi-Fi ağındaki telefonlar da bilgisayarın IP adresi üzerinden sunucuya bağlanabilir.

### Seçenek C: Android Telefon İçin APK Derleme
1. Bilgisayarın yerel Wi-Fi IP adresini öğrenin (`ipconfig` → `IPv4 Address`, örn. `10.87.0.178`).
2. `mobile/android/app/src/main/AndroidManifest.xml` dosyasında yerel `http://` testleri için `android:usesCleartextTraffic="true"` ayarının açık olduğundan emin olun (canlı ortamda HTTPS kullanıldığında kaldırılmalıdır).
3. APK'yı derleyin:
   ```bash
   cd mobile
   flutter build apk --release --dart-define=API_BASE_URL=http://<BILGISAYAR_IP>:8000/api/v1
   ```
4. Oluşan `mobile/build/app/outputs/flutter-apk/app-release.apk` dosyasını telefona kurun.

---

## 3. Roller ve Demo Giriş Bilgileri

`seed_demo_data` komutu `DEMO-01` (**RafTakip Demo Market**) mağazasını ve aşağıdaki hesapları oluşturur (**varsayılan şifre:** `DemoPass123!`):

| Kullanıcı | Rol | Web Paneli Erişimi | Mobil Uygulama Yetkisi |
|---|---|---|---|
| `demo_admin` | **ADMIN** | `/dashboard/`, `/inventory/`, `/tasks/`, `/admin/` | Barkod tarama, LOT kabulü, FEFO çıkış, Fire/Düzelt |
| `demo_manager` | **MANAGER** | `/dashboard/`, `/inventory/`, `/tasks/` | Barkod tarama, LOT kabulü, FEFO çıkış, Fire/Düzelt |
| `demo_staff` | **STAFF** | Yalnızca `/tasks/` (Görevler) | Barkod tarama, LOT kabulü, FEFO hızlı çıkış |

> **Önemli Notlar:**
> - `seed_demo_data` ile oluşan `demo_admin` hesabına varsayılan olarak `store` atanmaz; mobil uygulamada mağaza görünmesi ve `/admin/` panelinde tüm modelleri görebilmek için yönetici hesabına `is_superuser=True` ve `store=DEMO-01` atanmalıdır.
> - Güvenlik gereği arayüz gizlemeleri tek başına yeterli değildir; tüm rol ve mağaza sınırları backend tarafından zorunlu tutulur.

---

## 4. Web Yönetici Paneli Adım Adım Kullanım (`http://127.0.0.1:8000/`)

### 4.1. Giriş Yapma (`/login/`)
- Tarayıcıdan `http://127.0.0.1:8000/` adresine gidin.
- `demo_admin` veya `demo_manager` ile giriş yaptığınızda doğrudan **Panel & Risk** (`/dashboard/`) ekranına yönlendirilirsiniz.
- `demo_staff` ile giriş yaptığınızda yalnızca **Görevler** (`/tasks/`) ekranına yönlendirilirsiniz.

### 4.2. Panel & Risk Ekranı (`/dashboard/`)
- **KPI Kartları:** Toplam aktif stok, yaklaşan SKT uyarıları (Uyarı / Kritik / Süresi Geçmiş) ve açık görev sayılarını özetler.
- **SKT Taraması Tetikle:** Mağazadaki tüm aktif partileri mağaza saat dilimine (`Europe/Istanbul`) göre tarar ve yeni uyarıları üretir.
- **Filtreleme:** Uyarı seviyesi, onay durumu (`Açık` / `Onaylı`), kategori veya ürün adına göre listeyi daraltabilirsiniz.
- **Uyarı Onayla:** Kontrol ettiğiniz bir SKT uyarısını onaylandı olarak işaretleyebilirsiniz.

### 4.3. Stok & FEFO Yönetimi (`/inventory/`)
Bu sayfada üç ana işlem formu bulunur:
1. **Yeni LOT Kabulü (Ürün Girişi):**
   - Katalogda kayıtlı ürünün **barkodunu**, **LOT numarasını**, **SKT tarihini** ve **gelen adedini** girip **LOT Kabul Et** butonuna basın.
   - Girilen LOT hemen aktif stok listesine eklenir.
2. **FEFO Stok Çıkışı:**
   - Ürün barkodu ve çıkış adedi girildiğinde sistem en yakın SKT'li aktif partiden başlayarak otomatik düşüm yapar (gerekirse birden fazla partiden sırayla düşer).
3. **Stok Düzelt / Fire:**
   - Süresi dolmuş, bozulmuş veya sayım farkı olan partilerde **Artır / Azalt** yönünü, hareket türünü (örn. `WASTE` / Fire) ve zorunlu **sebep** açıklamasını girerek kayıt oluşturun.
4. **CSV Rapor İndir:**
   - Sayfa sağ üstündeki **CSV Rapor İndir** butonu (`/reports/expiry-waste.csv`) ile SKT ve fire raporunu Excel'de açılabilir CSV olarak indirebilirsiniz.

### 4.4. Görevler (`/tasks/`)
- **Görev Oluşturma (`ADMIN`/`MANAGER`):** Başlık, açıklama, öncelik, kategori/lot ilişkisi ve atanacak personeli seçerek yeni görev oluşturabilirsiniz.
- **Durum Güncelleme:** Personel ve yöneticiler görevleri `OPEN` → `IN_PROGRESS` → `COMPLETED` (veya `CANCELLED`) adımlarıyla güncelleyebilir.

### 4.5. Kataloga Yeni Ürün / Kategori / Kullanıcı Ekleme (`/admin/`)
- Web panelindeki **Yeni LOT Kabulü** formu yalnızca katalogda zaten tanımlı barkodlar için stok girişi yapar.
- Henüz sistemde olmayan yeni bir ürün, kategori, mağaza veya kullanıcı eklemek için:
  1. `http://127.0.0.1:8000/admin/` adresine süper kullanıcı yetkili hesapla giriş yapın.
  2. **Catalog → Categories** üzerinden kategori, **Catalog → Products** üzerinden barkodlu yeni ürün ekleyin.
  3. **Accounts → Users** üzerinden yeni kullanıcı oluşturup `Role` ve `Store` alanlarını atayın.

---

## 5. Mobil Uygulama Adım Adım Kullanım (Flutter)

### 5.1. Giriş ve Ana Ekran
1. Uygulamayı açıp kullanıcı adı ve parola ile giriş yapın (JWT access/refresh token güvenli depoda saklanır ve süresi dolduğunda otomatik yenilenir).
2. Ana ekranda kullanıcı adınız, rolünüz, atanmış mağazanız ve **Barkod Tara** butonu görünür.

### 5.2. Barkod Okutma ve Manuel Giriş
1. **Barkod Tara** butonuna dokunun.
2. Kamera izni verildiyse ürün barkodunu kameraya okutun.
3. Kamera izni reddedildiyse veya barkod okunamıyorsa ekran altındaki **manuel barkod girişi** alanına barkodu yazıp arayın.
4. Test için demo barkodlar:
   - `8690000000017` (*Gunluk Sut 1L*)
   - `8690000000024` (*Suzme Yogurt 500g*)
   - `8690000000031` (*Tam Bugday Biskuvi*)

### 5.3. Ürün ve LOT İşlemleri Ekranı
Barkod eşleştiğinde açılan ekranda şunları yapabilirsiniz:
- **Toplam Aktif Stok:** Yalnızca SKT'si geçmemiş partilerin toplamını gösterir.
- **Yeni LOT:** Aynı ürüne yeni parti numarası, gelecek tarihli SKT ve miktar ekleyerek aktif stoğu artırır.
- **FEFO Çıkış:** Aktif stok `> 0` olduğunda aktifleşir; girdiğiniz adedi en yakın SKT'li aktif partiden düşer.
- **LOT Listesi (FEFO Sıralı):** Ürüne ait tüm partileri SKT sırasıyla ve durum rozetleriyle (`Güvenli`, `Uyarı`, `Kritik`, `SKT Geçmiş`) listeler.
- **Fire / Düzelt (`MANAGER` / `ADMIN`):** Özellikle `SKT Geçmiş` etiketli partileri raftan düşmek veya sayım düzeltmesi yapmak için zorunlu sebep açıklamasıyla stok azaltma/artırma işlemi yapar.

---

## 6. Sık Sorulan Sorular ve Sorun Giderme

- **"Sunucu yanıt vermedi. Bağlantınızı kontrol edip tekrar deneyin."**
  - Telefon ve bilgisayarın aynı Wi-Fi ağında olduğundan emin olun.
  - Django'nun `127.0.0.1:8000` yerine `0.0.0.0:8000` üzerinde çalıştığını ve `ALLOWED_HOSTS` ayarının yerel IP'yi kabul ettiğini kontrol edin.
  - APK'nın bilgisayarın güncel Wi-Fi IP'si ile (`--dart-define=API_BASE_URL=http://<IP>:8000/api/v1`) derlendiğinden emin olun.
- **"Atanmış mağaza yok" görünüyor:**
  - `/admin/` → **Kullanıcılar** bölümünden ilgili kullanıcıya bir `Store` atayın, ardından mobil uygulamadan çıkış yapıp tekrar giriş yapın.
- **Altta LOT adedi görünüyor ama "Toplam Aktif Stok: 0" yazıyor:**
  - Alttaki partinin SKT tarihi bugünden eski olduğu için **SKT Geçmiş** durumundadır. Tarihi geçmiş stok satılabilir aktif stoka dahil edilmez; **Yeni LOT** ile güncel tarihli parti ekleyebilir, eski partiyi **Fire / Düzelt** ile düşebilirsiniz.
- **Web'de `/admin/` açılıyor ama modeller görünmüyor:**
  - Kullanıcının `is_staff=True` yanında `is_superuser=True` (veya ilgili model izinleri) olmalıdır.

---

## 7. API Dokümantasyonu

Backend çalışırken tüm REST API uç noktalarını tarayıcıdan inceleyip test edebilirsiniz:
- **Swagger UI:** `/api/v1/docs/`
- **ReDoc:** `/api/v1/redoc/`
- **OpenAPI Şeması:** `/api/v1/schema/`
- **Sağlık Kontrolleri:** `/api/v1/health/` ve `/api/v1/ready/`
