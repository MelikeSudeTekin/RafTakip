# Faz 01: Modern Proje Kurulumu, Docker & Ortam Hazırlığı
# Kapsam: Altyapı, Konteynerizasyon, Linter & Antigravity Entegrasyonu

> **Ön Koşul:** Yok  
> **Hedef:** Dockerize edilmiş, linter ve pre-commit kontrollerine sahip, izole ve güvenli geliştirme ortamının kurulması.  
> **Token İpucu:** Bu fazı Antigravity'ye verirken yalnızca ortam ve konfigürasyon dosyalarını hedefleyin.

---

## 🎯 Kriter Değerlendirmesi
- **Güvenlik:** `.env` dosyasının `.gitignore` ile korunması, açık portların sadece geliştirme ortamında izole tutulması.
- **Hız/Performans:** PostgreSQL 16 Alpine ve Redis 7 Alpine hafif imajlarının kullanımı, hızlı konteyner ayağa kalkma süresi.
- **Token Dostu:** Proje bağımlılıklarının (`requirements.txt`, `pubspec.yaml`) tek tek değil, optimize edilmiş sürümlerle baştan tanımlanması.
- **Modern Şablon:** Docker Compose multi-service yapısı, PEP 8 linter (flake8, black) yapılandırması.

---

## 📋 TODO Kontrol Listesi

- [ ] **1.1. Git ve Güvenlik Yapılandırması**
  - [ ] Git deposunun ilklendirilmesi (`git init`).
  - [ ] Kapsamlı `.gitignore` dosyasının doğrulanması (Python, Django, Flutter, `.env`, SQLite, loglar).
  - [ ] `.env.example` dosyasının incelenmesi ve `backend/.env` dosyasının türetilmesi.
- [ ] **1.2. Docker Compose Altyapısının Kurulması**
  - [ ] `docker-compose.yml` dosyasının doğrulanması:
    - PostgreSQL 16 Alpine servisi (Healthcheck ve persistent volume ile).
    - Redis 7 Alpine servisi (Healthcheck ile).
    - Django Backend API servisi.
  - [ ] `docker-compose up -d` komutu ile DB ve Redis'in ayağa kaldırılıp bağlantının test edilmesi.
- [ ] **1.3. Django REST Framework Çekirdek Kurulumu**
  - [ ] Sanal ortam (venv) veya Docker üzerinde Django projesinin oluşturulması: `django-admin startproject config .`
  - [ ] `config/settings.py` içinde `INSTALLED_APPS` (rest_framework, rest_framework_simplejwt, corsheaders, drf_spectacular) ayarlanması.
  - [ ] Veritabanı motorunun `django.db.backends.postgresql` olarak `.env` üzerinden bağlanması.
  - [ ] `drf-spectacular` ile `/api/schema/`, `/api/docs/` Swagger endpoint'lerinin tanımlanması.
- [ ] **1.4. Kod Kalitesi ve Linter Kurulumu**
  - [ ] `flake8`, `black` ve `isort` konfigürasyonlarının (`setup.cfg` veya `pyproject.toml`) oluşturulması.
  - [ ] Pre-commit hook hazırlığı.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 01'i uygulayacağız.
Lütfen 'phases/phase_01_project_setup_and_tooling.md' dosyasındaki adımları incele.
GEMINI.md kurallarına sadık kalarak 'backend/config/settings.py' ve 'backend/config/urls.py' dosyalarını yapılandır.
PostgreSQL ve Redis bağlantılarını .env üzerinden oku ve drf-spectacular Swagger ayarlarını ekle.
Sadece bu iki dosyayı düzenle.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. `docker-compose up -d` komutu hatasız tamamlanmalı, `db` ve `redis` sağlıklı (healthy) durumda olmalı.
2. `python manage.py runserver` çalıştığında `http://localhost:8000/api/docs/` üzerinden Swagger UI açılmalı.
