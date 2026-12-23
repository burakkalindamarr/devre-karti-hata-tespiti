"""Hizalanmış iki kartı karşılaştırıp olası hataların yerlerini bul."""

import argparse

import cv2
import numpy as np
import pandas as pd

from egitim.veri_indir import VERI

SONUCLAR = VERI.parent / "sonuclar"


def cift_oku(kart):
    resimler = []
    for yol in [kart.referans, kart.kontrol]:
        dosya = VERI / "PCBData" / yol
        resim = cv2.imread(str(dosya), cv2.IMREAD_GRAYSCALE)
        if resim is None:
            raise ValueError(f"Görüntü okunamadı: {dosya}")
        resimler.append(resim)
    return resimler


def kart_oku(numara):
    for bolum in ["egitim", "dogrulama"]:
        liste = pd.read_csv(VERI / f"{bolum}.csv", dtype={"no": str})
        secim = liste[liste.no == numara]
        if not secim.empty:
            return cift_oku(secim.iloc[0])
    raise ValueError(f"{numara} eğitim veya doğrulama listesinde yok.")


def kutulari_bul(maske, pay=13):
    """Her dış konturu (x1, y1, x2, y2) kutusuna al. Sağ ve alt sınır hariç."""
    yukseklik, genislik = maske.shape
    konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    kutular = []
    for kontur in konturlar:
        x, y, en, boy = cv2.boundingRect(kontur)
        # Kartın kenarını aşmadan hatanın çevresinden de biraz al.
        x1, y1 = max(0, x - pay), max(0, y - pay)
        x2, y2 = min(genislik, x + en + pay), min(yukseklik, y + boy + pay)
        kutular.append((x1, y1, x2, y2))
    return sorted(kutular, key=lambda k: (k[1], k[0]))


def fark_hesapla(referans, kontrol):
    """Görüntü çiftinin mutlak farkını ve yerel ortalamasını hesapla."""
    if referans.shape != kontrol.shape or referans.ndim != 2:
        raise ValueError("İki görüntü aynı boyutta ve gri seviyede olmalı.")
    if referans.dtype != np.uint8 or kontrol.dtype != np.uint8:
        raise ValueError("Piksel değerleri 8 bit (uint8) olmalı.")

    fark = cv2.absdiff(referans, kontrol)
    # Yol kenarlarındaki ince izlerin etkisini komşu piksellerle azalt.
    ortalama = cv2.blur(fark, (5, 5))
    return fark, ortalama


def maskele(ortalama, esik, ac=0, kapa=6):
    """Analiz ve deney ekranında aynı eşikleme ve morfoloji adımlarını uygula."""
    ham = cv2.threshold(ortalama, esik, 255, cv2.THRESH_BINARY)[1]
    sonuc = ham
    for islem, yaricap in [(cv2.MORPH_OPEN, ac), (cv2.MORPH_CLOSE, kapa)]:
        if yaricap:
            boy = 2 * yaricap + 1
            cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (boy, boy))
            sonuc = cv2.morphologyEx(sonuc, islem, cekirdek)
    return ham, sonuc


def hata_bul(referans, kontrol):
    """Eğitim ve karşılaştırma için açılma ve kapanma adımlarını da üret."""
    fark, ortalama = fark_hesapla(referans, kontrol)
    _, esik = cv2.threshold(ortalama, 190, 255, cv2.THRESH_BINARY)

    # Açılma: önce aşındır, sonra kalan bölgeleri tekrar genişlet.
    kucuk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    asinma = cv2.erode(esik, kucuk, borderType=cv2.BORDER_CONSTANT, borderValue=0)
    acilma = cv2.dilate(asinma, kucuk)

    # Kapanma: aynı hataya ait yakın parçaları birleştir.
    buyuk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))
    kapanma = cv2.morphologyEx(acilma, cv2.MORPH_CLOSE, buyuk)
    adimlar = {
        "fark": fark, "ortalama": ortalama, "esik": esik,
        "asinma": asinma, "acilma": acilma, "kapanma": kapanma,
    }
    return kutulari_bul(kapanma), adimlar


def isaretle(kontrol, kutular):
    """BGR biçiminde, numaralı bir sonuç görüntüsü oluştur."""
    sonuc = cv2.cvtColor(kontrol, cv2.COLOR_GRAY2BGR)
    for no, (x1, y1, x2, y2) in enumerate(kutular, start=1):
        cv2.rectangle(sonuc, (x1, y1), (x2 - 1, y2 - 1), (38, 60, 230), 3)
        # Numaranın her iki kart renginde de okunması için arkasını doldur.
        sag = x2 - 1
        sol = max(0, sag - (22 if no < 10 else 31))
        ust = y1 - 21 if y1 >= 21 else y1
        cv2.rectangle(sonuc, (sol, ust), (sag, ust + 20), (30, 38, 184), -1)
        cv2.putText(sonuc, str(no), (sol + 5, ust + 16), cv2.FONT_HERSHEY_SIMPLEX,
                    0.55, (255, 255, 255), 2, cv2.LINE_AA)
    return sonuc


def kaydet(numara):
    referans, kontrol = kart_oku(numara)
    kutular, adimlar = hata_bul(referans, kontrol)
    klasor = SONUCLAR / numara
    klasor.mkdir(parents=True, exist_ok=True)
    adimlar["sonuc"] = isaretle(kontrol, kutular)
    for ad, resim in adimlar.items():
        if not cv2.imwrite(str(klasor / f"{ad}.png"), resim):
            raise OSError(f"{ad}.png kaydedilemedi.")
    tablo = pd.DataFrame(kutular, columns=["x1", "y1", "x2", "y2"])
    tablo.index += 1
    tablo.to_csv(klasor / "kutular.csv", index_label="sira")
    print(f"{numara} kartında {len(kutular)} şüpheli bölge bulundu.")
    print(f"Çıktılar: {klasor}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numara", nargs="?", default="00041000", help="8 haneli kart numarası")
    args = parser.parse_args()
    try:
        kaydet(args.numara)
    except (ValueError, OSError) as hata:
        parser.error(str(hata))
