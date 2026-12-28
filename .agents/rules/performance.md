# Performans ve Hız Kuralları

- Önce ölç, sonra optimize et; ölçüm olmadan karmaşık cache ekleme.
- Liste API'leri sayfalı; varsayılan 20, üst sınır 100 kayıt.
- N+1 önlemek için `select_related` / `prefetch_related`; sorgu sayısı testle izlenir.
- İndeksler gerçek filtre/sıralama alanlarına göre: barcode, product_id, expiration_date, status ve birleşik sorgu desenleri.
- FEFO sorgusu deterministik: `expiration_date, received_at, id`.
- Stok düşümü `transaction.atomic` + `select_for_update`; negatif stok ve yarış koşulu testleri zorunlu.
- Redis cache-aside; cache anahtarında mağaza/rol kapsamı gözet; yazma sonrası invalidation tanımla.
- Büyük raporlar export/stream veya arka plan görevi; request içinde uzun işlem yapma.
- Görseller ve mobil tarama akışında boyut/kare işleme sınırları uygula.
- API için p95 hedefi normal liste/lookup uçlarında <300 ms (yerel test profili); ölçüm ortamı ve veri hacmi raporlanır.
- Performans iyileştirmesi doğruluk, audit ve erişim kontrolünü zayıflatamaz.
