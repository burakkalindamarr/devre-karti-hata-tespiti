"""Kayıtlı modeli ve görüntü işleme adımlarını DeepPCB test kümesinde ölç."""

from kart.aday_filtre import suz, model_izi

import numpy as np
import pandas as pd

from kart.eslestirme import eslestir, iou
from kart.goruntu_isleme import SONUCLAR, cift_oku, hata_bul, kutulari_bul
from kart.siniflandir import MODEL, bolge_hazirla, model_yukle, bolgeleri_siniflandir
from egitim.veri_hazirla import HATALAR, KOK, VERI, etiketleri_oku

KLASOR = SONUCLAR / "performans"
YONTEMLER = ["Eşikleme", "Açılma sonrası", "Kapanma sonrası", "Hassas adaylar", "Filtre sonrası", "Konum ve tür"]


def kart_listesi():
    kartlar = pd.read_csv(VERI / "test.csv", dtype={"no": str})
    resmi = set()
    for satir in (KOK / "test.txt").read_text(encoding="utf-8").splitlines():
        yol, etiket = satir.split()
        ad = yol.removesuffix(".jpg")
        resmi.add((ad.split("/")[-1], ad + "_temp.jpg", ad + "_test.jpg", etiket))
    kayitlar = set(zip(kartlar.no, kartlar.referans, kartlar.kontrol, kartlar.etiket))
    if len(kartlar) != 500 or kayitlar != resmi or not kartlar.no.is_unique:
        raise ValueError("Test listesi DeepPCB'nin 500 kartıyla uyuşmuyor.")
    for bolum in ["egitim", "dogrulama"]:
        diger = pd.read_csv(VERI / f"{bolum}.csv", dtype={"no": str})
        if set(kartlar.no) & set(diger.no):
            raise ValueError(f"Testte {bolum} kartı bulundu.")
    return kartlar


def bolgeleri_kaydet(no, kutular, puanlar, etiketler, hazir):
    """Her tahmin bir satırdır. Eşleşmeyen etiketleri sona ekle. 0, eş yok demek."""
    esler = eslestir(kutular, etiketler)
    for i, kutu in enumerate(kutular):
        j = esler.get(i)
        tur = int(puanlar[i].argmax()) + 1
        gercek = etiketler[j][4] if j is not None else 0
        yield {
            "kart": no, "kutu": i + 1, "etiket": j + 1 if gercek else 0,
            "gercek": gercek, "tahmin": tur, "hazir_kutu": int(hazir[j]) if gercek else 0,
            "iou": iou(kutu, etiketler[j]) if gercek else 0,
            "puan": float(puanlar[i].max()),
            "durum": "doğru" if tur == gercek else ("yanlış tür" if gercek else "yanlış alarm"),
        }
    for j, etiket in enumerate(etiketler):
        if j not in esler.values():
            yield {
                "kart": no, "kutu": 0, "etiket": j + 1, "gercek": etiket[4],
                "tahmin": 0, "hazir_kutu": int(hazir[j]), "iou": 0,
                "puan": None, "durum": "kaçan",
            }


