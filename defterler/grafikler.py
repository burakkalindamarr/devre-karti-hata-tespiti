"""performans.py çıktılarından test ve eğitim grafiklerini oluştur."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from testler.performans import KLASOR, SONUCLAR, kart_listesi
from kart.aday_filtre import hata_bul_filtreli
from kart.goruntu_isleme import cift_oku
from egitim.veri_hazirla import etiketleri_oku

LACIVERT = "#143451"
YESIL = "#00786F"
KIREMIT = "#B84522"
GRI = "#52697B"
CIZGI = "#E1E9ED"


def yuzde(x):
    return f"%{100 * x:.2f}".replace(".", ",")


def baslik(fig, baslik, aciklama):
    fig.text(0.05, 0.925, baslik, fontsize=20, weight="bold", color=LACIVERT)
    fig.text(0.05, 0.868, aciklama, fontsize=11.5, color=GRI)


def ozet_grafigi():
    genel = pd.read_csv(KLASOR / "genel.csv", index_col=0)
    turler = pd.read_csv(KLASOR / "turler.csv", index_col=0).sort_values("F1", ascending=False)
    son = genel.loc["Konum ve tür"]
    fig = plt.figure(figsize=(12, 7))
    baslik(fig, "Devre kartı hataları  /  Test sonuçları",
           "DeepPCB   •   500 kart çifti   •   Hem kutu konumu (IoU ≥ 0,50) hem hata türü doğru olmalı.")
    for x, ad, deger in [(0.05, "F1", yuzde(son.F1)), (0.27, "Kesinlik", yuzde(son.kesinlik)),
                         (0.49, "Duyarlılık", yuzde(son.duyarlilik)),
                         (0.71, "Doğru / gerçek hata", f"{int(son.dogru)} / {int(son.etiket)}")]:
        fig.text(x, 0.78, ad, fontsize=11, color=GRI)
        fig.text(x, 0.712, deger, fontsize=22, weight="bold", color=LACIVERT)

    ax = fig.add_axes([0.05, 0.14, 0.9, 0.51])
    ax.set(xlim=(0, 1), ylim=(6.55, -0.7))
    ax.axis("off")
    for x, ad in [(0, "Hata türü"), (0.22, "F1 skoru"), (0.77, "Gerçek"), (0.88, "Bulunan*")]:
        ax.text(x, -0.15, ad, color=GRI, weight="bold", size=11)
    ax.axhline(0.15, color=CIZGI)
    for i, (tur, s) in enumerate(turler.iterrows(), 0):
        y = i + 0.75
        renk = KIREMIT if i == 5 else YESIL
        ax.text(0, y, tur, va="center", color=LACIVERT, size=12)
        ax.barh(y, 0.37, left=0.22, height=0.35, color=CIZGI)
        ax.barh(y, s.F1 * 0.37, left=0.22, height=0.35, color=renk)
        for x, deger in [(0.62, yuzde(s.F1)), (0.79, int(s.etiket)), (0.91, int(s.dogru))]:
            ax.text(x, y, deger, va="center", color=renk if x == 0.62 else LACIVERT,
                    weight="bold" if x == 0.62 else "normal", size=12)
    fig.text(0.05, 0.091, "* Doğru konum ve türle bulunan bölgeler. Çubuklar 0 ile 100 arasındaki F1 yüzdesini gösterir.",
             color=GRI, size=10.5)
    alarm = int(genel.loc["Filtre sonrası", "FP"])
    kacan = int(genel.loc["Filtre sonrası", "FN"])
    fig.text(0.05, 0.043, f"{alarm} yanlış alarm     /     {kacan} kaçan bölge     /     {int(son.FN)-kacan} yanlış tür",
             color=LACIVERT, size=11.5, weight="bold")
    return fig


def matris_grafigi():
    mat = pd.read_csv(KLASOR / "matris.csv", index_col=0)
    fig = plt.figure(figsize=(11, 7))
    baslik(fig, "Hangi hatalar karıştı?", "Satırlar gerçek türü, sütunlar sistemin tahminini gösterir. Hücrelerde bölge sayısı var.")
    ax = fig.add_axes([0.21, 0.12, 0.74, 0.62])
    ax.set(xlim=(-0.5, 6.5), ylim=(6.5, -0.5))
    ax.set_xticks(range(7), [x.replace(" ", "\n") for x in mat.columns])
    ax.set_yticks(range(7), mat.index)
    ax.tick_params(top=False, labeltop=True, left=False, bottom=False, labelbottom=False,
                   labelsize=11, pad=8, colors=LACIVERT)
    ax.spines[:].set_visible(False)
    for (i, j), sayi in np.ndenumerate(mat.to_numpy()):
        if i == j == 6:
            continue
        if i == j:
            zemin, yazi = YESIL, "white"
        elif i == 6 or j == 6:
            zemin, yazi = "#FFE6DC", "#913016"
        elif sayi:
            zemin, yazi = "#D4E5F2", LACIVERT
        else:
            zemin, yazi = "#F4F7FA", "#748798"
        ax.add_patch(plt.Rectangle((j-0.49, i-0.48), 0.98, 0.96, color=zemin))
        ax.text(j, i, str(sayi), color=yazi, va="center", ha="center", fontsize=12,
                weight="bold" if sayi else "normal")
    fig.text(0.05, 0.042, "Yeşil hücreler doğru tahminleri, açık mavi hücreler türü yanlış tahmin edilen bölgeleri gösterir.",
             color=GRI, size=10.5)
    return fig


def egitim_grafigi():
    gecmis = pd.read_csv(SONUCLAR / "egitim.csv")
    tur = gecmis.epoch + 1
    secilen = int(tur[gecmis.val_loss.idxmin()])
    fig, eksenler = plt.subplots(1, 2, figsize=(12, 5.8))
    fig.subplots_adjust(left=0.09, right=0.96, top=0.69, bottom=0.15, wspace=0.25)
    baslik(fig, "CNN eğitimi", f"Doğrulama kaybı en düşük model {secilen}. turda kaydedildi. Kesikli çizgi bu turu gösterir.")
    for ax, sutun, ad in zip(eksenler, ["accuracy", "loss"], ["Doğruluk", "Kayıp"]):
        ax.set_title(ad, loc="left", color=LACIVERT, weight="bold", pad=13)
        ax.axvline(secilen, color=GRI, lw=1, ls="--")
        ax.plot(tur, gecmis[sutun], color=LACIVERT, lw=2.5, label="Eğitim")
        ax.plot(tur, gecmis["val_" + sutun], color=YESIL, lw=2.5, label="Doğrulama")
        ax.set_xlabel("Eğitim turu", color=GRI, labelpad=8)
        ax.set_xticks(sorted({1, *range(5, len(tur)+1, 5), len(tur)}))
        ax.spines[:].set_visible(False)
        ax.grid(axis="y", color=CIZGI)
        ax.tick_params(length=0, colors=GRI)
    eksenler[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"%{100*v:.1f}".replace(".", ",")))
    eksenler[1].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.2f}".replace(".", ",")))
    eksenler[1].legend(frameon=False, loc="upper right", labelcolor=LACIVERT)
    return fig


def dagilim_grafigi():
    t = pd.read_csv(KLASOR / "turler.csv", index_col=0).sort_values("etiket")
    m = pd.read_csv(KLASOR / "matris.csv", index_col=0)
    kacan = m.loc[t.index, "Kaçan"]
    yanlis = t.etiket - t.dogru - kacan
    fig, (sol, sag) = plt.subplots(1, 2, figsize=(12, 6), sharey=True)
    fig.subplots_adjust(left=0.18, right=0.96, top=0.71, bottom=0.14, wspace=0.15)
    baslik(fig, "Gerçek hata sayıları ve kaçan bölgeler",
           "Solda her türde etiketlenen toplam hata, sağda o hataların neden doğru bulunamadığı görülüyor.")
    for ax, ad in [(sol, "Etiket sayısı"), (sag, "Kaçan bölge ve yanlış tür sayısı")]:
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, labelcolor=LACIVERT, labelsize=11)
        ax.set_xticks([])
        ax.set_title(ad, loc="left", color=LACIVERT, weight="bold", pad=10)
    sol.bar_label(sol.barh(t.index, t.etiket, height=0.48, color=LACIVERT), padding=6)
    sol.set_xlim(0, t.etiket.max()*1.16)
    sag.barh(t.index, kacan, height=0.48, color=KIREMIT, label="Konum eşleşmedi")
    sag.barh(t.index, yanlis, left=kacan, height=0.48, color="#EDA73D", label="Tür yanlış")
    for i, (a, b) in enumerate(zip(kacan, yanlis)):
        sag.text(a+b+3, i, f"{a} + {b}", va="center", color=LACIVERT, size=11)
    sag.set_xlim(0, max(t.etiket-t.dogru)*1.30)
    sag.legend(ncol=2, loc="upper left", bbox_to_anchor=(0, 0), frameon=False)
    return fig


def ornekler():
    """En çok yanlış alarm çıkan ve en çok hata kaçan kartları yerelde karşılaştır."""
    d = pd.read_csv(KLASOR / "bolgeler.csv", dtype={"kart": str})
    sayi = pd.crosstab(d.kart, d.durum)
    kartlar = kart_listesi().set_index("no")
    fig, axs = plt.subplots(2, 3, figsize=(13, 9.6))
    fig.subplots_adjust(left=0.03, right=0.97, top=0.86, bottom=0.025, hspace=0.25, wspace=0.03)
    fig.set_facecolor("#F0F4F7")
    fig.text(0.05, 0.95, "İki zor örnek", weight="bold", size=20, color=LACIVERT)
    for x, ad, renk in [(0.05, "Doğru", YESIL), (0.18, "Yanlış alarm", KIREMIT),
                        (0.38, "Kaçan", "#7B38CA"), (0.51, "Tür yanlış", "#9E6A00")]:
        fig.text(x, 0.904, ad, color=renk, size=12, weight="bold")
    for eksen, durum in zip(axs, ["yanlış alarm", "kaçan"]):
        no = sayi[durum].idxmax()
        kart = kartlar.loc[no]
        ref, kontrol = cift_oku(kart)
        adaylar, adimlar = hata_bul_filtreli(ref, kontrol)
        etiketler = list(etiketleri_oku(kart.etiket))
        for ax, goruntu, ad in zip(eksen, [ref, adimlar["fark"], kontrol],
                                  [f"{no}  /  Sağlam kart", "Mutlak fark", "Kontrol kartı"]):
            ax.imshow(goruntu, cmap="gray", vmin=0, vmax=255)
            ax.set_title(ad, color=LACIVERT, size=12, weight="bold", loc="left")
            ax.axis("off")
        renkler = {"doğru": YESIL, "yanlış alarm": KIREMIT, "kaçan": "#7B38CA", "yanlış tür": "#9E6A00"}
        for s in d[d.kart == no].itertuples():
            kutu = adaylar[s.kutu-1] if s.kutu else etiketler[s.etiket-1]
            x, y, x2, y2 = kutu[:4]
            eksen[2].add_patch(plt.Rectangle((x, y), x2-x, y2-y, fill=False,
                                             color=renkler[s.durum], lw=1.8))
    return fig


if __name__ == "__main__":
    for ad, ciz in [("test_ozeti", ozet_grafigi), ("karisiklik_matrisi", matris_grafigi),
                    ("egitim", egitim_grafigi), ("dagilim", dagilim_grafigi),
                    ("ornekler", ornekler)]:
        fig = ciz()
        fig.savefig(KLASOR / f"{ad}.png", dpi=160)
        plt.close(fig)
