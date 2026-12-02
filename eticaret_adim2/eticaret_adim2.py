import json
import os
import re
from google import genai
from google.genai import errors

API_ANAHTARI = "APİKEY"
MODEL_ADI = "gemini-3.8-flash"

ONCEKI_SAYFALAR = ["index.html", "product.html", "contact.html"]

SISTEM_MESAJI = """
Sen kıdemli bir full-stack ve e-ticaret sistem mimarısın.
Kullanıcının 1. adımda oluşturduğu e-ticaret vitrininin tasarım dilini (renk paleti, font ailesi,
üst menü / navbar ve alt bilgi / footer yapısı) koruyarak 2. adım dosyalarını üreteceksin:
1. app.js: Ortak sepet ve durum motoru,
2. cart.html: Sepetim, kupon motoru ve sipariş özeti sayfası,
3. checkout.html: Teslimat adresi, interaktif sanal kredi kartı ve sipariş onay sayfası.

ZORUNLU İŞ KURALLARI:
- app.js içinde sepet verileri localStorage üzerinde 'eticaret_sepet' anahtarı altında JSON dizisi
  ([{id, ad, fiyat, gorsel, adet, stok}]) olarak saklanmalı ve okunmalı.
- app.js içinde sepeteEkle(urun, adet) (ürün sepette varsa adedini artırır, stok sınırını aşmaz),
  adetDegistir(id, delta), urunuSil(id) ve sepetiTemizle() fonksiyonları olmalı.
- Tüm sayfalarda üst menüdeki #sepet-sayac rozeti anlık güncellenmeli; ürün eklendiğinde sağ üstte
  3 saniye görünüp kaybolan Toast Bildirimi ('Ürün sepete eklendi!') gösterilmeli.
- cart.html içinde dinamik sepet tablosu (ürün görseli, adı, birim fiyatı, -/+ adet kontrolü, satır
  toplamı, silme butonu) olmalı; sepet boşsa 'Sepetiniz şu an boş' mesajı ve 'Alışverişe Dön'
  butonu gösterilmeli.
- cart.html kupon motorunda 'OGRENCI20' ara toplamdan %20 indirim, 'HOSGELDIN100' 100 TL sabit
  indirim düşmeli; geçersiz kodda kırmızı uyarı mesajı çıkmalı.
- cart.html sipariş özetinde Ara Toplam, İndirim Tutarı, Kargo Ücreti (1500 TL üzeri ücretsiz,
  altında 75 TL), KDV (%20) ve Genel Toplam dinamik hesaplanmalı; 'Ödemeye Geç' butonu ile
  checkout.html sayfasına yönlendirmeli.
- checkout.html içinde Teslimat Adresi formu (Ad Soyad, Telefon 05XX format kontrolü, İl/İlçe, Açık
  Adres), interaktif sanal kredi kartı (4'lü gruplar halinde Kart Numarası, Kart Sahibi, Son Kullanma
  Tarihi anlık önizleme; CVV alanına tıklandığında CSS 3D flip ile arka yüzün dönmesi) ve 'Siparişi
  Onayla' ile sepeti temizleyip rastgele Sipariş Numarası (ör. #SP-2026-4819) ve özet fiş gösterilmeli.
- cart.html ve checkout.html, mevcut sitenin renk paleti, font ailesi, navbar ve footer yapısıyla
  birebir uyumlu olmalı; navbar'daki sepet bağlantısı cart.html adresine gitmeli.
- Yanıtını YALNIZCA şu 3 ayıraç etiketiyle ve sırasıyla ver; başka açıklama yazma:

===APP.JS===
[JavaScript kodu]
===CART.HTML===
[HTML kodu]
===CHECKOUT.HTML===
[HTML kodu]
"""


def blok_temizle(metin: str) -> str:
    temiz = metin.strip()
    temiz = re.sub(r"^```(?:javascript|js|html)?\s*\n", "", temiz, flags=re.IGNORECASE)
    temiz = re.sub(r"\n```\s*$", "", temiz)
    return temiz.strip()


def mevcut_vitrin_baglamini_oku(klasor: str = ".") -> str:
    baglam_parcalari = []

    for sayfa in ONCEKI_SAYFALAR:
        yol = os.path.join(klasor, sayfa)
        if os.path.exists(yol):
            with open(yol, "r", encoding="utf-8") as f:
                icerik = f.read()
            baglam_parcalari.append(f"--- {sayfa} ---\n{icerik[:3500]}")

    json_yol = os.path.join(klasor, "products.json")
    if os.path.exists(json_yol):
        with open(json_yol, "r", encoding="utf-8") as f:
            urunler = json.load(f)
        if isinstance(urunler, list) and urunler:
            ornek = json.dumps(urunler[:2], ensure_ascii=False, indent=2)
            baglam_parcalari.append(f"--- products.json (örnek 2 ürün) ---\n{ornek}")

    return "\n\n".join(baglam_parcalari)


