# Faz 15: OCR ve POS keşfi

**Amaç:** OCR prototipi + insan doğrulama; POS sağlayıcı sözleşmesi ve sandbox.
**Çıktı:** Entegrasyon riskleri ve kabul testleri dokümante edilir.

## TODO
- [x] Aktif faz öncesi `GEMINI.md` ve bu fazın ilgili kurallarını oku.
- [x] Mevcut kodu ve bağımlılıkları incele; var olan yapıyı sebepsiz değiştirme.
- [x] Uygulamayı küçük, test edilebilir parçalara böl.
- [x] Hata, boş durum, yetki ve sınır durumlarını ele al.
- [x] İlgili otomatik testleri ekle/çalıştır.
- [x] Lint/format ve migration kontrollerini çalıştır.
- [x] Dokümantasyonu yalnızca değişen davranış kadar güncelle.

## Kapsam
OCR prototipi + insan doğrulama; POS sağlayıcı sözleşmesi ve sandbox

## Kabul kriterleri
- [x] Çıktı: Entegrasyon riskleri ve kabul testleri dokümante edilir.
- [x] İlgili testler başarılı.
- [x] Güvenlik ve erişim kontrolleri korunmuş.
- [x] Beklenmeyen kapsam genişlemesi yok.
- [x] Faz sonunda değişen dosyalar, komutlar, test sonuçları ve açık riskler kısa raporlanmış.

## Antigravity görev promptu
> Yalnızca Faz 15 dosyasındaki kapsamı uygula. Önce kısa plan ver, ardından küçük diff'lerle ilerle. `RAF_takip.md`, `TECH_STACK.md` ve ilgili `.agents/rules/` dosyalarını referans al. Testleri çalıştırmadan TODO işaretleme. Kapsam dışı refactor yapma.
