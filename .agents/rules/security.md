# Güvenlik Kuralları

- OWASP ASVS temel kontrollerini ve OWASP API Security risklerini dikkate al.
- Tüm API endpoint'lerinde varsayılan erişim kapalı olsun; açık izinler açıkça tanımlansın.
- JWT access kısa ömürlü; refresh rotasyonu ve blacklist/iptal stratejisi tanımlı olsun.
- `ADMIN`, `MANAGER`, `STAFF` izinleri backend'de nesne/mağaza kapsamıyla doğrulansın.
- Parola saklama Django password hasher ile; düz metin parola hiçbir yerde tutulmaz.
- SECRET_KEY, DB parolası, FCM/POS anahtarları `.env`/secret manager'da; `.env` Git'e eklenmez.
- Serializer/form doğrulaması sunucu tarafında zorunludur; barkod, LOT, adet, tarih ve dosya boyutu sınırlandırılır.
- ORM kullan; raw SQL gerekiyorsa parametreli sorgu kullan.
- CORS izin listesi dar; DEBUG kapalı; HTTPS, güvenli cookie ve HSTS prod ortamında etkin.
- Login, parola sıfırlama, barkod lookup ve hassas API'lere rate limit uygula.
- Audit log uygulama kullanıcısı tarafından güncellenemez/silinemez; kişisel veri minimizasyonu uygula.
- Hata yanıtlarında stack trace, SQL, secret veya iç sistem bilgisi gösterme.
- Bağımlılık taraması ve secret scan CI içinde çalışsın.
- Stok/LOT geçmişi gibi iş kayıtlarında soft-delete veya kontrollü ters kayıt tercih et; iz bırakmadan silme.
