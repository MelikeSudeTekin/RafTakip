# Token Optimizasyonu ve Antigravity İş Akışı Kuralları
# Kapsam: RafTakip Geliştirme Süreci

Bu kurallar, projeyi Google Antigravity ile geliştirirken token bütçesini aşmamak, context window'u temiz tutmak ve yapay zeka ile en yüksek verimlilikte çalışmak için hazırlanmıştır.

---

## 1. Context Window Koruması ve Token Tasarrufu

1. **Mikro Görev Odaklılığı (Micro-tasking):**
   - Asla "Bütün backend'i yaz" gibi devasa taleplerde bulunmayın.
   - Talepleri atomik adımlara bölün:
     - ❌ Kötü: "Tüm modelleri, serializer'ları, view'ları ve testleri yaz."
     - ✅ İyi: "Sadece `Product` ve `LotBatch` modellerini ve bunlara ait migration dosyasını oluştur."
2. **Kısmi Dosya Okuma ve Düzenleme (Diffs & Line Ranges):**
   - 500 satırlık bir dosyayı tamamen okutmak veya baştan yazdırmak yerine sadece ilgili satır aralığı okunmalı ve hedeflenmiş `edit_file` kullanılmalıdır.
3. **Kademeli Yükleme (Progressive Disclosure):**
   - Kuralları tek bir devasa dosya yapmak yerine modüler tutun.
   - Antigravity 24 KB per-file kural limitine ve 20.000 token toplam kural bütçesine sadık kalın.

---

## 2. Antigravity Slash Komutlarının Etkin Kullanımı

- `/plan`: Yeni bir sprint veya karmaşık bir servis (örneğin FEFO stok düşme algoritması) geliştirilmeden önce plan modu açılarak mimari teyit edilmelidir.
- `/compact`: Konuşma uzadığında ve bağlam dolmaya başladığında konuşma geçmişi özetlenerek context alanı boşaltılmalıdır.
- `/goal`: Arka planda çalışacak test suite koşumu veya veri seed işlemi gibi otonom görevlerde kullanılmalıdır.
- `/schedule`: Periyodik görevler ve hatırlatmalar için kullanılmalıdır.
- `/browser`: API dokümantasyonu veya paket bağımlılıklarının resmi sitelerinden doğrulama yapmak için kullanılmalıdır.

---

## 3. Alt Ajan (Subagent) Kullanım Stratejisi

- Büyük kod tabanı araştırmaları için ana context'i kirletmemek adına `research` subagent'ı görevlendirilebilir.
- Test koşumları ve hata loglarının analizi için ayrı bir alt ajan açılarak ana konuşmanın token temizliği korunur.
