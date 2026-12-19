"""200 doğrulama kartında yapay kayma ve kontrast kaybını karşılaştır."""

import cv2
import numpy as np
import pandas as pd

from dogrula import eslestir
from goruntu_isleme import cift_oku, hata_bul
from on_isleme import yuklemeyi_hazirla
from veri_hazirla import VERI, etiketleri_oku


def kaydir(resim, x, y):
    matris = np.float32([[1, 0, x], [0, 1, y]])
    return cv2.warpAffine(resim, matris, (640, 640), borderMode=cv2.BORDER_REPLICATE)


def soluk(resim):
    return np.rint((resim.astype(float) - 128) * .7 + 128).astype(np.uint8)


def olc(ref, kontrol, gercek):
    kutular, _ = hata_bul(ref, kontrol)
    return len(eslestir(kutular, gercek)), len(kutular)


def dogrula():
    kartlar = pd.read_csv(VERI / "dogrulama.csv", dtype={"no": str})
    kosullar = [("Orijinal", 0, 0, False), ("3 px", 3, 0, False), ("5 px", 5, 0, False),
                ("Soluk", 0, 0, True), ("Soluk ve kaymış", -4, 3, True)]
    sonuclar = []
    for kart in kartlar.itertuples():
        ref, kontrol = cift_oku(kart)
        etiketler = list(etiketleri_oku(kart.etiket))
        for ad, dx, dy, azalt in kosullar:
            a, b = ref, kaydir(kontrol, dx, dy)
            if azalt:
                a, b = soluk(a), soluk(b)
            gercek = [(x+dx, y+dy, u+dx, v+dy) for x, y, u, v, _ in etiketler]
            once, adet = olc(a, b, gercek)
            try:
                hazir, son, _ = yuklemeyi_hazirla(a, b)
                sonra, yeni = olc(hazir, son, gercek)
                ret = 0
            except ValueError:
                # Reddedilen kartın etiketlerini de paydaya kat.
                sonra, yeni, ret = 0, 0, 1
            sonuclar.append((ad, len(gercek), once, adet, sonra, yeni, ret))
    tablo = pd.DataFrame(sonuclar, columns=["koşul", "etiket", "önce", "adet", "sonra", "yeni", "ret"])
    t = tablo.groupby("koşul", sort=False).sum()
    t["F1 önce"] = 2 * t.önce / (t.adet + t.etiket)
    t["F1 sonra"] = 2 * t.sonra / (t.yeni + t.etiket)
    return t


if __name__ == "__main__":
    print(dogrula().round(4).to_string())
