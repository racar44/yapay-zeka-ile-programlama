import ast
import os
import re
import subprocess
import sys
from datetime import datetime
from google import genai
from google.genai import errors

# Windows terminalinde ANSI renklerinin düzgün çalışması için
os.system("")

RENK_SIFIRLA = "\033[0m"
RENK_YESIL = "\033[92m"
RENK_SARI = "\033[93m"
RENK_KIRMIZI = "\033[91m"
RENK_MAVI = "\033[96m"
RENK_KALIN = "\033[1m"

VARSAYILAN_HEDEF = "hedef.py"
TEST_DOSYASI = "test_uretilen.py"
RAPOR_DOSYASI = "rapor.txt"


def etiket_yaz(etiket: str, mesaj: str):
    renkler = {
        "OK": RENK_YESIL,
        "UYARI": RENK_SARI,
        "HATA": RENK_KIRMIZI,
        "AI": RENK_MAVI,
    }
    renk = renkler.get(etiket, "")
    print(f"{renk}[{etiket}]{RENK_SIFIRLA} {mesaj}")


def baslik_yaz(aktif_dosya: str):
    cizgi = "=" * 64
    print(f"\n{RENK_MAVI}{cizgi}")
    print(" YAPAY ZEKA DESTEKLI OTOMATIK BIRIM TEST VE HATA ANALIZ SISTEMI ".center(64))
    print(f"{cizgi}{RENK_SIFIRLA}")
    print(f"Aktif Hedef Dosya: {RENK_KALIN}{aktif_dosya}{RENK_SIFIRLA}")
    print("-" * 64)
    print("1  - Kaynak kodu göster")
    print("2  - Kaynak kodu sözdizimi kontrolü yap")
    print("3  - Yapay zekâ ile test üret")
    print("4  - Üretilen testleri göster")
    print("5  - Testleri çalıştır")
    print("6  - Test sonuçlarını analiz et")
    print("7  - Yapay zekâ ile hata analizi yap")
    print("8  - Rapor oluştur / göster")
    print("9  - Tüm işlemleri sırayla otomatik çalıştır")
    print("10 - Klasördeki başka bir .py dosyasını hedef seç")
    print("0  - Çıkış")
    print("-" * 64)


def hedef_dosya_sec(mevcut_dosya: str) -> str:
    py_dosyalari = sorted(
        f for f in os.listdir(".")
        if f.endswith(".py") and f not in ("main.py", TEST_DOSYASI)
    )

    if not py_dosyalari:
        etiket_yaz("UYARI", "Klasörde seçilebilecek başka .py dosyası bulunamadı.")
        yeni_ad = input("Yine de dosya adı girmek isterseniz yazın (boş bırak: iptal): ").strip()
        return yeni_ad if yeni_ad else mevcut_dosya

    print("\nKlasördeki Python dosyaları:")
    for idx, dosya in enumerate(py_dosyalari, start=1):
        print(f"  {idx} - {dosya}")

    secim = input("Numara veya dosya adı girin (boş bırak: iptal): ").strip()
    if not secim:
        return mevcut_dosya

    if secim.isdigit():
        indeks = int(secim) - 1
        if 0 <= indeks < len(py_dosyalari):
            secilen = py_dosyalari[indeks]
            etiket_yaz("OK", f"Yeni hedef dosya seçildi: {secilen}")
            return secilen
        etiket_yaz("UYARI", "Geçersiz numara, mevcut dosya korundu.")
        return mevcut_dosya

    if not secim.endswith(".py"):
        secim += ".py"
    etiket_yaz("OK", f"Yeni hedef dosya ayarlandı: {secim}")
    return secim


def kaynak_kodu_oku(dosya_adi: str = VARSAYILAN_HEDEF):
    if not os.path.exists(dosya_adi):
        etiket_yaz("HATA", f"'{dosya_adi}' dosyası bulunamadı.")
        return None
    try:
        with open(dosya_adi, "r", encoding="utf-8") as f:
            icerik = f.read()
        if not icerik.strip():
            etiket_yaz("UYARI", f"'{dosya_adi}' dosyası boş görünüyor.")
            return None
        return icerik
    except Exception as e:
        etiket_yaz("HATA", f"Dosya okunurken hata oluştu: {e}")
        return None


