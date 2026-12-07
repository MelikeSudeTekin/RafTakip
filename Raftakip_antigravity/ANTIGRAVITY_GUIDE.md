# Antigravity ile Proje Geliştirme Rehberi & Token Kılavuzu
## RafTakip Projesi İçin En İyi Uygulamalar (Best Practices)

Bu rehber, **Google Antigravity** ile çalışırken yapay zekadan en yüksek performansı nasıl alacağınızı, token limitlerini nasıl koruyacağınızı ve projenin yol haritasını adım adım nasıl işleyeceğinizi açıklar.

---

## 🧠 1. Antigravity Nasıl Çalışır ve Token Neden Önemlidir?

Antigravity, kod tabanınızı okuyan, terminal komutları çalıştıran ve dosyaları düzenleyen son derece güçlü bir ajanik (agentic) yapay zekadır. Ancak her konuşma turunda:
1. **Giriş Tokenları (Prompt Context):** Açık dosyalar, kurallar ve konuşma geçmişi modele gönderilir.
2. **Çıkış Tokenları (Response):** Modelin yazdığı kodlar ve cevaplar token harcar.

Bağlam (context) gereksiz yere şişerse:
- Model eski talimatları unutmaya veya karıştırmaya başlar (Context Drift).
- Yanıt süresi uzar ve halüsinasyon riski artar.
- Token bütçesi hızla tükenir.

Bu yüzden projemiz **"Token-Dostu Kademeli Mimari" (Progressive Architecture)** ile yapılandırılmıştır.

---

## 🛠️ 2. Antigravity Slash Komutları (Nasıl Kullanılır?)

Antigravity arayüzünde sohbet çubuğuna `/` yazarak aşağıdaki özel komutları tetikleyebilirsiniz:

| Komut | Ne Zaman Kullanılır? | Bu Projedeki Kullanım Amacı |
| :--- | :--- | :--- |
| `/plan` | Yeni bir aşamaya başlarken | Kod yazmadan önce adımları ve mimariyi netleştirir. |
| `/compact` | 4-5 adım kod yazıldıktan sonra | Sohbet geçmişini özetler ve token alanını tamamen rahatlatır. |
| `/goal` | Arka planda otonom işlem yaparken | Test koşumları, veri doldurma (seed) gibi adımları kendi başına tamamlar. |
| `/schedule` | Periyodik hatırlatmalarda | Belirli aralıklarla bildirim veya cron tetiklemeleri için. |
| `/browser` | Kütüphane dokümantasyonu gerekince | Güncel paket sürümlerini ve API dokümantasyonunu araştırır. |
| `/learn` | Özel bir hatayı düzelttiğinizde | Antigravity'nin bir sonraki seferde bu kuralı hatırlamasını sağlar. |

---

## 💬 3. Örnek Token-Dostu Prompt Şablonları

Yol haritasındaki (`ROADMAP.md`) her adımı Antigravity'ye verirken aşağıdaki örnek kalıpları kullanınız:

### Örnek 1: Faz 2.2 (Ürün Modelleri) İçin Prompt
> "Merhaba, `ROADMAP.md` dosyasındaki Faz 2.2 adımını uygulamak istiyorum.
> Lütfen `GEMINI.md` ve `.agents/rules/performance.md` kurallarına sadık kalarak, `backend/inventory/models.py` içinde `Category` ve `Product` modellerini yaz.
> Barkod alanında EAN-13 validasyonu ve B-Tree indeksi olsun. Sadece bu iki modeli oluştur, diğer dosyalara geçme."

### Örnek 2: Faz 3.3 (FEFO Algoritması) İçin Prompt
> "`/plan` modunu kullanarak `ROADMAP.md` Faz 3.3 adımını planlayalım.
> Bir ürünün birden fazla parti (LOT) stoğu varken, satış veya stok düşüşünde son kullanma tarihi en yakın olandan başlayarak miktarı düşen FEFO servisini nasıl yazmalıyız? Önce planı göster."

### Örnek 3: Faz 5.2 (Barkod Tarayıcı Ekranı) İçin Prompt
> "`mobile/lib/features/scanner/screens/barcode_scanner_screen.dart` dosyasını oluştur.
> `mobile_scanner` paketini kullan. Barkod başarıyla okunduğunda titreşim versin ve bulunan barkodu bir callback ile geri döndürsün. UI modern ve karanlık tema (dark mode) market kullanımına uygun olsun."

---

## ⚡ 4. Alt Ajanlar (Subagents) ile Yük Dağıtımı

Antigravity, ana konuşmanın bağlamını kirletmemek için alt ajanlar çağırabilir:
- **`research` Alt Ajanı:** Kod tabanında geniş kapsamlı arama yapmak veya bir kütüphanenin kullanımını incelemek için kullanılır. Çıktıyı özet olarak ana ajana iletir, böylece binlerce tokenlik log ana sohbeti doldurmaz.
- **`self` Alt Ajanı:** Arka planda bağımsız bir test süreci yürütmek için kullanılır.

---

## 📋 5. Geliştirme Sırasında Dikkat Edilecek 5 Altın Kural

1. **Tek Dosya / Tek Görev:** Bir seferde asla "Tüm uygulamayı yap" demeyin. Her zaman `ROADMAP.md` üzerindeki tek bir `[ ]` kutucuğunu hedefleyin.
2. **Kodu Tamamen Değiştirtmeyin:** Küçük bir düzeltme gerektiğinde "X fonksiyonundaki hatayı düzelt" deyin; tüm dosyayı baştan yazdırmayın.
3. **Düzenli `/compact` Kullanın:** Bir faz (örneğin Faz 2) bittiğinde hemen `/compact` yazarak bağlamı sıfırlayın ve Faz 3'e geçin.
4. **Hataları Log ile Bildirin:** Terminalde bir hata alırsanız, hatanın tamamını değil, yalnızca ilgili hata mesajını (Traceback'in son 10 satırını) yapıştırın.
5. **Git İle Çalışın:** Her tamamlanan mikro adımdan sonra `git commit` yapın. Böylece Antigravity beklenmedik bir değişiklik yaparsa hemen geri dönebilirsiniz.