def ciktiyi_ayristir_ve_kaydet(ham_cikti: str, cikti_klasoru: str = "."):
    etiketler = {
        "app.js": ("===APP.JS===", "===CART.HTML==="),
        "cart.html": ("===CART.HTML===", "===CHECKOUT.HTML==="),
        "checkout.html": ("===CHECKOUT.HTML===", None),
    }

    os.makedirs(cikti_klasoru, exist_ok=True)
    uretilen_icerikler = {}

    for dosya_adi, (baslangic, bitis) in etiketler.items():
        if baslangic not in ham_cikti:
            raise ValueError(f"'{baslangic}' ayracı model çıktısında bulunamadı.")

        parca = ham_cikti.split(baslangic, 1)[1]
        if bitis is not None:
            if bitis not in parca:
                raise ValueError(f"'{bitis}' ayracı model çıktısında bulunamadı.")
            parca = parca.split(bitis, 1)[0]

        uretilen_icerikler[dosya_adi] = blok_temizle(parca)

    for dosya_adi, icerik in uretilen_icerikler.items():
        hedef_yol = os.path.join(cikti_klasoru, dosya_adi)
        with open(hedef_yol, "w", encoding="utf-8") as f:
            f.write(icerik)
        print(f"[KAYDEDİLDİ] {hedef_yol}")


def onceki_sayfalara_app_js_bagla(klasor: str = "."):
    script_etiketi = '<script src="app.js"></script>'
    for sayfa in ONCEKI_SAYFALAR:
        yol = os.path.join(klasor, sayfa)
        if not os.path.exists(yol):
            print(f"[UYARI] {yol} bulunamadı, atlandı.")
            continue

        with open(yol, "r", encoding="utf-8") as f:
            icerik = f.read()

        if "app.js" not in icerik:
            if "</body>" in icerik:
                icerik = icerik.replace("</body>", f"  {script_etiketi}\n</body>", 1)
            else:
                icerik = f"{icerik}\n{script_etiketi}\n"

            with open(yol, "w", encoding="utf-8") as f:
                f.write(icerik)
            print(f"[GÜNCELLENDİ] {sayfa} dosyasına app.js eklendi.")
        else:
            print(f"[BİLGİ] {sayfa} dosyasında app.js zaten bağlı.")


def main():
    print("=" * 70)
    print(" E-TİCARET VİTRİNİ - ADIM 2 SEPET & ÖDEME ÜRETİCİ ".center(70, " "))
    print("=" * 70)

    baglam = mevcut_vitrin_baglamini_oku(".")
    if not baglam:
        print("[UYARI] 1. adım dosyaları bulunamadı; önce index.html ve products.json olmalı.")

    client = genai.Client(api_key=API_ANAHTARI)

    aday_modeller = [MODEL_ADI, "gemini-flash-lite-latest", "gemini-2.5-flash", "gemini-2.0-flash"]
    try:
        for m in client.models.list():
            isim = getattr(m, "name", "")
            kisa_isim = isim.replace("models/", "")
            if "gemini" in kisa_isim and kisa_isim not in aday_modeller:
                aday_modeller.append(kisa_isim)
    except Exception:
        pass

    print("\n[BİLGİ] 1. adım vitrin tasarımı bağlama alınıyor, modeller deneniyor...")

    istek_metni = (
        f"{SISTEM_MESAJI}\n\n"
        f"Mevcut 1. Adım Vitrin Bağlamı (Tasarım, Renk, Font, Menü ve Ürün Yapısı):\n{baglam}"
    )

    basarili = False
    for model_secimi in aday_modeller:
        print(f"\n[DENENİYOR] Model: {model_secimi}")
        try:
            response = client.models.generate_content(
                model=model_secimi,
                contents=istek_metni,
                config={
                    "temperature": 0.35,
                    "max_output_tokens": 32768,
                },
            )

            ham_cikti = response.text or ""
            ciktiyi_ayristir_ve_kaydet(ham_cikti)
            onceki_sayfalara_app_js_bagla(".")

            print(f"\n[TAMAMLANDI] '{model_secimi}' ile 2. adım dosyaları üretildi ve bağlandı!")
            print("Test etmek için terminalde şu komutu çalıştır:")
            print("  python -m http.server 8000")
            print("Ardından tarayıcıda http://localhost:8000 adresini aç.")
            basarili = True
            break

        except errors.APIError as e:
            print(f"[ATLANDI - {model_secimi}] API yanıtı: {e}")
        except Exception as e:
            print(f"[ATLANDI - {model_secimi}] Hata: {e}")

    if not basarili:
        print("\n[SONUÇ] Hiçbir modelden yanıt alınamadı; birazdan tekrar deneyebiliriz.")


if __name__ == "__main__":
    main()