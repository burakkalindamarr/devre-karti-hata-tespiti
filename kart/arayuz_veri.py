"""Kart yükleme, örnek listeleme ve çevrimdışı rapor oluşturma."""

from base64 import b64encode
from html import escape
from io import BytesIO

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps

from egitim.veri_indir import VERI


def guvenli_oku(icerik: bytes):
    """PNG veya JPEG dosyasını boyut kontrolünden sonra gri seviyeye çevir."""
    if not icerik:
        raise ValueError("Dosya boş. Bir PNG veya JPEG seçin.")
    bicimler = ("PNG", "JPEG")
    try:
        with Image.open(BytesIO(icerik), formats=bicimler) as resim:
            if max(resim.size) > 4096:
                raise ValueError("Görüntünün her kenarı en fazla 4096 piksel olabilir.")
            resim.verify()

        # verify sonrasında dosyanın baştan açılması gerekir.
        with Image.open(BytesIO(icerik), formats=bicimler) as resim:
            resim = ImageOps.exif_transpose(resim)
            if "A" in resim.getbands() or "transparency" in resim.info:
                on = resim.convert("RGBA")
                beyaz = Image.new("RGBA", resim.size, "white")
                resim = Image.alpha_composite(beyaz, on)
            if resim.mode == "I;16":
                return (np.asarray(resim) // 257).astype(np.uint8)
            return np.array(resim.convert("L"))
    except (OSError, SyntaxError, Image.DecompressionBombError, OverflowError) as hata:
        raise ValueError("Görüntü okunamadı. Geçerli bir PNG veya JPEG seçin.") from hata


def cift_kontrol(ref, kontrol):
    for resim in (ref, kontrol):
        if not isinstance(resim, np.ndarray) or resim.ndim != 2 or resim.dtype != np.uint8:
            raise ValueError("İki görüntü de 8 bit gri seviyede olmalı.")
    if ref.shape != kontrol.shape:
        raise ValueError("Referans ve kontrol kartının boyutları aynı olmalı.")
    if min(ref.shape) < 64 or max(ref.shape) > 4096:
        raise ValueError("Görüntünün her kenarı 64 ile 4096 piksel arasında olmalı.")


def liste_oku():
    """Test kümesinden örnek göstermeden kart numaralarındaki sıfırları koru."""
    listeler = [
        pd.read_csv(VERI / f"{bolum}.csv", dtype={"no": str})
        for bolum in ("egitim", "dogrulama")
    ]
    return pd.concat(listeler, ignore_index=True)


_STIL = """
* { box-sizing: border-box; }
body { margin: 0; color: #17344b; background: #edf2f4; font: 15px/1.5 system-ui, sans-serif; }
main { margin: 24px auto; max-width: 1000px; padding: 4%; background: white; }
header { border-top: 5px solid #00776e; padding-top: 16px; }
h1 { margin: 0 0 4px; font-size: 1.85em; line-height: 1.2; }
p { margin: 0; color: #455e71; overflow-wrap: anywhere; }
section { display: grid; grid-template-columns: 1.3fr 1fr; gap: 5%; margin: 24px 0; align-items: center; }
img { display: block; width: 100%; border: 1px solid #d1dde3; }
h2 { margin: 0 0 12px; font-size: 1.1em; }
strong { color: #006e65; font-size: 1.5em; }
ul { padding: 0; margin: 0 0 14px; list-style: none; }
li { display: flex; justify-content: space-between; padding: 5px 0; border-bottom: 1px solid #dae5ea; }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
caption { text-align: left; font-weight: bold; font-size: 1.1em; margin-bottom: 8px; }
th, td { padding: 8px 6px; border-bottom: 1px solid #d1dde3; text-align: right; }
th { background: #eef5f6; }
th:nth-child(2), td:nth-child(2) { text-align: left; overflow-wrap: anywhere; }
footer { margin-top: 20px; font-size: 0.9em; color: #455e71; }
@media screen and (max-width: 620px) {
  section { display: block; }
  img { margin-bottom: 16px; }
  table { font-size: 12px; }
  td, th { padding: 6px 2px; }
}
@page { size: A4; margin: 14mm; }
@media print {
  body { background: white; font-size: 10pt; }
  main { padding: 0; margin: 0; }
  section { margin: 5mm 0; }
  th, td { padding: 3px 4px; }
  section, tr, footer { break-inside: avoid; }
  caption { break-after: avoid; }
}
"""


def rapor_indir(numara, tablo, isaretli, hazirlik=None):
    """İşaretli BGR kartı ve tahminleri tek bir yazdırılabilir HTML dosyasında birleştir."""
    basarili, png = cv2.imencode(".png", isaretli)
    if not basarili:
        raise ValueError("Kart görüntüsü rapora eklenemedi.")
    resim = b64encode(png).decode("ascii")
    kart = escape(str(numara))
    hazirlik_notu = ""
    if hazirlik:
        x, y, a, b = hazirlik["alan"]
        ton = "uygulandı" if hazirlik["referans_ton"] or hazirlik["kontrol_ton"] else "gerekmedi"
        alan = f"({x}, {y}) – ({a}, {b})"
        donus = ""
        if hazirlik.get("aci"):
            aci = hazirlik["aci"]
            yon = "saat yönünde" if aci < 0 else "saat yönünün tersine"
            derece = f"{abs(aci):g}".replace(".", ",")
            donus = f"Referans {yon} {derece}° döndürüldü. "
            alan = f"%{100 * hazirlik['kapsama']:.1f}".replace(".", ",")
        hazirlik_notu = (
            f"<p>{donus}Referans kaydırması · X {hazirlik['dx']:+d} px, Y {hazirlik['dy']:+d} px. "
            f"Kontrast düzeltmesi · {ton}. İncelenen alan · {alan}. "
            "Örtüşmeyen kenarlar değerlendirilmedi.</p>"
        )
        if hazirlik.get("referans_boyutu"):
            w, h = hazirlik["referans_boyutu"]
            hazirlik_notu += f"<p>Referans {w} × {h} pikselden kontrol görüntüsünün boyutuna ölçeklendi.</p>"
    dagilim = "".join(
        f"<li><span>{escape(str(ad))}</span><b>{adet}</b></li>"
        for ad, adet in tablo["tahmin"].value_counts().items()
    )
    satirlar = []
    for s in tablo.itertuples():
        puan = "&gt; %99,9" if s.puan > 0.999 else f"%{100 * s.puan:.1f}".replace(".", ",")
        satirlar.append(
            f"<tr><td>{escape(str(s.Index))}</td><td>{escape(str(s.tahmin))}</td>"
            f"<td>{puan}</td><td>{int(s.x1)}</td><td>{int(s.y1)}</td>"
            f"<td>{int(s.x2)}</td><td>{int(s.y2)}</td></tr>"
        )
    if tablo.empty:
        satirlar.append('<tr><td colspan="7">Şüpheli bölge bulunmadı.</td></tr>')

    return f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kart analiz raporu · {kart}</title><style>{_STIL}</style></head>
<body><main>
<header><h1>Devre kartı analiz raporu</h1><p>Kart · {kart}</p>{hazirlik_notu}</header>
<section><img src="data:image/png;base64,{resim}" alt="Numaralı bölgelerle kontrol kartı">
<div><h2><strong>{len(tablo)}</strong> şüpheli bölge</h2>
<ul>{dagilim}</ul>
<p>Görüntüdeki numaralar tablonun ilk sütunuyla eşleşir.</p></div></section>
<table><caption>Bölge tahminleri</caption>
<thead><tr><th>No</th><th>Hata türü</th><th>Puan</th>
<th>x1</th><th>y1</th><th>x2</th><th>y2</th></tr></thead>
<tbody>{''.join(satirlar)}</tbody></table>
<footer>Koordinatlar piksel cinsindendir. Sağ ve alt sınır kutuya dahil değildir.
Model her şüpheli bölge için altı türden birini seçer. Puan, seçilen türün softmax değeridir.
Yüksek puan, bölgede hata olduğunu garanti etmez.</footer>
</main></body></html>""".encode("utf-8")
