# RafTakip | Antigravity Proje Kuralları

Bu dosya proje kök kurallarıdır. Her görevde geçerlidir.

## Öncelik
1. `RAF_takip.md` ürün gereksinimleri
2. `TECH_STACK.md` sürüm matrisi
3. `ROADMAP.md` ve yalnızca aktif `phases/phase_XX_*.md`
4. `.agents/rules/` altındaki ilgili kalite kuralları

## Çalışma biçimi
- Kod yazmadan önce aktif fazın TODO listesini ve kabul kriterlerini oku.
- Önce 3-7 maddelik plan ver; kapsamı büyütme.
- Küçük, geri alınabilir diff üret. İlgisiz dosyaları düzenleme.
- Mevcut dosyayı okumadan üzerine yazma/silme.
- Eksik gereksinimde tahmin yürütme; varsayımı açıkça belirt ve en az riskli yolu seç.
- Her değişiklikte uygun test/lint çalıştır; sonuçları raporla.
- TODO yalnızca kod + test + kabul kriteri tamamlandıysa işaretlenir.
- Faz sonunda değişen dosyalar, testler, bilinen riskler ve sonraki adımı özetle.

## Mimari sınırlar
- İş kuralları Django service/domain katmanında; serializer/view içinde iş mantığı biriktirme.
- API sürümü `/api/v1/` altında.
- Web ve Flutter aynı backend sözleşmesini kullanır.
- DB yazımları transaction içinde; stok kritik işlemleri kilitleme içerir.
- ORM dışı SQL gerekiyorsa gerekçe ve parametreleme zorunlu.
- UI, sunucunun yetkilendirme kararını ikame etmez.

## Kalite kapıları
- Güvenlik: `.agents/rules/security.md`
- Performans: `.agents/rules/performance.md`
- Kullanıcı deneyimi: `.agents/rules/user_experience.md`
- Frontend tasarım: `.agents/rules/frontend_design_quality.md`
- Token: `.agents/rules/token_optimization.md`

## Yasaklar
- Gerçek sırları, tokenları, kişisel verileri repoya yazma.
- Test edilmemiş migration veya stok algoritmasını tamamlandı gösterme.
- Kullanıcıya ait veriyi loglara açık biçimde basma.
- POS/OCR entegrasyonu varmış gibi mock sonucu gerçek veri diye sunma.
