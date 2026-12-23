"""DeepPCB arşivinden yalnızca görüntüleri, etiketleri ve listeleri al."""

from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

VERI = Path(__file__).resolve().parents[1] / "veri"
SURUM = "08e98c4db5922613fb97176eb3d6497d48260cb1"
ADRES = f"https://codeload.github.com/tangsanli5201/DeepPCB/zip/{SURUM}"


def indir():
    VERI.mkdir(exist_ok=True)
    arsiv = VERI / "DeepPCB.zip"
    hedef = VERI / "PCBData"
    if hedef.exists():
        print("PCBData klasörü zaten var. Mevcut dosyalar korundu.")
        return

    with TemporaryDirectory(dir=VERI) as gecici:
        klasor = Path(gecici)
        if not arsiv.exists():
            print("DeepPCB indiriliyor...")
            kopya = klasor / arsiv.name
            with urlopen(ADRES, timeout=90) as kaynak, kopya.open("wb") as dosya:
                copyfileobj(kaynak, dosya)
            kopya.rename(arsiv)

        kok = f"DeepPCB-{SURUM}/PCBData/"
        with ZipFile(arsiv) as zip_dosyasi:
            for ad in zip_dosyasi.namelist():
                if ad.startswith(kok) and ad.endswith((".jpg", ".txt")):
                    zip_dosyasi.extract(ad, klasor)
        (klasor / kok).rename(hedef)
    print("Görüntüler ve etiketler veri/PCBData klasörüne çıkarıldı.")


if __name__ == "__main__":
    indir()
