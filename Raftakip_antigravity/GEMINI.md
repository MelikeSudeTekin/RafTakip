# RafTakip | Antigravity Kök Kuralları

## Kaynak önceliği
1. RAF_takip.md: ürün gereksinimleri ve iş kuralları.
2. TECH_STACK.md: sabit teknoloji/sürüm matrisi.
3. ROADMAP.md ve yalnızca aktif phases/phase_XX dosyası.
4. .agents/rules/: güvenlik, performans, UX, frontend ve token kuralları.

## Çalışma biçimi
- Koddan önce aktif fazın TODO ve kabul kriterlerini oku.
- Önce 3-7 maddelik plan ver; kapsamı büyütme.
- Küçük, geri alınabilir diff üret; ilgisiz dosyaları düzenleme.
- Mevcut dosyayı okumadan üzerine yazma/silme.
- Eksik gereksinimde tahminini açıkça belirt.
- Uygun test/lint/migration kontrollerini çalıştır.
- TODO yalnızca testler ve kabul kriterleri geçince işaretlenir.
- Faz sonunda değişen dosyaları, testleri, riskleri ve sonraki adımı özetle.

## Mimari
- İş kuralları Django service/domain katmanında; serializer/view içinde biriktirilmez.
- API yolu /api/v1/; web ve Flutter aynı API sözleşmesini kullanır.
- Stok yazımları transaction içinde ve eşzamanlılığa dayanıklı olmalıdır.
- UI gizleme, backend yetkilendirmesinin yerine geçmez.

## Kalite kapıları
- .agents/rules/security.md
- .agents/rules/performance.md
- .agents/rules/user_experience.md
- .agents/rules/frontend_design_quality.md
- .agents/rules/token_optimization.md

## Yasaklar
- Secret, token, parola veya gerçek kişisel veriyi repoya yazma.
- Test edilmemiş migration/stok algoritmasını tamamlandı gösterme.
- Stack trace, SQL veya secret'ı kullanıcıya gösterme.
- Mock POS/OCR sonucunu gerçek entegrasyon gibi sunma.
