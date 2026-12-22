import React, { useEffect, useState } from 'react'
import { Sekmeler, getir, Uyari, oran } from './ortak'

const turler = ['Doğru', 'Yanlış tür', 'Kaçan', 'Yanlış alarm']
const renk = ['#46e4be', '#ffbd54', '#ce9bff', '#ff746f']
function Kiyas({ data }) {
  const [mod, sec] = useState('ikisi'),
    [aktif, odak] = useState(null)
  const rows = data.gercek.map((g) => {
    const t = data.bulgular[g.indeks]
    return { g, t, k: !t ? 2 : t.tur === g.tur ? 0 : 1 }
  })
  for (const t of data.bulgular) if (!rows.some((r) => r.t === t)) rows.push({ t, k: 3 })
  return (
    <div className="adim-grid">
      <section className="panel icerik">
        <Sekmeler
          ad="Kutular"
          deger={mod}
          sec={sec}
          liste={[
            ['ikisi', 'Birlikte'],
            ['gercek', 'Etiket'],
            ['model', 'Tahmin'],
          ]}
        />
        <div className="deney-resim">
          <img src={data.goruntuler.kontrol} alt="Kontrol kartı" />
          <svg viewBox={`0 0 ${data.genislik} ${data.yukseklik}`}>
            {rows.map(({ g, t, k }, i) => (
              <g key={i} opacity={aktif === null || aktif === i ? 1 : 0.16}>
                {[
                  [g, 'model'],
                  [t, 'gercek'],
                ].map(([s, gizle]) => {
                  if (!s || mod === gizle) return null
                  const [x, y, a, b] = s.kutu
                  return (
                    <rect
                      key={gizle}
                      x={x}
                      y={y}
                      width={a - x}
                      height={b - y}
                      stroke={s === g ? '#fff' : renk[k]}
                      strokeWidth={s === g ? 4 : 3}
                      strokeDasharray={s === g ? '6 4' : undefined}
                      fill={s === g ? 'none' : renk[k] + '35'}
                      onClick={() => odak(aktif === i ? null : i)}
                    />
                  )
                })}
              </g>
            ))}
          </svg>
        </div>
        <p className="kucuk">
          Kesikli beyaz kutular gerçek etiketleri, renkli kutular model tahminlerini gösterir.
        </p>
      </section>
      <section className="panel icerik">
        <h3>Etiket ve tahmin</h3>
        <div className="grid grid-cols-2 my-4 gap-2">
          {turler.map((ad, k) => (
            <span key={ad} style={{ color: renk[k] }}>
              {ad} · {rows.filter((r) => r.k === k).length}
            </span>
          ))}
        </div>
        <p className="kucuk mb-3">
          Eşleşme için en az %50 örtüşme gerekir. Bir satırı seçerek bölgeyi vurgula.
        </p>
        <div className="deney-liste">
          {rows.map(({ g, t, k }, i) => (
            <button key={i} aria-pressed={aktif === i} onClick={() => odak(aktif === i ? null : i)}>
              <span>
                {g?.ad || 'Etiket yok'} → {t?.ad || 'Tahmin yok'}
              </span>
              <small style={{ color: renk[k] }}>
                {turler[k]} {g && t ? '· ' + oran(g.oran, 0) : ''}
              </small>
            </button>
          ))}
        </div>
      </section>
    </div>
  )
}
function Ayarlar({ data }) {
  const ilk = [data.esik, 0, 6]
  const [ayar, ata] = useState(ilk),
    [son, set] = useState(null),
    [hata, bildir] = useState('')
  const [esik, ac, kapa] = ayar
  useEffect(() => {
    let iptal = false
    const zaman = setTimeout(async () => {
      try {
        const body = new FormData()
        body.append('fark', await (await fetch(data.goruntuler.fark)).blob(), 'fark.png')
        const d = await getir('deney?esik=' + esik + '&ac=' + ac + '&kapa=' + kapa, { method: 'POST', body })
        if (!iptal) {
          set({ ...d, ayar })
          bildir('')
        }
      } catch (e) {
        if (!iptal) bildir(e.message)
      }
    }, 140)
    return () => {
      iptal = true
      clearTimeout(zaman)
    }
  }, [ayar, data])
  const h = son?.histogram || []
  const max = Math.log1p(Math.max(1, ...h))
  return (
    <div className="adim-grid">
      <section className="panel icerik">
        <h3>İkili maske</h3>
        {hata && <Uyari>{hata}</Uyari>}
        {son && <img className="deney-resim" src={son.maske} alt="Eşikleme ve morfoloji sonucu" />}
        <p aria-live="polite">{son?.ayar === ayar ? son.adet + ' aday bölge' : 'Hesaplanıyor…'}</p>
      </section>
      <section className="panel icerik">
        <h3>Fark histogramı</h3>
        <svg
          className="w-full my-4 bg-black/25 rounded-lg"
          viewBox="0 0 256 110"
          aria-label="Ortalama fark değerlerine göre piksel sayısı"
        >
          {h.map((n, i) => (
            <rect
              key={i}
              x={i}
              width="1"
              y={108 - (104 * Math.log1p(n)) / max}
              height={(104 * Math.log1p(n)) / max}
              fill={i > esik ? '#48dfbe' : '#687890'}
            >
              <title>
                {i} · {n} piksel
              </title>
            </rect>
          ))}
          <path d={'M' + esik + ' 0v110'} stroke="#fdbc57" />
        </svg>
        <p className="kucuk">
          Yatay eksen 0–255 arası ortalama farkı, dikey eksen logaritmik ölçekte piksel sayısını gösterir.
          Yeşil sütunlar eşiği aşar.
        </p>
        {['Eşik', 'Açılma', 'Kapanma'].map((ad, i) => (
          <label key={ad} className="block mt-6">
            <span className="flex justify-between">
              {ad}
              <b className="mono">
                {i ? (ayar[i] ? 2 * ayar[i] + 1 + ' × ' + (2 * ayar[i] + 1) : 'Kapalı') : esik}
              </b>
            </span>
            <input
              className="w-full mt-2"
              type="range"
              min="0"
              max={[255, 5, 15][i]}
              value={ayar[i]}
              onChange={(e) => ata(ayar.map((v, j) => (i === j ? Number(e.target.value) : v)))}
            />
          </label>
        ))}
        <button className="btn w-full my-5" onClick={() => ata(ilk)}>
          Varsayılana dön
        </button>
        <p className="kucuk">
          Ayarlar yalnızca bu önizlemeyi etkiler. Aday sayısı filtre ve CNN öncesine aittir.
        </p>
      </section>
    </div>
  )
}
export default function Deney({ data }) {
  const [tab, sec] = useState(data.gercek ? 'kiyas' : 'ayar')
  return (
    <div className="sayfa">
      <div>
        <Sekmeler
          ad="Deney türü"
          deger={tab}
          sec={sec}
          liste={[
            ['kiyas', 'Etiket karşılaştırması'],
            ['ayar', 'Histogram ve ayarlar'],
          ]}
        />
      </div>
      {tab === 'ayar' ? (
        <Ayarlar data={data} />
      ) : data.gercek ? (
        <Kiyas data={data} />
      ) : (
        <Uyari>Yüklenen görüntülerde gerçek etiket yok. Kart numarasından bir DeepPCB örneği seç.</Uyari>
      )}
    </div>
  )
}
