# Faz 12: Mobil Barkod Tarayıcı & Yüksek Kontrastlı UI/UX
# Kapsam: mobile_scanner, Dokunsal (Haptic) Geri Bildirim, SKT Renk Standartları

> **Ön Koşul:** Faz 04, Faz 05, Faz 11  
> **Hedef:** PDF isterlerindeki "Çalışanların telefon kamerası ile ürünleri hızlı şekilde bulabilmesi ve ürünün durumunu tek ekrandan görmesi" arayüzünün kodlanması.  
> **Token İpucu:** Sadece `mobile/lib/features/scanner` ekranına odaklanın.

---

## 🎯 Kriter Değerlendirmesi
- **UI/UX Kullanıcı Deneyimi:**
  - Evrensel SKT Renk Kodlaması: 🟢 Güvenli (>7 gün), 🟡 Dikkat (3-7 gün), 🔴 Kritik (0-3 gün), ⚫ Günü Geçmiş.
  - Başarılı barkod okumada titreşim (haptic feedback) ve sesli onay (bip sesi).
  - Karanlık market reyonlarında kolay kullanım için kamera flaş (torch) butonu.
- **Hız/Performans:** Kamera stream'inde gereksiz frame analizini önleyen debounce/throttle (saniyede max 2 istek).

---

## 📋 TODO Kontrol Listesi

- [ ] **12.1. Barkod Tarama Ekranı (`features/scanner/screens/scanner_screen.dart`)**
  - [ ] `MobileScanner` widget'ının tam ekran entegrasyonu.
  - [ ] Kamera vizör çizgisi (Overlay Scanner Viewfinder).
  - [ ] Üst araç çubuğu: Flaş aç/kapat, Kamera ön/arka değiştir, Çıkış yap.
  - [ ] Okuma kilidi: Bir barkod okunduğunda sonuç gelene kadar kameranın ikinci kez okuma yapmasını engelleyen `isScanningLocked` bayrağı.
- [ ] **12.2. Dokunsal ve Sesli Geri Bildirim (`core/utils/feedback_utils.dart`)**
  - [ ] `Vibration.vibrate(duration: 80)` çağrısı.
  - [ ] Kısa onay sesi çalma (`SystemSound.play(SystemSoundType.click)`).
- [ ] **12.3. Ürün ve Parti Detay Kartı (Bottom Sheet Modal)**
  - [ ] Okunan barkod için backend API'den (`GET /api/v1/catalog/products/barcode/<barcode>/`) verileri çekme.
  - [ ] Eğer ürün sistemde kayıtlı değilse: "Yeni Ürün Tanımla" butonu.
  - [ ] Eğer kayıtlıysa: Ürün adı, markası ve **tüm aktif partilerinin listesi**.
  - [ ] Parti Kartı Görsel Tasarımı:
    - 🟢 Yeşil Kart: SKT > 7 gün (Normal görünüm).
    - 🟡 Sarı Kart: 3-7 gün kala ("Rafın Önüne Al" butonu).
    - 🔴 Kırmızı Kart: 1-3 gün kala ("İndirime Al" butonu).
    - ⚫ Siyah Kart: Günü geçmiş ("Raftan Çıkar / İmha" butonu).

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 12'yi uyguluyoruz.
'phases/phase_12_flutter_barcode_scanner_and_ux.md' dosyasını incele.
'mobile/lib/features/scanner/' altında MobileScanner widget'ı kullanan tam ekran tarama ekranını ve haptic feedback mekanizmasını yaz.
Taranan ürünün partilerini 🟢🟡🔴⚫ renk kodlu BottomSheet içinde göster.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. Barkod okutulduğunda cihaz titremeli ve ürünün partileri renk kodlarına göre listelenmelidir.
2. 3 günden az kalmış bir parti kırmızı arka plan veya kırmızı uyarı rozetiyle açıkça ayırt edilmelidir.