def test_et():
    kartlar = kart_listesi()
    model = model_yukle()
    ayrinti, adimlar = [], []
    for kart in kartlar.itertuples():
        ref, kontrol = cift_oku(kart)
        # Önce hiçbir etiket kullanmadan sistemin gerçek tahminini al.
        _, maskeler = hata_bul(ref, kontrol)
        kutular = suz(ref, kontrol, maskeler)
        puanlar = bolgeleri_siniflandir(model, ref, kontrol, kutular)
        etiketler = list(etiketleri_oku(kart.etiket))

        # Hazır kutular yalnızca CNN'i tek başına ölçmek için kullanılır.
        parcalar = [bolge_hazirla(ref, kontrol, e[:4]) for e in etiketler]
        hazir = model(np.stack(parcalar), training=False).numpy().argmax(axis=1) + 1
        satirlar = list(bolgeleri_kaydet(kart.no, kutular, puanlar, etiketler, hazir))
        ayrinti.extend(satirlar)
        for ad, anahtar in zip(YONTEMLER[:4], ["esik", "acilma", "kapanma", "birlesik"]):
            aday = kutulari_bul(maskeler[anahtar])
            bulunan = len(eslestir(aday, etiketler))
            adimlar.append((kart.no, ad, len(etiketler), len(aday), bulunan))
        eslesen = sum(s["durum"] in ("doğru", "yanlış tür") for s in satirlar)
        tam = sum(s["durum"] == "doğru" for s in satirlar)
        adimlar.append((kart.no, YONTEMLER[4], len(etiketler), len(kutular), eslesen))
        adimlar.append((kart.no, YONTEMLER[5], len(etiketler), len(kutular), tam))

    KLASOR.mkdir(exist_ok=True, parents=True)
    sonuc = pd.DataFrame(ayrinti)
    adimlar = pd.DataFrame(adimlar, columns=["kart", "yontem", "etiket", "tahmin", "dogru"])
    sonuc.to_csv(KLASOR / "bolgeler.csv", index=False)
    adimlar.to_csv(KLASOR / "kartlar.csv", index=False)
    (KLASOR / "model.sha256").write_text(model_izi(MODEL) + "\n")
    return sonuc, adimlar


def olcumler(tablo):
    """Yanlış tür, tahmin edilen tür için FP ve gerçek tür için FN olur."""
    t = tablo.copy()
    t["FP"] = t.tahmin - t.dogru
    t["FN"] = t.etiket - t.dogru
    t["kesinlik"] = t.dogru / t.tahmin.clip(lower=1)
    t["duyarlilik"] = t.dogru / t.etiket.clip(lower=1)
    t["F1"] = 2 * t.dogru / (t.etiket + t.tahmin).clip(lower=1)
    return t


def tur_ozeti(sonuc):
    satirlar = []
    for kod, ad in HATALAR.items():
        etiket = sonuc.gercek == kod
        tahmin = sonuc.tahmin == kod
        satirlar.append((ad, etiket.sum(), tahmin.sum(), (etiket & tahmin).sum()))
    tablo = pd.DataFrame(satirlar, columns=["tur", "etiket", "tahmin", "dogru"])
    return olcumler(tablo.set_index("tur"))


def matris(gercek, tahmin):
    # Son satır yanlış alarmlar, son sütun kaçan hatalar.
    sira = list(HATALAR) + [0]
    tablo = pd.crosstab(gercek, tahmin).reindex(index=sira, columns=sira, fill_value=0)
    return tablo.rename(index={**HATALAR, 0: "Yanlış alarm"}, columns={**HATALAR, 0: "Kaçan"})


def ozetle(sonuc, adimlar):
    genel = olcumler(adimlar.groupby("yontem", sort=False)[["etiket", "tahmin", "dogru"]].sum())
    turler = tur_ozeti(sonuc)
    karisiklik = matris(sonuc.gercek, sonuc.tahmin)
    genel.to_csv(KLASOR / "genel.csv")
    turler.to_csv(KLASOR / "turler.csv")
    karisiklik.to_csv(KLASOR / "matris.csv")
    print(genel.round(4).to_string())
    print(turler.round(4).to_string())
    print(karisiklik.to_string())
    print(sonuc.durum.value_counts())
    etiketli = sonuc[sonuc.gercek > 0]
    hazir = matris(etiketli.gercek, etiketli.hazir_kutu).iloc[:-1, :-1]
    hazir.to_csv(KLASOR / "cnn_matrisi.csv")
    print("Hazır kutuda doğru tür:", (etiketli.gercek == etiketli.hazir_kutu).sum())
    print("Altı türün F1 ortalaması:", round(turler.F1.mean(), 4))
    print("Eksiksiz ve hatasız kart:", (sonuc.durum == "doğru").groupby(sonuc.kart).all().sum())
    return genel, turler, karisiklik


if __name__ == "__main__":
    ozetle(*test_et())
