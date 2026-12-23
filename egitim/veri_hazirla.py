"""DeepPCB listesindeki görüntü çiftlerini ve hata kutularını kontrol et."""

from hashlib import sha256
from pathlib import Path

import cv2
import pandas as pd

from egitim.veri_indir import VERI

KOK = VERI / "PCBData"
HATALAR = {
    1: "Kopuk yol",
    2: "Kısa devre",
    3: "Kenar oyuğu",
    4: "Çıkıntı",
    5: "Fazladan bakır",
    6: "Küçük delik",
}


def goruntu_kontrol(yol):
    resim = cv2.imread(str(KOK / yol), cv2.IMREAD_GRAYSCALE)
    if resim is None or resim.shape != (640, 640):
        raise ValueError(f"Görüntü okunamadı veya boyutu yanlış: {yol}")
    return sha256(resim.tobytes()).hexdigest()


def etiketleri_oku(yol):
    satirlar = (KOK / yol).read_text(encoding="utf-8").splitlines()
    if not satirlar:
        raise ValueError(f"Etiket dosyası boş: {yol}")
    for satir in satirlar:
        x1, y1, x2, y2, tur = map(int, satir.split())
        if not (0 <= x1 < x2 <= 640 and 0 <= y1 < y2 <= 640 and tur in HATALAR):
            raise ValueError(f"Geçersiz kutu veya hata türü: {yol} - {satir}")
        yield x1, y1, x2, y2, tur


def hazirla():
    ciftler = []
    kutular = []
    gorulen = {}
    for liste in ["trainval.txt", "test.txt"]:
        for satir in (KOK / liste).read_text(encoding="utf-8").splitlines():
            ad, etiket = satir.split()
            numara = Path(ad).stem
            if numara != Path(etiket).stem:
                raise ValueError(f"Görüntü ve etiket numarası farklı: {satir}")

            # Aynı gruptaki benzer kartları eğitim ve doğrulama arasında bölme.
            if liste == "test.txt":
                bolum = "test"
            elif ad.startswith("group00041/"):
                bolum = "dogrulama"
            else:
                bolum = "egitim"

            # Listede tek ad yazıyor, diskte ise iki ayrı görüntü var.
            referans = ad.removesuffix(".jpg") + "_temp.jpg"
            kontrol = ad.removesuffix(".jpg") + "_test.jpg"
            for yol in [referans, kontrol]:
                iz = goruntu_kontrol(yol)
                if gorulen.setdefault(iz, bolum) != bolum:
                    raise ValueError(f"Aynı görüntü farklı kümelerde yer alıyor: {yol}")

            ciftler.append((numara, bolum, referans, kontrol, etiket))
            for x1, y1, x2, y2, tur in etiketleri_oku(etiket):
                kutular.append((numara, bolum, x1, y1, x2, y2, tur, HATALAR[tur]))

    kartlar = pd.DataFrame(ciftler, columns=["no", "bolum", "referans", "kontrol", "etiket"])
    hatalar = pd.DataFrame(kutular, columns=["no", "bolum", "x1", "y1", "x2", "y2", "tur", "hata"])
    beklenen = {"egitim": 800, "dogrulama": 200, "test": 500}
    if not kartlar.no.is_unique or kartlar.bolum.value_counts().to_dict() != beklenen:
        raise ValueError("Kart numaralarını ve küme büyüklüklerini kontrol edin.")

    for bolum in beklenen:
        secim = kartlar[kartlar.bolum == bolum]
        secim.to_csv(VERI / f"{bolum}.csv", index=False)
    hatalar.to_csv(VERI / "etiketler.csv", index=False)
    print(kartlar.bolum.value_counts().to_string())
    print(pd.crosstab(hatalar.hata, hatalar.bolum, margins=True, margins_name="Toplam"))


if __name__ == "__main__":
    hazirla()
