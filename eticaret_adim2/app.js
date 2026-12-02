// Velvet Aura - Ortak Sepet ve Durum Motoru

const STORAGE_KEY = 'eticaret_sepet';

function sayiyaCevir(deger, varsayilan = 0) {
    if (typeof deger === 'number') {
        return Number.isFinite(deger) ? deger : varsayilan;
    }
    if (typeof deger === 'string') {
        const temiz = deger.replace(/[^\d.,-]/g, '').replace(',', '.');
        const sayi = parseFloat(temiz);
        return Number.isFinite(sayi) ? sayi : varsayilan;
    }
    return varsayilan;
}

function urunNormalizeEt(urun) {
    const hamFiyat = urun && urun.fiyat !== undefined
        ? urun.fiyat
        : (urun && urun.price !== undefined ? urun.price : 0);
    const hamGorsel = urun && (urun.gorsel || urun.image || urun.resim)
        ? (urun.gorsel || urun.image || urun.resim)
        : 'https://placehold.co/600x400/2b1820/d4af37?text=Velvet+Aura';
    const hamStok = urun && urun.stok !== undefined
        ? urun.stok
        : (urun && urun.stock !== undefined ? urun.stock : 99);

    return {
        id: urun && urun.id !== undefined ? urun.id : Date.now(),
        ad: urun && (urun.ad || urun.name || urun.baslik)
            ? String(urun.ad || urun.name || urun.baslik)
            : 'Ürün',
        fiyat: Math.max(0, sayiyaCevir(hamFiyat, 0)),
        gorsel: String(hamGorsel),
        adet: Math.max(1, Math.floor(sayiyaCevir(urun && urun.adet !== undefined ? urun.adet : 1, 1))),
        stok: Math.max(1, Math.floor(sayiyaCevir(hamStok, 99)))
    };
}

function sepetiGetir() {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return [];
        const parsed = JSON.parse(raw);
        if (!Array.isArray(parsed)) return [];
        return parsed.map(item => urunNormalizeEt(item));
    } catch (e) {
        console.error("Sepet okuma hatası:", e);
        return [];
    }
}

function sepetiKaydet(sepet) {
    try {
        const temizSepet = Array.isArray(sepet) ? sepet.map(item => urunNormalizeEt(item)) : [];
        localStorage.setItem(STORAGE_KEY, JSON.stringify(temizSepet));
        sepetSayaciniGuncelle();
    } catch (e) {
        console.error("Sepet kaydetme hatası:", e);
    }
}

function sepetSayaciniGuncelle() {
    const sepet = sepetiGetir();
    const toplamAdet = sepet.reduce((toplam, urun) => toplam + sayiyaCevir(urun.adet, 0), 0);
    const sayacElemanlari = document.querySelectorAll('#sepet-sayac');
    sayacElemanlari.forEach(el => {
        el.textContent = toplamAdet;
    });
}

function toastGoster(mesaj = 'Ürün sepete eklendi!') {
    const eskiToast = document.getElementById('velvet-toast');
    if (eskiToast) eskiToast.remove();

    const toast = document.createElement('div');
    toast.id = 'velvet-toast';
    toast.textContent = mesaj;

    toast.style.position = 'fixed';
    toast.style.top = '20px';
    toast.style.right = '20px';
    toast.style.backgroundColor = '#201217';
    toast.style.color = '#d4af37';
    toast.style.border = '1px solid #d4af37';
    toast.style.padding = '12px 24px';
    toast.style.borderRadius = '8px';
    toast.style.zIndex = '9999';
    toast.style.fontFamily = "'Playfair Display', serif";
    toast.style.boxShadow = '0 5px 15px rgba(0,0,0,0.3)';
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 0.3s ease';

    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '1';
    }, 50);

    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function sepeteEkle(urun, eklenecekAdet = 1) {
    if (!urun) return;
    let sepet = sepetiGetir();
    const normUrun = urunNormalizeEt(urun);
    const adetSayisi = Math.max(1, Math.floor(sayiyaCevir(eklenecekAdet, 1)));
    const mevcutIndex = sepet.findIndex(item => String(item.id) === String(normUrun.id));
    const maksimumStok = normUrun.stok;

    if (mevcutIndex > -1) {
        const yeniAdet = sepet[mevcutIndex].adet + adetSayisi;
        if (yeniAdet <= maksimumStok) {
            sepet[mevcutIndex].adet = yeniAdet;
        } else {
            sepet[mevcutIndex].adet = maksimumStok;
            sepetiKaydet(sepet);
            toastGoster('Maksimum stok sınırına ulaşıldı!');
            return;
        }
    } else {
        const finalAdet = adetSayisi <= maksimumStok ? adetSayisi : maksimumStok;
        sepet.push({
            id: normUrun.id,
            ad: normUrun.ad,
            fiyat: normUrun.fiyat,
            gorsel: normUrun.gorsel,
            adet: finalAdet,
            stok: maksimumStok
        });
        if (adetSayisi > maksimumStok) {
            sepetiKaydet(sepet);
            toastGoster('Maksimum stok sınırına ulaşıldı!');
            return;
        }
    }

    sepetiKaydet(sepet);
    toastGoster('Ürün sepete eklendi!');
}

function adetDegistir(id, delta) {
    let sepet = sepetiGetir();
    const index = sepet.findIndex(item => String(item.id) === String(id));

    if (index > -1) {
        const yeniAdet = sepet[index].adet + sayiyaCevir(delta, 0);
        if (yeniAdet > 0) {
            if (yeniAdet <= sepet[index].stok) {
                sepet[index].adet = yeniAdet;
            } else {
                toastGoster('Maksimum stok sınırındasınız.');
                return;
            }
        } else {
            sepet.splice(index, 1);
        }
        sepetiKaydet(sepet);

        if (typeof sepetSayfasiniGuncelle === 'function') {
            sepetSayfasiniGuncelle();
        }
    }
}

function urunuSil(id) {
    let sepet = sepetiGetir();
    sepet = sepet.filter(item => String(item.id) !== String(id));
    sepetiKaydet(sepet);

    if (typeof sepetSayfasiniGuncelle === 'function') {
        sepetSayfasiniGuncelle();
    }
    toastGoster('Ürün sepetten kaldırıldı.');
}

function sepetiTemizle() {
    localStorage.removeItem(STORAGE_KEY);
    sepetSayaciniGuncelle();
    if (typeof sepetSayfasiniGuncelle === 'function') {
        sepetSayfasiniGuncelle();
    }
}

document.addEventListener('DOMContentLoaded', () => {
    sepetSayaciniGuncelle();
});