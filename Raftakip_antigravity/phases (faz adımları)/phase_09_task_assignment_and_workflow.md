# Faz 09: Personel Görev Motoru ve İş Akışları
# Kapsam: StaffTask Modeli, Otomatik Görev Üretimi, Görev Tamamlama Döngüsü

> **Ön Koşul:** Faz 03, Faz 08  
> **Hedef:** PDF isterlerindeki "Tarihi yaklaşan ürün için çalışana kontrol etme, rafın önüne alma veya raftan ayırma gibi görevler atanabilir" özelliğinin tamamlanması.  
> **Token İpucu:** Sadece `apps/tasks` modülüyle çalışın.

---

## 🎯 Kriter Değerlendirmesi
- **Hocanın Kriteri:** Uyarıların sadece ekranda kalmaması, çalışanlara sorumluluk ve aksiyon olarak atanabilmesi.
- **UI/UX:** Görev durumlarının açık ve net olması (`PENDING`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED`).
- **Güvenlik:** Personelin yalnızca kendisine atanan veya kendi mağazasındaki görevleri tamamlayabilmesi.

---

## 📋 TODO Kontrol Listesi

- [ ] **9.1. Görev Modeli (`apps/tasks/models.py`)**
  - [ ] `StaffTask` Modeli:
    - `id` (UUIDField, primary_key=True)
    - `lot_batch` (ForeignKey -> LotBatch, related_name='tasks')
    - `assigned_to` (ForeignKey -> CustomUser, null=True, blank=True)
    - `task_type` (Choices: `PULL_TO_FRONT` [Öne Çek], `APPLY_DISCOUNT_STICKER` [Sarı Etiket], `REMOVE_FROM_SHELF` [Raftan Ayır], `PHYSICAL_CHECK` [Kontrol Et])
    - `priority` (Choices: `LOW`, `MEDIUM`, `HIGH`, `URGENT`)
    - `status` (Choices: `PENDING`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED`, default=`PENDING`)
    - `completion_note` (CharField, blank=True)
    - `completed_at` (DateTimeField, null=True, blank=True)
    - `created_at` (DateTimeField, auto_now_add=True)
- [ ] **9.2. Otomatik Görev Oluşturucu Servisi (`services/task_generator.py`)**
  - [ ] `generate_tasks_for_expiring_batches()`:
    - Durumu `WARNING` (3-7 gün) olan partiler için: `PULL_TO_FRONT` görevi aç.
    - Durumu `CRITICAL` (1-3 gün) olan partiler için: `APPLY_DISCOUNT_STICKER` görevi aç.
    - Durumu `EXPIRED` olan partiler için: `REMOVE_FROM_SHELF` (URGENT) görevi aç.
    - Aynı parti için zaten aktif bir görev varsa mükerrer görev açılmasını engelle.
- [ ] **9.3. Görev Yönetimi API Uç Noktaları**
  - [ ] `GET /api/v1/tasks/my-tasks/`: Giriş yapan çalışanın üzerine atanmış aktif görevler.
  - [ ] `POST /api/v1/tasks/<task_id>/complete/`: Çalışanın görevi "Tamamlandı" olarak işaretlemesi ve not düşmesi.
  - [ ] `POST /api/v1/tasks/<task_id>/assign/`: Yöneticinin görevi belirli bir personele ataması.

---

## 💬 Antigravity Token-Dostu Prompt Şablonu

```text
Merhaba Antigravity, Faz 09'u uyguluyoruz.
'phases/phase_09_task_assignment_and_workflow.md' gereksinimlerini oku.
'backend/apps/tasks/' altında StaffTask modelini, mükerrer görev açılmasını önleyen task_generator servisini ve görev tamamlama endpoint'ini kodla.
```

---

## ✅ Kabul Kriterleri (Definition of Done)
1. SKT taraması sonrasında kritik bir parti için otomatik görev oluşmalı.
2. Personel mobil veya API üzerinden `complete` isteği attığında görevin durumu `COMPLETED` olmalı ve tamamlanma zamanı kaydedilmelidir.
