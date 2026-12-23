"""OpenCV'nin bulduğu bölgeleri altı hata türünden birine ayır."""

import argparse
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from kart.aday_filtre import hata_bul_filtreli, ikili_kesit
from kart.eslestirme import iou
from kart.goruntu_isleme import SONUCLAR, isaretle, kart_oku
from egitim.veri_hazirla import HATALAR

BOYUT = 32
MODEL = Path(__file__).resolve().parents[1] / "modeller" / "kart_cnn.keras"


def bolge_hazirla(referans, kontrol, kutu, ikili=None):
    """İki kartın aynı bölümünü ve farkını tek bir görüntüde birleştir."""
    x1, y1, x2, y2 = kutu
    h, w = referans.shape
    if kontrol.shape != referans.shape or not (0 <= x1 < x2 <= w and 0 <= y1 < y2 <= h):
        raise ValueError("Kart boyutları veya kutu sınırları uygun değil.")
    ilk = referans[y1:y2, x1:x2]
    son = kontrol[y1:y2, x1:x2]
    if ikili:
        ilk, son = ikili_kesit(ilk, son, ikili)
    fark = cv2.absdiff(ilk, son)
    bolge = cv2.merge([ilk, son, fark])
    return cv2.resize(bolge, (BOYUT, BOYUT), interpolation=cv2.INTER_AREA)


def model_yukle(yol=MODEL):
    if not yol.is_file():
        raise FileNotFoundError("Model bulunamadı. Önce python -m egitim.model_egit çalıştırın.")
    from tensorflow import keras
    return keras.models.load_model(yol, compile=False)


def tahmin_et(model, referans, kontrol):
    """Sadece iki görüntüyü kullanarak konum, sınıf ve softmax puanını bul."""
    kutular, _ = hata_bul_filtreli(referans, kontrol)
    return kutular, bolgeleri_siniflandir(model, referans, kontrol, kutular)


def bolgeleri_siniflandir(model, referans, kontrol, kutular, ikili=None):
    """Arayüzde ara görüntülerle birlikte bulunan kutuları yeniden hesaplama."""
    if not kutular:
        return np.empty((0, len(HATALAR)), dtype=np.float32)
    bolgeler = [bolge_hazirla(referans, kontrol, kutu, ikili) for kutu in kutular]
    return model(np.stack(bolgeler), training=False).numpy()


def yollar_birlesti_mi(ilk, son):
    """Kontroldeki yeni bakır, referansta ayrı olan iki yolu birleştiriyor mu?"""
    _, once = cv2.connectedComponents(np.uint8(ilk == 0))
    _, sonra = cv2.connectedComponents(np.uint8(son == 0))
    yeni = sonra[(ilk != 0) & (son == 0)]
    if not yeni.size:
        return False
    # En çok yeni bakır içeren parçanın hangi eski yolları kapsadığını say.
    parca = np.bincount(yeni).argmax()
    alanlar = np.bincount(once[sonra == parca])[1:]
    return np.count_nonzero(alanlar >= ilk.size * .05) >= 2


def kisa_devre_kutulari(kutular, puanlar, ref, kontrol, ayarlar):
    """Sadece doğrulanan kısa devrelerin sonuç kutusuna çevredeki yolları ekle."""
    if not ayarlar.get("ikili"):
        return kutular
    h, w = kontrol.shape
    sonuc = list(kutular)
    for i, (x, y, a, b) in enumerate(kutular):
        if puanlar[i].argmax() + 1 != 2:  # Kısa devre
            continue
        ilk, son = ikili_kesit(ref[y:b, x:a], kontrol[y:b, x:a], ayarlar["ikili"])
        if not yollar_birlesti_mi(ilk, son):
            continue
        # Uzun kenarın %15'i kadar genişlet, ince köprülerde kalınlığın yarısını aşma.
        kalinlik = min(a - x, b - y) - 2 * ayarlar["pay"]
        pay = max(0, min(round(max(a - x, b - y) * .15), kalinlik // 2))
        yeni = (max(0, x - pay), max(0, y - pay), min(w, a + pay), min(h, b + pay))
        if not any(i != j and iou(yeni, diger) > 0 for j, diger in enumerate(sonuc)):
            sonuc[i] = yeni
    return sonuc


def sonuc_tablosu(kutular, puanlar):
    tablo = pd.DataFrame(kutular, columns=["x1", "y1", "x2", "y2"])
    # Ağın çıkışı 0'dan, DeepPCB sınıf numaraları 1'den başlıyor.
    tablo["tur"] = puanlar.argmax(axis=1) + 1
    tablo["tahmin"] = tablo["tur"].map(HATALAR)
    tablo["puan"] = puanlar.max(axis=1)
    tablo.index += 1
    tablo.index.name = "sira"
    return tablo


def kart_grafigi(numara, kontrol, kutular, tablo):
    import matplotlib.pyplot as plt

    kart = cv2.cvtColor(isaretle(kontrol, kutular), cv2.COLOR_BGR2RGB)
    fig, (sol, sag) = plt.subplots(1, 2, figsize=(12, max(7, len(tablo) * 0.55 + 1.8)),
                                   gridspec_kw={"width_ratios": [1.45, 1]})
    fig.subplots_adjust(left=0.025, right=0.98, top=0.87, bottom=0.09, wspace=0.08)
    fig.set_facecolor("#f2f5f7")
    fig.text(0.028, 0.925, f"Kart {numara}  /  Hata tahminleri", size=20,
             color="#18364d", weight="bold")
    sol.imshow(kart)
    sol.axis("off")
    sag.axis("off")
    sag.set_xlim(0, 1)
    sag.set_ylim(-0.6, max(1, len(tablo)) + 0.6)
    for x, ad in [(0.00, "NO"), (0.16, "HATA TÜRÜ"), (0.83, "PUAN")]:
        sag.text(x, max(1, len(tablo)), ad, weight="bold", color="#426076", va="center")
    for i, satir in tablo.iterrows():
        y = len(tablo) - i
        sag.axhline(y + 0.5, color="#cedce3", lw=0.8)
        sag.text(0.01, y, str(i), color="#ae211c", weight="bold", size=12, va="center")
        sag.text(0.16, y, satir.tahmin, color="#153651", size=12, va="center")
        puan = "> %99,9" if satir.puan > 0.999 else f"%{100 * satir.puan:.1f}".replace(".", ",")
        sag.text(0.99, y, puan, ha="right",
                 color="#00695e", size=12, va="center")
    if tablo.empty:
        sag.text(0, 0, "Şüpheli bölge bulunmadı.")
    fig.text(0.028, 0.035, "Puan, modelin seçtiği sınıfın softmax değeridir. "
             "Her şüpheli bölgeye altı türden biri atanır.", color="#426076", size=10)
    return fig


def kaydet(numara):
    referans, kontrol = kart_oku(numara)
    kutular, puanlar = tahmin_et(model_yukle(), referans, kontrol)
    tablo = sonuc_tablosu(kutular, puanlar)
    klasor = SONUCLAR / numara
    klasor.mkdir(parents=True, exist_ok=True)
    tablo.to_csv(klasor / "tahminler.csv")
    fig = kart_grafigi(numara, kontrol, kutular, tablo)
    fig.savefig(klasor / "tahminler.png", dpi=150)
    print(tablo.round(4).to_string())
    print(f"Sonuçlar kaydedildi: {klasor}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numara", nargs="?", default="00041000", help="8 haneli kart numarası")
    args = parser.parse_args()
    try:
        kaydet(args.numara)
    except (ValueError, OSError) as hata:
        parser.error(str(hata))
