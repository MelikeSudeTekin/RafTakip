# Faz 03: Kimlik ve yetki

**Amaç:** Custom user, JWT, ADMIN/MANAGER/STAFF ve mağaza kapsamı.
**Çıktı:** Yetkisiz ve rol dışı istekler reddedilir.

## TODO
- [ ] GEMINI.md ve bu fazın ilgili kurallarını oku.
- [ ] Mevcut kodu/bağımlılıkları incele; sebepsiz yapısal değişiklik yapma.
- [ ] Uygulamayı küçük, test edilebilir parçalara böl.
- [ ] Hata, boş durum, yetki ve sınır durumlarını ele al.
- [ ] Otomatik testleri ekle/çalıştır.
- [ ] Lint, format ve gerekiyorsa migration kontrollerini çalıştır.
- [ ] Dokümantasyonu yalnızca değişen davranış kadar güncelle.

## Kapsam
Custom user, JWT, ADMIN/MANAGER/STAFF ve mağaza kapsamı

## Kabul kriterleri
- [ ] Yetkisiz ve rol dışı istekler reddedilir.
- [ ] İlgili testler başarılı.
- [ ] Güvenlik ve erişim kontrolleri korunmuş.
- [ ] Kapsam dışı refactor yapılmamış.
- [ ] Değişen dosyalar, testler, riskler ve sonraki adım raporlanmış.

## Antigravity promptu
> Yalnızca Faz 03 kapsamını uygula. Önce kısa plan ver, küçük diff'lerle ilerle. RAF_takip.md, TECH_STACK.md ve ilgili .agents/rules dosyalarını kullan. Testleri çalıştırmadan TODO işaretleme.