def kod_kontrol(kaynak_kod: str, etiket_goster: bool = True) -> bool:
    try:
        ast.parse(kaynak_kod)
        if etiket_goster:
            etiket_yaz("OK", "Python sözdizimi hatasız.")
        return True
    except SyntaxError as e:
        etiket_yaz(
            "HATA",
            f"Sözdizimi hatası (SyntaxError) -> Satır {e.lineno}: {e.msg}",
        )
        return False


def ai_istemcisi_olustur():
    api_anahtari = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_anahtari:
        etiket_yaz(
            "HATA",
            "GEMINI_API_KEY ortam değişkeni tanımlı değil! "
            'PowerShell\'de: $env:GEMINI_API_KEY="ANAHTARINIZ"',
        )
        return None
    try:
        return genai.Client(api_key=api_anahtari)
    except Exception as e:
        etiket_yaz("HATA", f"Yapay zekâ istemcisi başlatılamadı: {e}")
        return None


def ai_yaniti_al(istem_metni: str):
    client = ai_istemcisi_olustur()
    if client is None:
        return None

    aday_modeller = [
        "gemini-2.5-flash",
        "gemini-flash-lite-latest",
        "gemini-2.0-flash",
    ]
    try:
        for m in client.models.list():
            isim = getattr(m, "name", "").replace("models/", "")
            if "gemini" in isim and isim not in aday_modeller:
                aday_modeller.append(isim)
    except Exception:
        pass

    for model_adi in aday_modeller[:6]:
        try:
            etiket_yaz("AI", f"Model deneniyor: {model_adi}")
            response = client.models.generate_content(
                model=model_adi,
                contents=istem_metni,
                config={"temperature": 0.2},
            )
            if response and response.text:
                return response.text.strip()
        except errors.APIError as e:
            etiket_yaz("UYARI", f"{model_adi} API hatası verdi, sonraki deneniyor: {e}")
        except Exception as e:
            etiket_yaz("UYARI", f"{model_adi} beklenmeyen hata: {e}")

    etiket_yaz("HATA", "Hiçbir yapay zekâ modelinden yanıt alınamadı.")
    return None


def kod_blogu_temizle(ham_metin: str) -> str:
    temiz = ham_metin.strip()
    eslesme = re.search(r"```(?:python)?\s*\n(.*?)```", temiz, flags=re.DOTALL | re.IGNORECASE)
    if eslesme:
        temiz = eslesme.group(1).strip()
    else:
        temiz = re.sub(r"^```(?:python)?\s*\n", "", temiz, flags=re.IGNORECASE)
        temiz = re.sub(r"\n```\s*$", "", temiz)
    return temiz.strip()


