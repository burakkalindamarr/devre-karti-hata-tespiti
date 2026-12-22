"""Yerel web arayüzü. python uygulama.py ile başlatılır."""
from base64 import b64encode
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from threading import Lock

import cv2
import pandas as pd
import uvicorn
from fastapi import FastAPI, Query, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from aday_filtre import ESIK, ORNEKLER, hata_bul_filtreli, model_izi
from arayuz_veri import cift_kontrol, guvenli_oku, liste_oku, rapor_indir
from goruntu_isleme import SONUCLAR, cift_oku, isaretle, kutulari_bul
from on_isleme import referansi_olcekle, yuklemeyi_hazirla
from siniflandir import MODEL, bolgeleri_siniflandir, kisa_devre_kutulari, model_yukle, sonuc_tablosu
from veri_hazirla import HATALAR, etiketleri_oku
from dogrula import eslestir, iou

WEB = Path(__file__).resolve().parent / "web" / "dist"
PERF = SONUCLAR / "performans"
SINIR = 5 * 1024 * 1024
# Uygulamanın ürettiği 4096 × 4096 gri PNG, kaynak JPEG'den büyük olabilir.
FARK_SINIRI = 17 * 1024 * 1024
kilit = Lock()
app = FastAPI(title="PCB Vision", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])


@app.middleware("http")
async def yerel_istek(istek, sonraki):
    if istek.method == "POST":
        kaynak = istek.headers.get("origin")
        if kaynak and kaynak not in (f"http://{istek.headers['host']}", "http://127.0.0.1:5173"):
            return JSONResponse({"detail": "Yükleme yalnızca yerel arayüzden yapılabilir."}, 403)
        boyut = istek.headers.get("content-length", "")
        sinir = FARK_SINIRI if istek.url.path == "/api/deney" else 2 * SINIR
        if not boyut.isdigit() or int(boyut) > sinir + 16384:
            return JSONResponse({"detail": "Yükleme boyut sınırını aşıyor."}, 413)
    yanit = await sonraki(istek)
    if istek.url.path.startswith("/api/"):
        yanit.headers["Cache-Control"] = "no-store"
    return yanit


@lru_cache(maxsize=1)
def ag(surum):
    # Model diskte değişirse bir sonraki analizde yeniden yüklenir.
    return model_yukle()


def png(resim):
    return cv2.imencode(".png", resim)[1].tobytes()


def veri_url(resim):
    return "data:image/png;base64," + b64encode(png(resim)).decode("ascii")


def kart(no):
    try:
        liste = liste_oku()
    except FileNotFoundError:
        raise HTTPException(503, "Önce veri_indir.py ve veri_hazirla.py dosyalarını çalıştırın.")
    secim = liste[liste.no == no]
    if secim.empty:
        raise HTTPException(404, "Bu numaraya ait bir örnek yok.")
    try:
        return cift_oku(secim.iloc[0])
    except ValueError:
        raise HTTPException(503, "Örnek görüntüler okunamadı. Veri klasörünü kontrol edin.")


def incele(no, ref, kontrol, hazirlik=None):
    cift_kontrol(ref, kontrol)
    if not MODEL.is_file():
        raise HTTPException(503, "Model bulunamadı. Önce python model_egit.py komutunu çalıştırın.")
    if not ORNEKLER.is_file():
        raise HTTPException(503, "Önce python aday_filtre.py komutunu çalıştırın.")
    kutular, ara = hata_bul_filtreli(ref, kontrol, hazirlik)
    ayarlar = hazirlik or {}
    if len(kutular) > 250:
        raise ValueError("Çok sayıda bölge bulundu. Kartların hizasını ve ölçeğini kontrol edin.")
    with kilit:
        model = ag(MODEL.stat().st_mtime_ns)
        puanlar = bolgeleri_siniflandir(model, ref, kontrol, kutular, ayarlar.get("ikili"))
    kutular = kisa_devre_kutulari(kutular, puanlar, ref, kontrol, ayarlar)
    tablo = sonuc_tablosu(kutular, puanlar)
    resim = isaretle(kontrol, kutular)
    rapor = rapor_indir(no, tablo, resim, hazirlik)
    bulgular = []
    for s in tablo.itertuples():
        bulgular.append(dict(id=s.Index, tur=s.tur, ad=s.tahmin, puan=s.puan,
                             kutu=[s.x1, s.y1, s.x2, s.y2]))
    eski = kutulari_bul(ara["kapanma"])
    sayilar = dict(eski=len(eski), aday=len(kutulari_bul(ara["birlesik"])), kalan=len(kutular))
    goruntuler = {"referans": ref, "kontrol": kontrol, **ara,
                  "eski": isaretle(kontrol, eski), "sonuc": resim}
    return dict(no=no, genislik=kontrol.shape[1], yukseklik=kontrol.shape[0],
                esik=ayarlar.get("esik", ESIK), pay=ayarlar.get("pay", 13),
                sayilar=sayilar, bulgular=bulgular, rapor=b64encode(rapor).decode("ascii"),
                goruntuler={ad: veri_url(g) for ad, g in goruntuler.items()})


