# Faz 12: Flutter temel

**Amaç:** Feature-first, Riverpod, Dio, güvenli token saklama, login.
**Çıktı:** Mobil uygulama API'ye güvenli giriş yapar.

## TODO
- [x] Aktif faz öncesi `GEMINI.md` ve bu fazın ilgili kurallarını oku.
- [x] Mevcut kodu ve bağımlılıkları incele; var olan yapıyı sebepsiz değiştirme.
- [x] Uygulamayı küçük, test edilebilir parçalara böl.
- [x] Hata, boş durum, yetki ve sınır durumlarını ele al.
- [x] İlgili otomatik testleri ekle/çalıştır. (`flutter test` ile Faz 12 auth/interceptor/widget testleri dahil 13/13 test geçti.)
- [x] Lint/format ve migration kontrollerini çalıştır. (`dart format` uygulandı; `flutter analyze --no-fatal-infos` 0 hata, 0 uyarı ile geçti.)
- [x] Dokümantasyonu yalnızca değişen davranış kadar güncelle.

## Kapsam
Feature-first, Riverpod, Dio, güvenli token saklama, login

## Kabul kriterleri
- [x] Çıktı: Mobil uygulama API'ye güvenli giriş yapar.
- [x] İlgili testler başarılı.
- [x] Güvenlik ve erişim kontrolleri korunmuş.
- [x] Beklenmeyen kapsam genişlemesi yok.
- [x] Faz sonunda değişen dosyalar, komutlar, test sonuçları ve açık riskler kısa raporlanmış.

## Antigravity görev promptu
> Yalnızca Faz 12 dosyasındaki kapsamı uygula. Önce kısa plan ver, ardından küçük diff'lerle ilerle. `RAF_takip.md`, `TECH_STACK.md` ve ilgili `.agents/rules/` dosyalarını referans al. Testleri çalıştırmadan TODO işaretleme. Kapsam dışı refactor yapma.
