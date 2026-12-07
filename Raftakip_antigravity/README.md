# RafTakip - Akıllı Son Kullanma Tarihi ve Stok Takip Sistemi

> **Proje Türü:** Web ve Mobil Destekli Akıllı Market Stok / Ürün Takip Sistemi  
> **Geliştirme Platformu:** Google Antigravity (AGY)  
> **Teknolojiler:** Python, Django REST Framework, PostgreSQL 16, Redis 7, Flutter 3.x, Docker  
> **Yol Haritası:** 16 Modüler Faz (Her faz bağımsız Markdown dosyasında)

---

## 🎯 Projenin Amacı ve Çözülen Problem

Marketlerde aynı barkoda sahip ürünlerin farklı tarihlerde gelen stokları (parti / LOT) bulunmaktadır. Geleneksel sistemler yalnızca toplam stok miktarını tuttuğu için hangi ürünün son kullanma tarihinin daha yakın olduğunu takip edemez; bu da çalışanların rafları sürekli manuel kontrol etmesine ve ürünlerin gözden kaçarak çöpe gitmesine (gıda ve ciro israfına) yol açar.

**RafTakip**, aynı barkoda sahip ürünleri farklı parti (LOT) ve Son Kullanma Tarihleri (SKT) ile takip eder:
- **FEFO (First-Expired, First-Out):** Satış ve rafta önceliklendirme daima tarihi en yakın üründen başlar.
- **Otomatik Uyarı Motoru:** SKT'sine 7 gün kala sarı, 3 gün kala kırmızı alarm üretir.
- **Personel Görev Sistemi:** Tarihi yaklaşan ürünler için reyon çalışanına anında "Öne Al", "İndirime Al" veya "Raftan Ayır" görevleri atar.
- **Değişmez Denetim İzi (Audit Log):** Kimin hangi işlemi ne zaman yaptığı saniyesine kadar kayıt altındadır.

---

## 📂 Proje Dosyaları ve Şablon Yapısı

Bu paket, hocanızın belirlediği tüm kriterlere (**Güvenlik**, **Hız/Performans**, **UI/UX Deneyimi**, **Token Dostu Yol Haritası**, **Modern Şablon**) tam uyumlu olarak hazırlanmıştır:

| Dosya / Dizin | Açıklama |
| :--- | :--- |
| `ROADMAP.md` | **Master Yol Haritası & İndeks:** 16 faza genel bakış ve Antigravity yönlendirme merkezi. |
| `phases/` | **16 Modüler Faz Dosyası:** Her fazın kendi hedefi, checklist'i, kriterleri ve hazır prompt şablonu (`phase_01_...md` ile `phase_16_...md` arası). |
| `GEMINI.md` | **Antigravity Kök Kural Dosyası:** Ajanın uymak zorunda olduğu mimari, güvenlik, performans ve token bütçesi ilkeleri. |
| `.agents/rules/` | **Özelleştirilmiş Kural Modülleri:** `security.md`, `performance.md`, `token_optimization.md`. |
| `ANTIGRAVITY_GUIDE.md` | **Antigravity Kullanım Kılavuzu:** Slash komutları (`/plan`, `/compact`, `/goal`), token tasarrufu ve geliştirme rehberi. |
| `ARCHITECTURE.md` | **Sistem Mimarisi:** Mimari diyagram, FEFO sekans akışı, ER veritabanı şeması ve dizin yapısı. |
| `docker-compose.yml` | PostgreSQL 16 ve Redis 7 servislerini tek komutla ayağa kaldıran yapılandırma. |
| `.env.example` | Güvenlik parametreleri ve çevre değişkenleri şablonu. |

---

## 🗺️ 16 Modüler Fazın Listesi (`phases/`)

1. **Faz 01:** Modern Proje Kurulumu, Docker & Ortam Hazırlığı
2. **Faz 02:** Veritabanı Şeması, Modeller & İndeksler
3. **Faz 03:** Kimlik Doğrulama, Kullanıcı Yönetimi & RBAC
4. **Faz 04:** Ürün Kataloğu, Barkod Doğrulama & Redis Önbellek
5. **Faz 05:** Parti (LOT) Yönetimi ve Stok Kabulü
6. **Faz 06:** FEFO (First-Expired, First-Out) Stok Çıkış Motoru
7. **Faz 07:** Değişmez Denetim İzi (Audit Trail) & Güvenlik Kayıtları
8. **Faz 08:** Otomatik SKT Tarama Motoru & Arka Plan Cron
9. **Faz 09:** Personel Görev Motoru ve İş Akışları
10. **Faz 10:** Anlık Bildirim Sistemi (Push & In-App Alerts)
11. **Faz 11:** Flutter Mobil Mimari, Durum Yönetimi & Güvenli Giriş
12. **Faz 12:** Mobil Barkod Tarayıcı & Yüksek Kontrastlı UI/UX
13. **Faz 13:** Mobil Görev Tamamlama & Hızlı Parti Kabulü
14. **Faz 14:** Yönetici Web Paneli, KPI Göstergeleri & Raporlama
15. **Faz 15:** Kasa/POS Entegrasyonu, OCR Tarih Okuma & İndirim Motoru
16. **Faz 16:** Testler, Performans Yük Testi, Güvenlik Denetimi & Hoca Sunumu

---

## 🚀 Hızlı Başlangıç

### 1. Antigravity Çalışma Alanı Olarak Ayarlama
Bu projeyi geliştirmek için Antigravity'de bu klasörü (`raftakip`) aktif çalışma alanı (workspace) olarak açınız.

### 2. Docker Servislerini Başlatma
```bash
docker-compose up -d
```
PostgreSQL (5432) ve Redis (6379) konteynerları otomatik olarak başlayacaktır.

### 3. Geliştirmeye Başlama
`ROADMAP.md` indeksindeki `phases/phase_01_project_setup_and_tooling.md` dosyasını açıp altındaki hazır prompt ile geliştirmeye başlayabilirsiniz.
