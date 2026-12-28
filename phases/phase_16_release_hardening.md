# Faz 16: Yayın hazırlığı

**Amaç:** Güvenlik, performans, yedekleme, gözlemlenebilirlik, demo.
**Çıktı:** Release checklist ve sunum senaryosu tamamlanır.

## TODO
- [x] Aktif faz öncesi `GEMINI.md` ve bu fazın ilgili kurallarını oku.
- [x] Mevcut kodu ve bağımlılıkları incele; var olan yapıyı sebepsiz değiştirme.
- [x] Uygulamayı küçük, test edilebilir parçalara böl.
- [x] Hata, boş durum, yetki ve sınır durumlarını ele al.
- [x] İlgili otomatik testleri ekle/çalıştır.
- [x] Lint/format ve migration kontrollerini çalıştır.
- [x] Dokümantasyonu yalnızca değişen davranış kadar güncelle.

## Kapsam
Güvenlik, performans, yedekleme, gözlemlenebilirlik, demo

## Kabul kriterleri
- [x] Çıktı: Release checklist ve sunum senaryosu tamamlanır.
- [x] İlgili testler başarılı.
- [x] Güvenlik ve erişim kontrolleri korunmuş.
- [x] Beklenmeyen kapsam genişlemesi yok.
- [x] Faz sonunda değişen dosyalar, komutlar, test sonuçları ve açık riskler kısa raporlanmış.

## Antigravity görev promptu
> Yalnızca Faz 16 dosyasındaki kapsamı uygula. Önce kısa plan ver, ardından küçük diff'lerle ilerle. `RAF_takip.md`, `TECH_STACK.md` ve ilgili `.agents/rules/` dosyalarını referans al. Testleri çalıştırmadan TODO işaretleme. Kapsam dışı refactor yapma.
