# FAZ-11 | POS/OCR hazırlığı
> Gerçek entegrasyon bu fazda zorunlu değildir; sözleşme/fizibilite hazırlanır.
- [ ] POS sağlayıcısı, protokolü ve erişim koşullarını belirle.
- [ ] Satış verisi için idempotent entegrasyon sözleşmesi tasarla.
- [ ] Harici barkod/ürün eşleştirmesini tanımla.
- [ ] OCR alanlarını (SKT/LOT) ve insan onayı şartını belirle.
- [ ] OCR belirsizlik ve manuel düzeltme akışını tasarla.
- [ ] Entegrasyonları adaptör katmanıyla çekirdekten ayır.
- [ ] Sahte veriyle sözleşme testleri hazırla.

**Çıktı:** POS/OCR teknik karar kaydı.
**Kabul:** Harici sistem hatası stokları sessizce değiştirmez; OCR onaysız kesin veri sayılmaz.