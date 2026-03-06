## Kişiselleştirilmiş Borsa Tavsiye Sistemi

Bu proje, bir borsa kullanıcısının **duygusal durumu**, **bütçesi**, **davranışsal özellikleri** ve **portföy riski** üzerinden **kişiye özel yatırım tavsiyesi** üretmek için tasarlanmış modüler bir Python kütüphanesidir.

Python 3.10+ ile çalışacak şekilde tasarlanmıştır ve API / mobil / web entegrasyonuna hazır bir yapıya sahiptir.

---

### Kurulum

```bash
cd kullanici_tavsiye_sistemi
pip install -r requirements.txt
```

Ardından kendi BERTurk duygu analizi modelinizi proje klasörüne kopyalayın:

- Mevcut model yolu (örnek): `C:\Users\Nissan QASHQAI\OneDrive\Desktop\duygu_analizi\berturk_final_model`
- Bu klasörü proje dizinine kopyalayın:
  - `kullanici_tavsiye_sistemi/berturk_final_model`

Model klasörü aynı isimle (`berturk_final_model`) bulunduğu sürece kodlar otomatik olarak yükleyecektir. Model yüklenemezse, sistem otomatik olarak **basit kelime-temelli** bir yedek duygu analizi moduna geçer.

---

### Modül Mimarisi

- **`kullanici_profil.py`**
  - `KullaniciProfil` sınıfını içerir.
  - Alanlar:
    - `butce: float` – Kullanıcının toplam yatırım yapılabilir bütçesi (TL)
    - `yorumlar: list[str]` – Kullanıcının yorumları (uygulama içi / sosyal medya)
    - `islemler: list[dict]` – İşlem geçmişi (al/sat)
    - `portfoy: dict` – Güncel portföy bilgisi
  - `from_dict()` ile harici veri kaynaklarından kolay dönüşüm yapılabilir.

- **`duygu_analiz.py`**
  - `BERTurkDuyguAnaliz` sınıfı:
    - Varsayılan model dizini: `./berturk_final_model`
    - `analiz_et(yorumlar: list[str]) -> DuyguAnalizSonucu`
  - `DuyguAnalizSonucu`:
    - `pozitif_yuzde`, `negatif_yuzde`, `notr_yuzde`
    - `ortalama_puan` \([-1, 1]\) aralığında genel duygu skoru
    - `ham_skorlar`: her yorum için ayrı skorlar
  - Model yüklenemezse, pozitif/negatif anahtar kelimelere dayalı basit bir analiz devreye girer.

- **`butce_analiz.py`**
  - `butce_analiz_et(butce: float) -> ButceAnalizSonucu`
  - Bütçe seviyesini ve skorunu üretir:
    - Seviye: `düşük` / `orta` / `yüksek`
    - Skor: 0–100 arası bütçe sağlığı
    - Mesaj: kısa açıklama / öneri
  - Eşikler:
    - `< 20.000 TL` → düşük
    - `20.000–100.000 TL` → orta
    - `> 100.000 TL` → yüksek

- **`davranis_analiz.py`**
  - `davranis_analiz_et(islemler: list[dict]) -> DavranisAnalizSonucu`
  - Hesaplanan metrikler:
    - `islem_sikligi`: `günlük`, `haftalık`, `aylık`, `seyrek`
    - `ort_gunluk_islem`: ortalama günlük işlem sayısı
    - `panik_satis_var`: kısa sürede zararına satış olup olmadığı
    - `disiplin_skoru`: 0–100 arası davranışsal disiplin skoru
    - `mesaj`: davranışa dair açıklama
  - Tarih alanları ISO string veya `datetime` nesnesi olabilir.

- **`risk_analiz.py`**
  - `risk_analiz_et(portfoy: dict) -> RiskAnalizSonucu`
  - Portföydeki enstrümanların riskine ve çeşitlendirmeye göre risk skoru üretir.
  - Beklenen yapı:
    ```python
    portfoy = {
        "HISSE1": {"miktar": 100, "risk": 1, "sektor": "Bankacılık"},
        "HISSE2": {"miktar": 50, "risk": 3, "sektor": "Teknoloji"},
    }
    # risk: 1=düşük, 2=orta, 3=yüksek volatilite
    ```
  - Üretilen skorlar:
    - `volatilite_skoru` (0–100)
    - `cesitlendirme_skoru` (0–100)
    - `toplam_risk_skoru` (0–100, 0 = çok güvenli, 100 = çok riskli)
    - `risk_seviyesi`: `düşük`, `orta`, `yüksek`

- **`psikolojik_tutarlilik.py`**
  - `psikolojik_tutarlilik_hesapla(duygu, davranis) -> PsikolojikTutarlilikSonucu`
  - Ruh hali (duygu analizi) ile işlem davranışı (işlem sıklığı, panik satış) arasındaki uyumu ölçer.
  - Çıktı:
    - `tutarlilik_skoru` (0–100)
    - `mesaj`: kısa açıklama

