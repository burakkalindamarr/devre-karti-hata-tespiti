"""Küçük izleri aşındırmadan topla, yanlış alarm adaylarını CNN'den önce ele."""

from functools import lru_cache
from hashlib import sha256

import cv2
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from dogrula import eslestir
from goruntu_isleme import cift_oku, hata_bul, kutulari_bul
from veri_hazirla import VERI, etiketleri_oku

ORNEKLER = VERI.parent / "modeller" / "adaylar.npz"
ESIK = 170
OY_SINIRI = 0.50


def adaylar(ortalama):
    maske = cv2.threshold(ortalama, ESIK, 255, cv2.THRESH_BINARY)[1]
    cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    birlesik = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, cekirdek)
    return kutulari_bul(birlesik), maske, birlesik


def ozellikler(ref, kontrol, ortalama, kutu):
    """Kutunun tamamında ve merkezinde değişimin yönünü ve yoğunluğunu ölç."""
    x, y, a, b = kutu
    en, boy = a - x, b - y
    ton = ortalama[y:b, x:a]
    fark = kontrol[y:b, x:a].astype(np.int16) - ref[y:b, x:a]
    satir = [min(en, boy), max(en, boy), en * boy, ton.max()]
    for pay in (0, 9):
        alan = np.s_[pay:boy-pay, pay:en-pay]
        bolge = fark[alan]
        arti = np.count_nonzero(bolge > 127)
        eksi = np.count_nonzero(bolge < -127)
        toplam = arti + eksi
        satir.extend([toplam, min(arti, eksi), max(arti, eksi), abs(arti-eksi)/(toplam+1)])
        satir.extend(np.count_nonzero(ton[alan] > t) for t in (80, 140, 180, 220, 250))
    return satir


def hazirla():
    # Yalnızca eğitim kartlarından sayısal özellikleri sakla.
    x, y = [], []
    for kart in pd.read_csv(VERI / "egitim.csv", dtype=str).itertuples():
        ref, kontrol = cift_oku(kart)
        ortalama = cv2.blur(cv2.absdiff(ref, kontrol), (5, 5))
        kutular, _, _ = adaylar(ortalama)
        esler = eslestir(kutular, list(etiketleri_oku(kart.etiket)))
        for i, kutu in enumerate(kutular):
            x.append(ozellikler(ref, kontrol, ortalama, kutu))
            y.append(i in esler)
    ORNEKLER.parent.mkdir(exist_ok=True)
    np.savez_compressed(ORNEKLER, x=np.asarray(x, dtype=np.float32), y=y)
    print(f"{len(y)} aday, {sum(y)} eşleşme, {len(y)-sum(y)} yanlış alarm")


@lru_cache(maxsize=1)
def filtre_yukle(surum):
    # Her süreçte bir kez, sabit tohumla aynı ağaçları kur.
    with np.load(ORNEKLER, allow_pickle=False) as veri:
        return RandomForestClassifier(n_estimators=60, max_depth=12, min_samples_leaf=3,
                                      random_state=42).fit(veri["x"], veri["y"])


def model_izi(cnn):
    return sha256(cnn.read_bytes() + ORNEKLER.read_bytes() + str((ESIK, OY_SINIRI)).encode()).hexdigest()


def suz(ref, kontrol, ara):
    kutular, ara["hassas"], ara["birlesik"] = adaylar(ara["ortalama"])
    if not kutular:
        return []
    if not ORNEKLER.is_file():
        raise FileNotFoundError("Önce python aday_filtre.py komutunu çalıştırın.")
    orman = filtre_yukle(ORNEKLER.stat().st_mtime_ns)
    x = [ozellikler(ref, kontrol, ara["ortalama"], k) for k in kutular]
    puan = orman.predict_proba(x)[:, 1]
    return [k for k, p in zip(kutular, puan) if p >= OY_SINIRI]


def hata_bul_filtreli(ref, kontrol):
    _, ara = hata_bul(ref, kontrol)
    return suz(ref, kontrol, ara), ara


if __name__ == "__main__":
    hazirla()