def test_kodu_uret(kaynak_kod: str, hedef_dosya: str = VARSAYILAN_HEDEF):
    modul_adi = os.path.splitext(os.path.basename(hedef_dosya))[0]

    sistem_ve_istek = f"""
Sen kıdemli bir Python QA ve birim test otomasyon mühendisisin.
Aşağıdaki '{hedef_dosya}' kaynak kodu için Python standart 'unittest' kütüphanesiyle
kapsamlı birim testleri yaz.

ZORUNLU KURALLAR:
1. Yalnızca doğrudan çalıştırılabilir saf Python kodu döndür.
2. Kesinlikle açıklama, giriş cümlesi veya Markdown (```python gibi) yazma.
3. Fonksiyonları '{modul_adi}' modülünden import et (ör: from {modul_adi} import ...).
4. En az 8 anlamlı test metodu (def test_...) yaz ve şu türleri mutlaka kapsa:
   - Normal durum (pozitif fiyat, adet, geçerli indirim)
   - Sınır değer (%0 indirim, %100 indirim, kargo eşiğinin tam sınırı vb.)
   - Hatalı girdi (negatif fiyat, adet=0, negatif adet)
   - Geçersiz indirim oranı (< 0 veya > 100)
   - Ondalıklı değer (ör. 99.90 gibi float fiyat)
   - İstisna testi (assertRaises(ValueError))
   - Kargo kuralı (ücretsiz kargo eşiğinin altı ve üstü)
   - Büyük değer (yüksek fiyat/adet)
5. Dosyanın sonuna mutlaka şu bloğu ekle:
if __name__ == "__main__":
    unittest.main()

Kaynak Kod ({hedef_dosya}):
{kaynak_kod}
""".strip()

    ham_yanit = ai_yaniti_al(sistem_ve_istek)
    if not ham_yanit:
        return None

    test_kodu = kod_blogu_temizle(ham_yanit)

    # Üretilen kodu kaydetmeden önce AST ile doğrula; bozuksa 1 kez otomatik düzeltme iste
    try:
        ast.parse(test_kodu)
        etiket_yaz("OK", "Yapay zekâ tarafından üretilen test kodu sözdizimi kontrolünden geçti.")
        return test_kodu
    except SyntaxError as e:
        etiket_yaz(
            "UYARI",
            f"Üretilen test kodunda sözdizimi hatası bulundu (Satır {e.lineno}: {e.msg}). "
            "Yapay zekâdan 1 kez otomatik düzeltme isteniyor...",
        )
        duzeltme_istegi = f"""
Aşağıdaki Python unittest kodunda Satır {e.lineno} konumunda SyntaxError var: {e.msg}
Lütfen kodu düzelt ve YALNIZCA çalıştırılabilir saf Python kodu döndür (Markdown veya açıklama ekleme):

{test_kodu}
""".strip()
        duzeltilmis_ham = ai_yaniti_al(duzeltme_istegi)
        if not duzeltilmis_ham:
            return None
        duzeltilmis_kod = kod_blogu_temizle(duzeltilmis_ham)
        if kod_kontrol(duzeltilmis_kod, etiket_goster=False):
            etiket_yaz("OK", "Otomatik düzeltilen test kodu sözdizimi kontrolünden geçti.")
            return duzeltilmis_kod
        etiket_yaz("HATA", "Düzeltme sonrası test kodu hâlâ geçersiz sözdizimine sahip.")
        return None


def test_dosyasini_kaydet(test_kodu: str, dosya_adi: str = TEST_DOSYASI) -> bool:
    if not test_kodu or not test_kodu.strip():
        etiket_yaz("HATA", "Kaydedilecek test kodu boş olduğu için işlem iptal edildi.")
        return False

    try:
        with open(dosya_adi, "w", encoding="utf-8") as f:
            f.write(test_kodu.strip() + "\n")

        if os.path.getsize(dosya_adi) == 0:
            etiket_yaz("HATA", f"'{dosya_adi}' boş kaydedildi.")
            return False

        etiket_yaz("OK", f"Üretilen testler '{dosya_adi}' dosyasına kaydedildi.")
        return True
    except Exception as e:
        etiket_yaz("HATA", f"Test dosyası kaydedilirken hata oluştu: {e}")
        return False


