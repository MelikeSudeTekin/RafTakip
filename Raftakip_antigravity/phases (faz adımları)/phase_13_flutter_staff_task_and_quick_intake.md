# Faz 13: Mobil Görev Tamamlama & Hızlı Parti Kabulü
# Kapsam: Personel Görev Ekranı, Rafta Hızlı Stok Girişi Modalı

> **Ön Koşul:** Faz 09, Faz 12  
> **Hedef:** Çalışanın kendisine atanan görevleri görüp tamamlayabilmesi ve yeni gelen ürünleri rafta hızlıca sisteme girebilmesi.  
> **Token İpucu:** Sadece `mobile/lib/features/tasks` ve `mobile/lib/features/inventory` dizinlerine odaklanın.

---

## 🎯 Kriter Değerlendirmesi
- **UI/UX Kullanıcı Deneyimi:** Tek elle kullanılabilen büyük aksiyon butonları ("Görevi Tamamla", "Parti Ekle").
- **Hız/Performans:** Görev tamamlandığında arayüzün beklemeden anında güncellenmesi (Optimistic UI Update).
- **Hocanın Kriteri:** Personelin sahada yaptığı işlemlerin anlık olarak merkeze iletilmesi.

---

## 📋 TODO Kontrol Listesi

- [ ] **13.1. Personel Görev Listesi Ekranı (`features/tasks/screens/task_list_screen.dart`)**
  - [ ] Sekmeli yapı: "Bekleyen Görevlerim" ve "Tamamlananlar".
  - [ ] Görev Kartı:
    - Ürün adı, barkodu ve reyon bilgisi.
    - Görev Türü Rozeti: "Öne Al", "Sarı Etiket", "Raftan Ayır".
    - Kalan gün sayısı ve aciliyet derecesi.
    - "Tamamla" butonu (Tıklandığında not ekleme popup'ı ve API isteği).
- [ ] **13.2. Rafta Hızlı Parti (LOT) Ekleme Modalı**
  - [ ] Barkodu okutulan ürün ekranında "Yeni Parti Ekle" aksiyonu.
  - [ ] Form Alanları:
    - Parti No (Otomatik öneri: LOT-YYYYMMDD-01 veya manuel).
    - Son Kullanma Tarihi (Hızlı DatePicker).
    - Gelen Adet (Büyük sayısal tuş takımı veya +/- artırma butonları).
  - [ ] "Kaydet" dendiğinde `POST /api/v1/inventory/batches/` API çağrısı ve başarılı onay bildirimi.
- [ ] **13.3. Hızlı Stok Düşme / Fire Bildirme Modalı**
  - [ ] Kırılan, bozulan veya çöpe atılan ürün için "Fireye Ayır" butonu.
  - [ ] Adet seçimi ve açıklama ("Tarihi geçti", "Ambalaj hasarlı").

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 13'teyiz.
'phases/phase_13_flutter_staff_task_and_quick_intake.md' dosyasını oku.
'mobile/lib/features/tasks/' altında görev tamamlama ekranını ve 'features/inventory/' altında rafta hızlı parti ekleme dialogunu yaz.
Optimistic UI güncellemesi ve hata durumunda SnackBar gösterimini ekle.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. Çalışan görev listesinden bir görevi tamamladığında liste anında güncellenmeli ve sunucuya `completed` isteği gitmelidir.
2. Rafta yeni bir parti girildiğinde ürünün parti listesinde anında yeni eklenen parti belirmelidir.
