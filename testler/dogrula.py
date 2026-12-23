"""Doğrulama kartlarında konum, sınıflandırma ve ön işlemi ölç."""

import argparse

import cv2
import numpy as np
import pandas as pd

from egitim.veri_hazirla import VERI, etiketleri_oku
from kart.eslestirme import eslestir
from kart.goruntu_isleme import SONUCLAR, cift_oku, hata_bul, kutulari_bul
from kart.on_isleme import yuklemeyi_hazirla


def dogrulama_kartlari():
    liste = pd.read_csv(VERI / "dogrulama.csv", dtype={"no": str})
    for kart in liste.itertuples():
        ref, kontrol = cift_oku(kart)
        yield kart.no, ref, kontrol, list(etiketleri_oku(kart.etiket))


def dogrula():
    satirlar = []
    for no, referans, kontrol, gercekler in dogrulama_kartlari():
        kutular, adimlar = hata_bul(referans, kontrol)
        yontemler = {
            "Eşikleme": kutulari_bul(adimlar["esik"]),
            "Açılma sonrası": kutulari_bul(adimlar["acilma"]),
            "Kapanma sonrası": kutular,
        }
        for ad, tahminler in yontemler.items():
            bulunan = len(eslestir(tahminler, gercekler))
            satirlar.append({
                "kart": no, "yontem": ad, "bulunan": bulunan,
                "yanlis_alarm": len(tahminler) - bulunan,
                "kacan": len(gercekler) - bulunan,
            })

    tablo = pd.DataFrame(satirlar)
    SONUCLAR.mkdir(exist_ok=True)
    tablo.to_csv(SONUCLAR / "dogrulama.csv", index=False)
    ozet = tablo.groupby("yontem", sort=False)[["bulunan", "yanlis_alarm", "kacan"]].sum()
    tp = ozet.bulunan
    ozet["kesinlik"] = tp / (tp + ozet.yanlis_alarm).clip(lower=1)
    ozet["duyarlilik"] = tp / (tp + ozet.kacan).clip(lower=1)
    ozet["F1"] = 2 * tp / (2 * tp + ozet.yanlis_alarm + ozet.kacan).clip(lower=1)
    return ozet


def cnn_dogrula():
    from egitim.model_egit import veri_oku
    from kart.siniflandir import model_yukle, tahmin_et

    model = model_yukle()
    bolgeler, turler = veri_oku("dogrulama")
    siniflar = model.predict(bolgeler, batch_size=64, verbose=0).argmax(axis=1)
    dogru = np.count_nonzero(siniflar == turler)
    print(f"Etiket kutularında doğru sınıf: {dogru}/{len(turler)} (%{100 * dogru / len(turler):.2f})")

    satirlar = []
    for no, ref, kontrol, gercekler in dogrulama_kartlari():
        kutular, puanlar = tahmin_et(model, ref, kontrol)
        eslesen = eslestir(kutular, gercekler)
        dogru_sayi = sum(int(puanlar[i].argmax()) + 1 == gercekler[j][4]
                          for i, j in eslesen.items())
        satirlar.append({
            "kart": no, "etiket": len(gercekler), "aday": len(kutular),
            "eslesen": len(eslesen), "dogru_tur_ve_konum": dogru_sayi,
        })

    sonuc = pd.DataFrame(satirlar)
    SONUCLAR.mkdir(exist_ok=True)
    sonuc.to_csv(SONUCLAR / "cnn_dogrulama.csv", index=False)
    bulunan = sonuc.eslesen.sum()
    tam = sonuc.dogru_tur_ve_konum.sum()
    print(f"OpenCV ile eşleşen kutularda doğru sınıf: {tam}/{bulunan}")
    print(f"Konumu ve türü doğru bulunan hata: {tam}/{sonuc.etiket.sum()}")
    print(f"Eşleşmeyen tahmin: {sonuc.aday.sum() - bulunan}")
    print(f"Kaçan hata: {sonuc.etiket.sum() - bulunan}")


def kaydir(resim, x, y):
    matris = np.float32([[1, 0, x], [0, 1, y]])
    return cv2.warpAffine(resim, matris, resim.shape[::-1], borderMode=cv2.BORDER_REPLICATE)


def soluk(resim):
    return np.rint((resim.astype(float) - 128) * .7 + 128).astype(np.uint8)


def olc(ref, kontrol, gercek):
    kutular, _ = hata_bul(ref, kontrol)
    return len(eslestir(kutular, gercek)), len(kutular)


def on_isleme_dogrula():
    kosullar = [("Orijinal", 0, 0, False), ("3 px", 3, 0, False), ("5 px", 5, 0, False),
                ("Soluk", 0, 0, True), ("Soluk ve kaymış", -4, 3, True)]
    sonuclar = []
    for no, ref, kontrol, etiketler in dogrulama_kartlari():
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("konu", nargs="?", choices=["konum", "cnn", "on_isleme"], default="konum")
    konu = parser.parse_args().konu
    if konu == "cnn":
        cnn_dogrula()
    else:
        tablo = dogrula() if konu == "konum" else on_isleme_dogrula()
        print(tablo.round(4).to_string())