@app.get("/api/bilgi")
def bilgi():
    try:
        liste = liste_oku()[["no", "bolum"]].to_dict("records")
    except FileNotFoundError:
        liste = []
    return dict(kartlar=liste, turler=HATALAR, model=MODEL.is_file() and ORNEKLER.is_file())


@app.get("/api/onizleme/{no}")
def onizleme(no: str):
    _, kontrol = kart(no)
    return Response(png(cv2.resize(kontrol, (152, 152), interpolation=cv2.INTER_AREA)), media_type="image/png")


def karsilastir(bulgular, etiketler):
    kutular = [b["kutu"] for b in bulgular]
    esler = eslestir(kutular, etiketler)
    tahmin = {j: i for i, j in esler.items()}
    return [dict(kutu=e[:4], ad=HATALAR[e[4]], tur=e[4], indeks=tahmin.get(j),
                 oran=iou(kutular[tahmin[j]], e) if j in tahmin else 0)
            for j, e in enumerate(etiketler)]


@app.post("/api/deney")
def deney(fark: UploadFile, esik: int = Query(ESIK, ge=0, le=255),
          ac: int = Query(0, ge=0, le=5), kapa: int = Query(6, ge=0, le=15)):
    try:
        veri = fark.file.read(FARK_SINIRI + 1)
        if len(veri) > FARK_SINIRI:
            raise HTTPException(413, "Fark görüntüsü çok büyük.")
        ham = guvenli_oku(veri)
        cift_kontrol(ham, ham)
    except ValueError as hata:
        raise HTTPException(422, str(hata)) from hata
    ort = cv2.blur(ham, (5, 5))
    maske = cv2.threshold(ort, esik, 255, cv2.THRESH_BINARY)[1]
    for islem, r in [(cv2.MORPH_OPEN, ac), (cv2.MORPH_CLOSE, kapa)]:
        if r:
            cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
            maske = cv2.morphologyEx(maske, islem, cekirdek)
    return dict(maske=veri_url(maske), adet=len(kutulari_bul(maske)),
                histogram=cv2.calcHist([ort], [0], None, [256], [0, 256]).ravel().astype(int).tolist())


@app.get("/api/kart/{no}")
def ornek(no: str):
    try:
        sonuc = incele(no, *kart(no))
        liste = liste_oku()
        etiket = liste.loc[liste.no == no, "etiket"].iloc[0]
        sonuc["gercek"] = karsilastir(sonuc["bulgular"], list(etiketleri_oku(etiket)))
        return sonuc
    except ValueError as hata:
        raise HTTPException(422, str(hata)) from hata


@app.post("/api/yukle")
def yukle(referans: UploadFile, kontrol: UploadFile):
    try:
        veriler = [f.file.read(SINIR + 1) for f in (referans, kontrol)]
        if any(len(v) > SINIR for v in veriler):
            raise HTTPException(413, "Her dosya en fazla 5 MB olabilir.")
        ref, son = [guvenli_oku(v) for v in veriler]
        kimlik = sha256(str((ref.shape, son.shape)).encode())
        kimlik.update(ref)
        kimlik.update(son)
        no = "K-" + kimlik.hexdigest()[:8].upper()
        ilk_boyut = ref.shape
        ref = referansi_olcekle(ref, son)
        hizali, duzeltilmis, bilgi = yuklemeyi_hazirla(ref, son)
        if ilk_boyut != ref.shape:
            bilgi["referans_boyutu"] = ilk_boyut[::-1]
        sonuc = incele(no, hizali, duzeltilmis, bilgi)
        sonuc["hazirlik"] = bilgi
        sonuc["goruntuler"]["ham_fark"] = veri_url(cv2.absdiff(ref, son))
        return sonuc
    except ValueError as hata:
        raise HTTPException(422, str(hata)) from hata


@app.get("/api/performans")
def performans():
    try:
        def tablo(ad):
            return pd.read_csv(PERF / f"{ad}.csv").to_dict("records")

        kartlar = pd.read_csv(PERF / "kartlar.csv", dtype={"kart": str})
        egitim = pd.read_csv(SONUCLAR / "egitim.csv")
        ayni = MODEL.is_file() and ORNEKLER.is_file() and (PERF / "model.sha256").read_text().strip() == model_izi(MODEL)
        return dict(genel=tablo("genel"), turler=tablo("turler"), matris=tablo("matris"),
                    egitim=egitim.to_dict("records"), sayi=int(kartlar.kart.nunique()), ayni=ayni)
    except FileNotFoundError:
        raise HTTPException(503, "Test sonuçları eksik. Önce python performans.py komutunu çalıştırın.")


@app.get("/")
def ana_sayfa():
    return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/assets", StaticFiles(directory=WEB / "assets", check_dir=False), name="assets")


if __name__ == "__main__":
    if not (WEB / "index.html").is_file():
        raise SystemExit("Önce web klasöründe pnpm install ve pnpm build komutlarını çalıştırın.")
    uvicorn.run(app, host="127.0.0.1", port=5055)
