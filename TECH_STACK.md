# RafTakip | Sabit Teknoloji Matrisi

Sürüm hedefleri 14.12.2026 tarihinde kontrol edilmiştir. Patch sürümleri güvenlik güncellemeleriyle değişebilir; değişiklik PR ve testle yapılır. Beta/preview kullanılmaz.

| Katman | Teknoloji | Sabit sürüm / kural |
|---|---|---|
| Runtime | Python | 3.14.11 |
| Backend | Django | 5.2.20 LTS |
| API | Django REST Framework | 3.18.3 |
| Database | PostgreSQL | 18.7 |
| Cache | Redis | 8.4.10 |
| Mobile SDK | Flutter | 3.50.3 stable |
| Language | Dart | 3.14.3 (Flutter 3.50.3 ile gelen) |
| Web UI | Django Templates | Django 5.2.20 |
| Progressive UI | HTMX | 2.0.8 |
| Web CSS | Bootstrap | 5.3.8; tema tokenları projeye ait |
| Container | Docker Compose | Compose Specification; Docker Engine 27+ |
| API schema | drf-spectacular | 0.29.0 |
| Auth | djangorestframework-simplejwt | 5.5.1 |
| Python DB driver | psycopg | 3.2.12 |
| Python test | pytest | 8.4.2; pytest-django 4.11.1 |
| Mobile state | Riverpod | 3.0.3 |
| Mobile HTTP | Dio | 5.9.0 |
| Mobile barcode | mobile_scanner | 7.1.3 |
| Mobile secure storage | flutter_secure_storage | 10.0.0 |

## Sürüm ilkeleri
- Python 3.15, Django 6.x, PostgreSQL 19 gibi daha yeni ana sürümler otomatik yükseltilmez; uyumluluk ve destek penceresi değerlendirilir.
- Tüm doğrudan bağımlılıklar tam sürümle kilitlenir; transitif bağımlılıklar lock dosyasıyla sabitlenir.
- Flutter SDK `3.50.3` ve Dart `3.14.3` olarak CI/local ortamında doğrulanır.
- Paket sürümü burada yazılı sürümle çakışıyorsa sessizce güncelleme yapma; önce uyumluluk testi ve karar kaydı üret.
- Güvenlik yamaları geciktirilmez; güncelleme küçük PR + test ile yapılır.