- **`stabilite_analiz.py`**
  - `stabilite_analiz_et(duygu, davranis, profil) -> StabiliteAnalizSonucu`
  - Aşağıdaki bileşenlerden bir **Stabilite Endeksi (0–100)** üretir:
    - Duygu dalgalanması (yorumlar arası duygu değişkenliği)
    - İşlem sıklığı
    - Panik satış varlığı
    - Portföy değişim / devir oranı
  - Çıktı alanları:
    - `stabilite_endeksi`
    - `duygu_dalgalanma_skoru`
    - `islem_frekans_skoru`
    - `panik_satis_etkisi`
    - `portfoy_degisim_skoru`
    - `mesaj`

- **`bilissel_sapma.py`**
  - `bilissel_sapma_analiz_et(duygu, davranis, risk, butce) -> BilisselSapmaSonucu`
  - Davranışsal finans sapmalarını kaba kurallarla işaretler:
    - Overconfidence (Aşırı özgüven)
    - Panic Selling
    - Loss Aversion
    - Aşırı Risk Alma
  - Çıktı:
    - `tespit_edilen_sapmalar: list[str]`
    - `davranissal_risk_skoru: int` (0–100, yüksek = daha riskli)
    - `mesaj`

- **`tavsiye_motoru.py`**
  - `TavsiyeMotoru` sınıfı:
    - `girdi_al(profil: KullaniciProfil)`
    - `analiz_yap()` → tüm modülleri çalıştırır
    - `tavsiye_uret() -> TavsiyeRaporu`
  - `TavsiyeRaporu` alanları:
    - **Metin kategorileri (davranışsal tavsiye dili):**
      - `psikolojik_risk_uyarisi`
      - `davranissal_risk_uyarisi`
      - `portfoy_uyum_analizi`
      - `stratejik_gelisim_onerisi`
    - **Skorlar:**
      - `toplam_skor` (0–100, genel davranışsal sağlık)
      - `psikolojik_tutarlilik_skoru` (0–100)
      - `stabilite_endeksi` (0–100)
      - `davranissal_risk_skoru` (0–100, yüksek = daha riskli)
    - **Detay alanları:**
      - `duygu_analizi`
      - `butce_analizi`
      - `davranis_analizi`
      - `risk_analizi`
      - `psikolojik_tutarlilik`
      - `stabilite_analizi`
      - `bilissel_sapma_analizi`
  - `toplam_skor` hesabı:
    ```text
    toplam_skor =
        (butce_skoru * 0.2) +
        (disiplin_skoru * 0.2) +
        ((100 - toplam_risk_skoru) * 0.2) +
        (tutarlilik_skoru * 0.2) +
        (stabilite_endeksi * 0.2)
    ```
    - 0 = çok riskli / sağlıksız
    - 100 = çok istikrarlı / sağlıklı yatırım profili
  - Çıktı yapısı doğrudan REST API’de JSON olarak kullanılmaya hazırdır.

- **`test.py`**
  - 3 örnek kullanıcı senaryosu içerir:
    - A) Stresli + Düşük Bütçe + Günlük İşlem + Yüksek Risk
    - B) Pozitif + Yüksek Bütçe + Uzun Vadeli + Dengeli Risk
    - C) Dengeli + Orta Bütçe + Karışık Davranış
  - Her senaryo için:
    - Profil özetini yazdırır
    - Analiz sonuçlarını (skorlar) gösterir
    - Kişiselleştirilmiş tavsiyeleri ekrana basar

---

### Test Çalıştırma

Proje kökünde aşağıdaki komut ile senaryoları çalıştırabilirsiniz:

```bash
python -m kullanici_tavsiye_sistemi.test
```

Eğer `kullanici_tavsiye_sistemi` klasörü ile aynı seviyedeyseniz:

```bash
cd ..
python -m kullanici_tavsiye_sistemi.test
```

Model klasörü kopyalanmamışsa bile, testler **kelime-temelli yedek duygu analizi** ile çalışmaya devam eder.

---

### API Entegrasyonu İçin Örnek Akış

1. Dış sistemden kullanıcı verilerini çekin (bütçe, yorumlar, işlemler, portföy).
2. `KullaniciProfil` nesnesi oluşturun.
3. `TavsiyeMotoru` ile analiz ve tavsiye üretin.

```python
from kullanici_tavsiye_sistemi.kullanici_profil import KullaniciProfil
from kullanici_tavsiye_sistemi.tavsiye_motoru import TavsiyeMotoru

profil = KullaniciProfil(
    butce=50000,
    yorumlar=["Piyasalar dalgalı ama planıma sadık kalıyorum."],
    islemler=[...],
    portfoy={...},
)

motor = TavsiyeMotoru()
motor.girdi_al(profil)
motor.analiz_yap()
rapor = motor.tavsiye_uret()

response_json = rapor.to_dict()
```

Bu JSON çıktısı; mobil, web veya masaüstü arayüzlerinde kullanıcıya **detaylı kişisel rapor** ve **skor tablosu (0–100)** olarak gösterilebilir.

