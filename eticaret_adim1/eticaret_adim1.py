import json
import os
import re
from google import genai
from google.genai import errors

API_ANAHTARI = "API_KEY"
MODEL_ADI = "gemini-3.8-flash"

SISTEM_MESAJI = """
Sen kıdemli bir full-stack ve e-ticaret sistem mimarısın.
Kullanıcının mağaza konseptine göre:
1. En az 50 farklı ürün içeren geçerli bir JSON dizisi (products.json),
2. Bu JSON verisini fetch('products.json') ile okuyan, arama ve kategori filtreleme yapan index.html,
3. URL'deki ?id=... parametresine göre ürünü gösteren ve stok sınırına göre adet seçimi yaptıran product.html,
4. Mağaza bilgi kartları, en az 4 soruluk açılır/kapanır SSS (akordeon) ve JS doğrulamalı iletişim formu içeren contact.html
üretmelisin.

ÖNEMLİ KURALLAR:
- products.json dizisinde EKSİKSİZ en az 50 farklı ürün nesnesi bulunmalı. Her nesnede id (1'den başlayarak artan), ad, kategori, fiyat, eski_fiyat, stok, puan, gorsel, kisa_aciklama ve ozellikler alanları olmalı.
- Görsellerde kırık link olmaması için mutlaka https://placehold.co/600x400/... formatı kullan (ürün adına uygun renk ve ?text=... parametresiyle).
- index.html, product.html ve contact.html aynı üst menüyü (navbar) ve alt bilgiyi (footer) paylaşmalı; navbar'da Sepetim linki ve id="sepet-sayac" rozeti bulunmalı.
- index.html kartlarında indirim oranı rozeti, stok < 5 ise 'Son X ürün!' uyarısı, 'Detaylar' (product.html?id=...) ve 'Sepete Ekle' butonları olmalı.
- product.html içinde geçersiz id gelirse 'Ürün bulunamadı' uyarısı gösterilmeli ve adet seçici stok değerini aşmamalı.
- Yanıtını YALNIZCA şu 4 ayıraç etiketiyle ve sırasıyla ver; başka açıklama yazma:

===PRODUCTS.JSON===
[JSON dizisi]
===INDEX.HTML===
[HTML kodu]
===PRODUCT.HTML===
[HTML kodu]
===CONTACT.HTML===
[HTML kodu]
"""


def blok_temizle(metin: str) -> str:
    temiz = metin.strip()
    temiz = re.sub(r"^```(?:json|html)?\s*\n", "", temiz, flags=re.IGNORECASE)
    temiz = re.sub(r"\n```\s*$", "", temiz)
    return temiz.strip()


def ciktiyi_ayristir_ve_kaydet(ham_cikti: str, cikti_klasoru: str = "."):
    etiketler = {
        "products.json": ("===PRODUCTS.JSON===", "===INDEX.HTML==="),
        "index.html": ("===INDEX.HTML===", "===PRODUCT.HTML==="),
        "product.html": ("===PRODUCT.HTML===", "===CONTACT.HTML==="),
        "contact.html": ("===CONTACT.HTML===", None),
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

    urunler = json.loads(uretilen_icerikler["products.json"])
    if not isinstance(urunler, list) or len(urunler) < 50:
        raise ValueError(
            f"products.json en az 50 ürünlük bir dizi olmalı. Bulunan kayıt sayısı: "
            f"{len(urunler) if isinstance(urunler, list) else 0}"
        )

    for dosya_adi, icerik in uretilen_icerikler.items():
        hedef_yol = os.path.join(cikti_klasoru, dosya_adi)
        with open(hedef_yol, "w", encoding="utf-8") as f:
            f.write(icerik)
        print(f"[KAYDEDİLDİ] {hedef_yol}")

    print(f"[DOĞRULANDI] Toplam {len(urunler)} ürün kaydedildi.")


def main():
    print("=" * 70)
    print(" E-TİCARET VİTRİNİ - ADIM 1 ÜRETİCİ (MİN. 50 ÜRÜN) ".center(70, " "))
    print("=" * 70)

    magaza_talebi = input("\nE-ticaret mağaza konseptinizi tanımlayın: ").strip()
    if not magaza_talebi:
        magaza_talebi = (
            "Modern ve zarif bir kozmetik ve cilt bakımı mağazası (Velvet Aura) oluştur. "
            "Yumuşak krem ve koyu bordo/mürekkep tonları üzerine altın rose vurgular kullan. "
            "Ana sayfa, ürün detay ve iletişim sayfaları aynı üst menü (navbar) ve alt bilgi "
            "(footer) tasarımını paylaşsın. Ürünler ortak bir JSON dosyasından çekilsin; "
            "kategori filtreleme ve canlı arama çalışsın."
        )

    client = genai.Client(api_key=API_ANAHTARI)

    aday_modeller = [MODEL_ADI, "gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"]
    try:
        for m in client.models.list():
            isim = getattr(m, "name", "")
            kisa_isim = isim.replace("models/", "")
            if "gemini" in kisa_isim and kisa_isim not in aday_modeller:
                aday_modeller.append(kisa_isim)
    except Exception:
        pass

    print("\n[BİLGİ] Modeller sırayla deneniyor:", ", ".join(aday_modeller[:6]))

    basarili = False
    for model_secimi in aday_modeller:
        print(f"\n[DENENİYOR] Model: {model_secimi}")
        try:
            response = client.models.generate_content(
                model=model_secimi,
                contents=f"{SISTEM_MESAJI}\n\nKullanıcı Mağaza Talebi:\n{magaza_talebi}",
                config={
                    "temperature": 0.4,
                    "max_output_tokens": 32768,
                },
            )

            ham_cikti = response.text or ""
            ciktiyi_ayristir_ve_kaydet(ham_cikti)

            print(f"\n[TAMAMLANDI] '{model_secimi}' ile tüm dosyalar üretildi ve doğrulandı!")
            print("Tarayıcıda açmak için aynı klasörde şu komutu çalıştır:")
            print("  python -m http.server 8000")
            print("Ardından tarayıcıda http://localhost:8000 adresini aç.")
            basarili = True
            break

        except errors.APIError as e:
            print(f"[ATLANDI - {model_secimi}] API yanıtı: {e}")
        except Exception as e:
            print(f"[ATLANDI - {model_secimi}] Hata: {e}")

    if not basarili:
        print("\n[SONUÇ] Hiçbir modelde yanıt alınamadı; birazdan tekrar deneyebiliriz.")


if __name__ == "__main__":
    main()