# RafTakip | Release Checklist (Faz 16)

## 1. Güvenlik (Security)
- [ ] `DJANGO_SETTINGS_MODULE=config.settings.prod` olarak ayarlandı (`DEBUG=False`).
- [ ] `DJANGO_SECRET_KEY` en az 50 karakterli rastgele üretim anahtarı ile tanımlandı (`change-me` kullanılmıyor).
- [ ] `DJANGO_ALLOWED_HOSTS` yalnızca üretim alan adlarını içeriyor.
- [ ] HTTPS / TLS aktif: `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`, `SECURE_HSTS_SECONDS=31536000`.
- [ ] `.env` ve gizli anahtarlar Git'e eklenmedi (`.gitignore` doğrulandı).
- [ ] JWT access ömrü <= 15 dk; refresh rotasyonu ve blacklist aktif.
- [ ] Login (`10/min`), refresh (`30/min`) ve barkod lookup (`120/min`) rate limitleri aktif.
- [ ] `python manage.py check --deploy --settings=config.settings.prod` uyarısız geçti.

## 2. Performans (Performance)
- [ ] Liste uçlarında sayfalama aktif (varsayılan 20, üst sınır 100).
- [ ] FEFO stok çıkışı `transaction.atomic` + `select_for_update` ile deterministik (`expiration_date, received_at, id`).
- [ ] N+1 sorgular `select_related` / `prefetch_related` ile önlenmiş; kritik alanlarda DB indeksleri mevcut.
- [ ] `CONN_MAX_AGE=60` ile DB bağlantı havuzu etkin.

## 3. Yedekleme ve Kurtarma (Backup & Restore)
- [ ] Migration öncesi tam veritabanı yedeği alındı:
  ```bash
  docker compose exec -T db pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc > backup_$(date +%Y%m%d_%H%M%S).dump
  ```
- [ ] Yedek geri yükleme testi doğrulandı:
  ```bash
  docker compose exec -T db pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists < backup_file.dump
  ```
- [ ] Yedekler uygulama sunucusu dışında güvenli alanda saklanıyor ve erişim kısıtlı.

## 4. Gözlemlenebilirlik (Observability)
- [ ] Liveness: `GET /api/v1/health/` -> `200 {"status": "ok"}`.
- [ ] Readiness: `GET /api/v1/ready/` -> `200 {"status": "ready"}` (DB hatasında `503 {"status": "unavailable"}`, iç detay sızdırmaz).
- [ ] Yapılandırılmış konsol logları (`LOGGING` -> `apps`, `django.request`) aktif; PII/secret loglanmıyor.
- [ ] OpenAPI şeması (`/api/v1/schema/`) güncel ve doğrulandı.

## 5. Yayın Öncesi Doğrulama Komutları
```bash
cd backend
python -m ruff check .
python -m pytest -q
python manage.py makemigrations --check --dry-run
```
