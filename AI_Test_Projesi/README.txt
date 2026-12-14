YAPAY ZEKA DESTEKLI OTOMATIK BIRIM TEST VE HATA ANALIZ SISTEMI
================================================================

Proje Aciklamasi:
Bu uygulama, verilen Python kaynak kodunun (varsayilan: hedef.py) sozdizimini
ast.parse() ile kontrol eder, yapay zeka (Gemini API) kullanarak unittest birim
testleri uretir, testleri subprocess ile otomatik calistirir, basarisiz testler
icin yapay zeka destekli hata analizi yapar ve tum sonuclari tarih/saat bilgisiyle
rapor.txt dosyasina kaydeder.

Dosya Yapisi:
- main.py          : Ana program ve menu yonetimi
- hedef.py         : Test edilen ornek siparis/indirim hesaplama modulu
- test_uretilen.py : Yapay zeka tarafindan uretilen unittest test dosyasi
- rapor.txt        : Test sonuclari ve AI hata analiz raporu
- README.txt       : Kullanim aciklamasi

Gereksinimler:
- Python 3.10+
- google-genai kutuphanesi (kurulum: pip install google-genai)

Calistirma Adimlari (PowerShell):
1. API anahtarini ortam degiskeni olarak tanimlayin:
   $env:GEMINI_API_KEY="API_ANAHTARINIZ"
2. Programi baslatin:
   python main.py
3. Menuden 1-10 arasi secenekleri kullanabilir veya 9 ile tum asamalari
   sirayla otomatik calistirabilirsiniz.