# RafTakip | Teknoloji ve Sürüm Matrisi

Sürüm hedefleri 14.12.2026 tarihinde kontrol edilmiştir. Beta sürüm kullanılmaz; güncellemeler test ve PR ile yapılır.

| Katman | Teknoloji | Sabit sürüm |
|---|---|---|
| Runtime | Python | 3.14.11 |
| Backend | Django | 5.2.20 LTS |
| API | Django REST Framework | 3.18.3 |
| Database | PostgreSQL | 18.7 |
| Cache | Redis | 8.4.10 |
| Mobile SDK | Flutter | 3.50.3 stable |
| Language | Dart | 3.14.3 |
| Web UI | Django Templates | Django 5.2.20 |
| Progressive UI | HTMX | 2.0.8 |
| CSS | Bootstrap | 5.3.8 |
| API schema | drf-spectacular | 0.29.0 |
| Auth | djangorestframework-simplejwt | 5.5.1 |
| DB driver | psycopg | 3.2.12 |
| Python tests | pytest / pytest-django | 8.4.2 / 4.11.1 |
| Mobile state | Riverpod | 3.0.3 |
| Mobile HTTP | Dio | 5.9.0 |
| Barcode | mobile_scanner | 7.1.3 |
| Secure storage | flutter_secure_storage | 10.0.0 |

## Sürüm ilkeleri
- Python 3.15 ve Django 6.x otomatik yükseltilmez; uyumluluk ve destek penceresi ayrıca değerlendirilir.
- Doğrudan bağımlılıklar tam sürümle kilitlenir; transitifler lock dosyasıyla sabitlenir.
- Flutter SDK 3.50.3 ve Dart 3.14.3 CI/local ortamında doğrulanır.
- Paket sürümüyle çakışma varsa sessizce güncelleme yapılmaz; karar kaydı ve test gerekir.
- Güvenlik yamaları küçük PR ve testlerle geciktirilmeden alınır.
