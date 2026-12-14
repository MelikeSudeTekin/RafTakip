# RafTakip | Yol Haritası

> Token dostu ana indeks. Her fazın kapsamı ve TODO listesi kendi dosyasındadır. Sıra korunur; fazlar test/çıktı ölçütleri sağlanınca kapatılır.

## İlerleme
- [ ] FAZ-00 — Proje başlangıcı ve kararlar
- [ ] FAZ-01 — Mimari ve domain modeli
- [ ] FAZ-02 — Backend temeli ve kimlik doğrulama
- [ ] FAZ-03 — Ürün kataloğu ve barkod
- [ ] FAZ-04 — LOT bazlı stok ve hareketler
- [ ] FAZ-05 — SKT motoru ve uyarılar
- [ ] FAZ-06 — Görevler ve denetim kayıtları
- [ ] FAZ-07 — Web yönetim paneli
- [ ] FAZ-08 — Flutter mobil temel
- [ ] FAZ-09 — Mobil barkod ve operasyon akışları
- [ ] FAZ-10 — Raporlama ve gösterge paneli
- [ ] FAZ-11 — Entegrasyon hazırlığı (POS/OCR)
- [ ] FAZ-12 — Güvenlik, test, dağıtım ve MVP kapanışı

## Faz dosyaları
- [FAZ-00](docs/roadmap/FAZ-00-baslangic.md)
- [FAZ-01](docs/roadmap/FAZ-01-mimari-domain.md)
- [FAZ-02](docs/roadmap/FAZ-02-backend-temel.md)
- [FAZ-03](docs/roadmap/FAZ-03-urun-barkod.md)
- [FAZ-04](docs/roadmap/FAZ-04-lot-stok.md)
- [FAZ-05](docs/roadmap/FAZ-05-skt-uyarilari.md)
- [FAZ-06](docs/roadmap/FAZ-06-gorev-audit.md)
- [FAZ-07](docs/roadmap/FAZ-07-web-panel.md)
- [FAZ-08](docs/roadmap/FAZ-08-flutter-temel.md)
- [FAZ-09](docs/roadmap/FAZ-09-mobil-operasyon.md)
- [FAZ-10](docs/roadmap/FAZ-10-raporlama.md)
- [FAZ-11](docs/roadmap/FAZ-11-pos-ocr-hazirlik.md)
- [FAZ-12](docs/roadmap/FAZ-12-hardening-release.md)

## Çalışma protokolü
1. Aynı anda yalnızca bir aktif faz.
2. Önce ilgili faz dosyası ve AI kuralları okunur.
3. Her TODO küçük, doğrulanabilir commit'lere bölünür.
4. Kod + test + dokümantasyon birlikte tamamlanır.
5. Fazın kabul ölçütleri geçmeden sonraki faza geçilmez.
6. Yeni kapsam değişikliği önce `RAF_takip.md` ve ilgili fazda kayda alınır.

## Git akışı
- `main`: kararlı ve gözden geçirilmiş durum.
- `docs/project-blueprint`: bu planlama belgelerinin çalışma dalı.
- Özellik dalları: `feat/<kisa-konu>`; hata düzeltme: `fix/<kisa-konu>`.
- Her faz sonunda PR, test özeti ve kabul kriteri kontrolü.
