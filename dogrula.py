"""Etiketlere yalnızca tahminler yapıldıktan sonra bakarak konumu ölç."""

import pandas as pd

from goruntu_isleme import SONUCLAR, cift_oku, hata_bul, kutulari_bul
from veri_hazirla import VERI, etiketleri_oku


def iou(a, b):
    """İki kutunun kesişim alanını birleşim alanına böl."""
    en = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    boy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    kesisim = en * boy
    alan_a = (a[2] - a[0]) * (a[3] - a[1])
    alan_b = (b[2] - b[0]) * (b[3] - b[1])
    return kesisim / (alan_a + alan_b - kesisim)


def eslestir(tahminler, gercekler, esik=0.50):
    # En çok örtüşen kutudan başla. Her kutuyu en fazla bir kez say.
    adaylar = []
    for i, tahmin in enumerate(tahminler):
        for j, gercek in enumerate(gercekler):
            oran = iou(tahmin, gercek)
            if oran >= esik:
                adaylar.append((oran, i, j))

    eslesen = {}
    kullanilan = set()
    for oran, i, j in sorted(adaylar, reverse=True):
        if i not in eslesen and j not in kullanilan:
            eslesen[i] = j
            kullanilan.add(j)
    return eslesen


def dogrula():
    kartlar = pd.read_csv(VERI / "dogrulama.csv", dtype={"no": str})
    satirlar = []
    for kart in kartlar.itertuples():
        referans, kontrol = cift_oku(kart)
        kutular, adimlar = hata_bul(referans, kontrol)
        yontemler = {
            "Eşikleme": kutulari_bul(adimlar["esik"]),
            "Açılma sonrası": kutulari_bul(adimlar["acilma"]),
            "Kapanma sonrası": kutular,
        }
        gercekler = [kutu[:4] for kutu in etiketleri_oku(kart.etiket)]
        for ad, tahminler in yontemler.items():
            bulunan = len(eslestir(tahminler, gercekler))
            satirlar.append({
                "kart": kart.no, "yontem": ad, "bulunan": bulunan,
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


if __name__ == "__main__":
    print(dogrula().round(4).to_string())