def testleri_calistir(test_dosyasi: str = TEST_DOSYASI):
    if not os.path.exists(test_dosyasi):
        etiket_yaz("UYARI", f"'{test_dosyasi}' bulunamadı. Önce test üretmelisiniz (Seçenek 3).")
        return None
    if os.path.getsize(test_dosyasi) == 0:
        etiket_yaz("UYARI", f"'{test_dosyasi}' boş. Önce geçerli test üretmelisiniz.")
        return None

    try:
        env = dict(os.environ)
        env["PYTHONIOENCODING"] = "utf-8"
        sonuc = subprocess.run(
            [sys.executable, "-m", "unittest", "-v", test_dosyasi],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        birlesik_cikti = "\n".join(
            parca for parca in (sonuc.stdout.strip(), sonuc.stderr.strip()) if parca
        )
        return {
            "returncode": sonuc.returncode,
            "stdout": sonuc.stdout,
            "stderr": sonuc.stderr,
            "cikti": birlesik_cikti,
        }
    except Exception as e:
        etiket_yaz("HATA", f"Testler çalıştırılırken hata oluştu: {e}")
        return None


def test_sonucu_analiz_et(calistirma_sonucu: dict) -> dict:
    cikti = calistirma_sonucu.get("cikti", "")
    returncode = calistirma_sonucu.get("returncode", 1)

    toplam_eslesme = re.search(r"Ran\s+(\d+)\s+test", cikti)
    toplam = int(toplam_eslesme.group(1)) if toplam_eslesme else 0

    basarisiz_eslesme = re.search(r"failures=(\d+)", cikti)
    basarisiz = int(basarisiz_eslesme.group(1)) if basarisiz_eslesme else 0

    hata_eslesme = re.search(r"errors=(\d+)", cikti)
    hata = int(hata_eslesme.group(1)) if hata_eslesme else 0

    if toplam == 0 and returncode != 0:
        gecen = 0
        hata = max(hata, 1)
        ozet = "Test dosyası çalıştırılırken beklenmeyen bir hata oluştu (0 test tamamlandı)."
    else:
        gecen = max(0, toplam - basarisiz - hata)
        if basarisiz == 0 and hata == 0 and returncode == 0:
            ozet = f"{toplam} testin {gecen}'i geçti, 0'ı başarısız."
        elif hata > 0:
            ozet = f"{toplam} testin {gecen}'i geçti, {basarisiz}'i başarısız, {hata}'i hatalı."
        else:
            ozet = f"{toplam} testin {gecen}'i geçti, {basarisiz}'i başarısız."

    return {
        "basarili_mi": returncode == 0,
        "returncode": returncode,
        "toplam": toplam,
        "gecen": gecen,
        "basarisiz": basarisiz,
        "hata": hata,
        "ozet": ozet,
    }


def hata_analizi(kaynak_kod: str, test_kodu: str, test_ciktisi: str):
    istem = f"""
Sen kıdemli bir Python QA ve yazılım mühendisisin.
Aşağıda test edilen kaynak kod, unittest test kodu ve başarısız test çıktısı verilmiştir.

Lütfen Türkçe ve madde madde şu başlıkları net şekilde yanıtla:
1. Hata kaynak kodda mı, yoksa test kodunda mı? (Açık karar ver)
2. Başarısız olan her testin kök nedeni nedir?
3. Sorun nasıl düzeltilmelidir? (Kısa düzeltme önerisi ver)

--- KAYNAK KOD ---
{kaynak_kod}

--- TEST KODU ---
{test_kodu}

--- TEST ÇIKTISI ---
{test_ciktisi}
""".strip()

    etiket_yaz("AI", "Başarısız test çıktısı yapay zekâ tarafından analiz ediliyor...")
    analiz = ai_yaniti_al(istem)
    if analiz:
        etiket_yaz("OK", "Yapay zekâ hata analizi tamamlandı.")
    return analiz


def rapor_olustur(
    hedef_dosya: str,
    analiz_sonucu: dict,
    test_ciktisi: str,
    ai_analizi: str = None,
    rapor_dosyasi: str = RAPOR_DOSYASI,
) -> bool:
    zaman = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    durum_metni = "BAŞARILI" if analiz_sonucu["basarili_mi"] else "BAŞARISIZ"

    bolum = [
        "=" * 70,
        f"ÇALIŞTIRMA TARİH/SAAT : {zaman}",
        f"HEDEF DOSYA           : {hedef_dosya}",
        f"GENEL DURUM           : {durum_metni} (returncode={analiz_sonucu['returncode']})",
        f"ÖZET                  : {analiz_sonucu['ozet']}",
        f"DETAY                 : Toplam={analiz_sonucu['toplam']} | Geçen={analiz_sonucu['gecen']} | Başarısız={analiz_sonucu['basarisiz']} | Hata={analiz_sonucu['hata']}",
        "-" * 70,
        "[TEST ÇIKTISI]",
        test_ciktisi.strip() or "(Çıktı yok)",
        "-" * 70,
        "[YAPAY ZEKÂ HATA ANALİZİ]",
        ai_analizi.strip() if ai_analizi else "Tüm testler geçtiği için hata analizi gerekmedi.",
        "=" * 70,
        "",
    ]

    try:
        with open(rapor_dosyasi, "a", encoding="utf-8") as f:
            f.write("\n".join(bolum) + "\n")
        etiket_yaz("OK", f"Rapor '{rapor_dosyasi}' dosyasına eklendi.")
        return True
    except Exception as e:
        etiket_yaz("HATA", f"Rapor yazılırken hata oluştu: {e}")
        return False


def tumunu_otomatik_calistir(durum: dict):
    hedef = durum["hedef_dosya"]
    print(f"\n[AŞAMA 1] {hedef} okunuyor...")
    kaynak = kaynak_kodu_oku(hedef)
    if not kaynak:
        return
    durum["kaynak_kod"] = kaynak
    etiket_yaz("OK", f"{hedef} başarıyla okundu.")

    print("[AŞAMA 2] Python sözdizimi kontrol ediliyor...")
    if not kod_kontrol(kaynak):
        durum["sozdizimi_ok"] = False
        etiket_yaz("UYARI", "Sözdizimi hatalı kaynak kod yapay zekâya gönderilmedi; işlem durduruldu.")
        return
    durum["sozdizimi_ok"] = True

    print("[AŞAMA 3] Yapay zekâ testleri üretiyor...")
    test_kodu = test_kodu_uret(kaynak, hedef)
    if not test_kodu:
        etiket_yaz("UYARI", "Test kodu üretilemediği için sonraki aşamalar durduruldu.")
        return
    durum["test_kodu"] = test_kodu

    print(f"[AŞAMA 4] {TEST_DOSYASI} kaydediliyor...")
    if not test_dosyasini_kaydet(test_kodu, TEST_DOSYASI):
        etiket_yaz("UYARI", "Test dosyası kaydedilemediği için sonraki aşamalar durduruldu.")
        return
    durum["test_kaydedildi"] = True

    print("[AŞAMA 5] Testler çalıştırılıyor...")
    calistirma = testleri_calistir(TEST_DOSYASI)
    if not calistirma:
        return
    durum["calistirma_sonucu"] = calistirma
    print(calistirma["cikti"])

    analiz = test_sonucu_analiz_et(calistirma)
    durum["analiz_sonucu"] = analiz
    if analiz["basarili_mi"]:
        etiket_yaz("OK", analiz["ozet"])
        durum["ai_hata_analizi"] = None
    else:
        etiket_yaz("UYARI", analiz["ozet"])
        print("[AŞAMA 6] Yapay zekâ hata analizi yapıyor...")
        ai_yorum = hata_analizi(kaynak, test_kodu, calistirma["cikti"])
        durum["ai_hata_analizi"] = ai_yorum
        if ai_yorum:
            print(f"\n{ai_yorum}\n")

    print(f"[AŞAMA 7] {RAPOR_DOSYASI} oluşturuluyor...")
    rapor_olustur(hedef, analiz, calistirma["cikti"], durum["ai_hata_analizi"])


def menu():
    durum = {
        "hedef_dosya": VARSAYILAN_HEDEF,
        "kaynak_kod": None,
        "sozdizimi_ok": False,
        "test_kodu": None,
        "test_kaydedildi": False,
        "calistirma_sonucu": None,
        "analiz_sonucu": None,
        "ai_hata_analizi": None,
    }

    while True:
        baslik_yaz(durum["hedef_dosya"])
        secim = input("Seçiminiz (0-10): ").strip()

        if secim == "0":
            etiket_yaz("OK", "Programdan çıkılıyor. İyi çalışmalar!")
            break

        elif secim == "1":
            kaynak = kaynak_kodu_oku(durum["hedef_dosya"])
            if kaynak:
                durum["kaynak_kod"] = kaynak
                etiket_yaz("OK", f"'{durum['hedef_dosya']}' içeriği:")
                print("-" * 64)
                print(kaynak)
                print("-" * 64)

        elif secim == "2":
            kaynak = kaynak_kodu_oku(durum["hedef_dosya"])
            if kaynak:
                durum["kaynak_kod"] = kaynak
                durum["sozdizimi_ok"] = kod_kontrol(kaynak)

        elif secim == "3":
            kaynak = kaynak_kodu_oku(durum["hedef_dosya"])
            if not kaynak:
                continue
            durum["kaynak_kod"] = kaynak
            if not kod_kontrol(kaynak):
                durum["sozdizimi_ok"] = False
                etiket_yaz("UYARI", "Önce sözdizimi hatasını düzeltin; hatalı kod AI'ya gönderilmez.")
                continue
            durum["sozdizimi_ok"] = True
            test_kodu = test_kodu_uret(kaynak, durum["hedef_dosya"])
            if test_kodu:
                durum["test_kodu"] = test_kodu
                durum["test_kaydedildi"] = test_dosyasini_kaydet(test_kodu, TEST_DOSYASI)

        elif secim == "4":
            if os.path.exists(TEST_DOSYASI):
                icerik = kaynak_kodu_oku(TEST_DOSYASI)
                if icerik:
                    durum["test_kodu"] = icerik
                    etiket_yaz("OK", f"'{TEST_DOSYASI}' içeriği:")
                    print("-" * 64)
                    print(icerik)
                    print("-" * 64)
            else:
                etiket_yaz("UYARI", "Henüz üretilmiş bir test dosyası yok. Önce 3 numaralı seçeneği çalıştırın.")

        elif secim == "5":
            calistirma = testleri_calistir(TEST_DOSYASI)
            if calistirma:
                durum["calistirma_sonucu"] = calistirma
                print("-" * 64)
                print(calistirma["cikti"])
                print("-" * 64)
                if calistirma["returncode"] == 0:
                    etiket_yaz("OK", "Tüm testler başarıyla geçti.")
                else:
                    etiket_yaz("UYARI", "Başarısız veya hatalı testler var. Analiz için 6 ve 7'yi kullanabilirsiniz.")

        elif secim == "6":
            if not durum["calistirma_sonucu"]:
                etiket_yaz("UYARI", "Önce testleri çalıştırmalısınız (Seçenek 5).")
                continue
            analiz = test_sonucu_analiz_et(durum["calistirma_sonucu"])
            durum["analiz_sonucu"] = analiz
            etiket_yaz("OK" if analiz["basarili_mi"] else "UYARI", analiz["ozet"])
            print(
                f"Toplam: {analiz['toplam']} | Geçen: {analiz['gecen']} | "
                f"Başarısız: {analiz['basarisiz']} | Hata: {analiz['hata']}"
            )

        elif secim == "7":
            if not durum["calistirma_sonucu"]:
                etiket_yaz("UYARI", "Önce testleri çalıştırmalısınız (Seçenek 5).")
                continue
            analiz = durum["analiz_sonucu"] or test_sonucu_analiz_et(durum["calistirma_sonucu"])
            durum["analiz_sonucu"] = analiz
            if analiz["basarili_mi"]:
                etiket_yaz("OK", "Tüm testler geçtiği için hata analizi gerekmiyor.")
                continue
            kaynak = durum["kaynak_kod"] or kaynak_kodu_oku(durum["hedef_dosya"]) or ""
            test_kodu = durum["test_kodu"] or kaynak_kodu_oku(TEST_DOSYASI) or ""
            yorum = hata_analizi(kaynak, test_kodu, durum["calistirma_sonucu"]["cikti"])
            if yorum:
                durum["ai_hata_analizi"] = yorum
                print("-" * 64)
                print(yorum)
                print("-" * 64)

        elif secim == "8":
            if durum["calistirma_sonucu"]:
                analiz = durum["analiz_sonucu"] or test_sonucu_analiz_et(durum["calistirma_sonucu"])
                durum["analiz_sonucu"] = analiz
                rapor_olustur(
                    durum["hedef_dosya"],
                    analiz,
                    durum["calistirma_sonucu"]["cikti"],
                    durum["ai_hata_analizi"],
                )
            if os.path.exists(RAPOR_DOSYASI):
                with open(RAPOR_DOSYASI, "r", encoding="utf-8") as f:
                    print("\n" + f.read())
            else:
                etiket_yaz("UYARI", "Henüz oluşturulmuş bir rapor yok. Önce testleri çalıştırın (Seçenek 5 veya 9).")

        elif secim == "9":
            tumunu_otomatik_calistir(durum)

        elif secim == "10":
            yeni_dosya = hedef_dosya_sec(durum["hedef_dosya"])
            if yeni_dosya != durum["hedef_dosya"]:
                durum["hedef_dosya"] = yeni_dosya
                durum["kaynak_kod"] = None
                durum["sozdizimi_ok"] = False
                durum["calistirma_sonucu"] = None
                durum["analiz_sonucu"] = None
                durum["ai_hata_analizi"] = None

        else:
            etiket_yaz("UYARI", "Geçersiz seçim yaptınız. Lütfen 0 ile 10 arasında bir sayı girin.")


def main():
    menu()


if __name__ == "__main__":
    main()