import React, { useState, useEffect, useRef } from 'react'
import {
  Maximize,
  Minimize,
  Minus,
  Plus,
  ScanLine,
  Scan,
  Palette,
  ChevronRight,
  ArrowLeft,
  Focus,
  CircleHelp,
  X,
  ChevronLeft,
  ZoomIn,
} from 'lucide-react'
import { renk, turler, puan, iki, Sekmeler } from './ortak'

const modlar = [
  ['tespit', 'Tespitler', ScanLine],
  ['kontrol', 'Kontrol'],
  ['referans', 'Referans'],
  ['fark', 'Fark'],
]
function Kesit({ src, kutu, data: { genislik, yukseklik } }) {
  const [x, y, a, b] = kutu
  const boy = Math.min(genislik, yukseklik, Math.max(a - x, b - y) * 1.7)
  const sol = Math.min(genislik - boy, Math.max(0, (x + a - boy) / 2))
  const ust = Math.min(yukseklik - boy, Math.max(0, (y + b - boy) / 2))
  return (
    <div className="kesit">
      <img
        alt=""
        src={src}
        style={{ width: (genislik * 100) / boy + '%', left: (-sol * 100) / boy + '%', top: (-ust * 100) / boy + '%' }}
      />
    </div>
  )
}

function Inceleme({ data, bulgu, sec, filtre, renkli, renklendir, odak }) {
  const [mod, modSec] = useState('tespit')
  const [zoom, buyut] = useState(1)
  const [konum, kaydir] = useState([0, 0])
  const [tam, tamYap] = useState(false)
  const bas = useRef(),
    alan = useRef(),
    tahta = useRef()
  const { genislik, yukseklik, goruntuler: g } = data
  const kaynak = mod === 'tespit' ? 'kontrol' : mod
  const src = (renkli && data.renkler[kaynak]) || g[kaynak]
  const sifirla = () => {
    buyut(1)
    kaydir([0, 0])
  }
  const degistir = (z) => {
    const yeni = Math.max(1, Math.min(5, z))
    buyut(yeni)
    kaydir(([a, b]) => (yeni === 1 ? [0, 0] : [(a * yeni) / zoom, (b * yeni) / zoom]))
  }
  useEffect(() => {
    if (!bulgu) {
      sifirla()
      return
    }
    modSec('tespit')
    const [x, y, a, b] = bulgu.kutu
    const pay = Math.max((a - x) / genislik, (b - y) / yukseklik)
    const olcek = Math.max(1, Math.min(5, 0.56 / pay))
    kaydir([(0.5 - (x + a) / (2 * genislik)) * olcek, (0.5 - (y + b) / (2 * yukseklik)) * olcek])
    buyut(olcek)
  }, [bulgu, odak, genislik, yukseklik])
  useEffect(() => {
    const fn = (e) => {
      if (e.key === 'Escape' && !document.querySelector('dialog[open]')) {
        if (tam) tamYap(false)
        else sec(null)
      }
    }
    window.addEventListener('keydown', fn)
    document.body.classList.toggle('kilitli', tam)
    return () => {
      window.removeEventListener('keydown', fn)
      document.body.classList.remove('kilitli')
    }
  }, [tam])
  useEffect(() => {
    const el = alan.current
    const fn = (e) => {
      if (!e.ctrlKey && !e.metaKey) return
      e.preventDefault()
      degistir(zoom + (e.deltaY < 0 ? 0.25 : -0.25))
    }
    el.addEventListener('wheel', fn, { passive: false })
    return () => el.removeEventListener('wheel', fn)
  }, [zoom])
  const basla = (e) => {
    if (zoom <= 1 || e.target.closest('button')) return
    bas.current = [e.clientX, e.clientY, ...konum]
    alan.current.setPointerCapture(e.pointerId)
    alan.current.classList.add('surukle')
  }
  const tasi = (e) => {
    if (!bas.current) return
    const [x, y, a, b] = bas.current
    const sinir = (n) => Math.min(zoom / 2, Math.max(-zoom / 2, n))
    const { offsetWidth: w, offsetHeight: h } = tahta.current
    kaydir([sinir(a + (e.clientX - x) / w), sinir(b + (e.clientY - y) / h)])
  }
  const bitir = () => {
    bas.current = null
    alan.current.classList.remove('surukle')
  }
  return (
    <section className={'panel viewer ' + (tam ? 'tam' : '')}>
      <div className="viewer-tools">
        <Sekmeler liste={modlar} deger={mod} sec={modSec} ad="Kart görünümü" />
        <div className="flex items-center gap-1.5">
          <button
            className="icon"
            aria-pressed={renkli}
            disabled={mod === 'fark'}
            title={renkli ? 'Analizdeki gri görüntüyü göster' : 'Renkli önizleme'}
            onClick={() => renklendir(!renkli)}
          >
            <Palette />
          </button>
          <span className="vline" />
          <button className="icon" title={tam ? 'Küçült' : 'Tam ekran'} onClick={() => tamYap(!tam)}>
            {tam ? <Minimize /> : <Maximize />}
          </button>
        </div>
      </div>
      <div
        className="stage"
        ref={alan}
        style={{ cursor: zoom > 1 ? 'grab' : 'default', touchAction: zoom > 1 ? 'none' : 'pan-y' }}
        onPointerDown={basla}
        onPointerMove={tasi}
        onPointerUp={bitir}
        onPointerCancel={bitir}
        onDoubleClick={(e) => {
          if (!e.target.closest('button')) zoom > 1 ? sifirla() : degistir(2)
        }}
      >
        <div
          className="tahta"
          ref={tahta}
          style={{
            '--oran': genislik / yukseklik,
            transform: 'translate(' + konum[0] * 100 + '%,' + konum[1] * 100 + '%) scale(' + zoom + ')',
          }}
        >
          <img src={src} draggable="false" alt={modlar.find((m) => m[0] === mod)[1] + ' görüntüsü'} />
          {['tl', 'tr', 'bl', 'br'].map((v) => (
            <i key={v} className={'kose ' + v} />
          ))}
          {mod === 'tespit' &&
            data.bulgular
              .filter((s) => !filtre || s.tur === filtre)
              .map((s) => {
                const [x, y, a, b] = s.kutu
                return (
                  <button
                    key={s.id}
                    title={s.id + '. ' + s.ad}
                    className={'kutu ' + (bulgu && s !== bulgu ? 'silik' : '')}
                    style={{
                      '--renk': renk[s.tur],
                      left: (x * 100) / genislik + '%',
                      top: (y * 100) / yukseklik + '%',
                      width: ((a - x) * 100) / genislik + '%',
                      height: ((b - y) * 100) / yukseklik + '%',
                      borderWidth: 2 / zoom,
                    }}
                    aria-label={s.id + '. ' + s.ad}
                    onClick={() => sec(bulgu === s ? null : s)}
                  >
                    <b style={{ transform: 'scale(' + 1 / zoom + ')' }} className={y < 36 ? 'alt' : ''}>
                      {s.id}
                    </b>
                  </button>
                )
              })}
        </div>
      </div>
      <div className="viewer-status flex items-center justify-between gap-3">
        <span>
          <Scan size={15} />
          {genislik} × {yukseklik} px
        </span>
        <div className="zoom">
          <button title="Uzaklaştır" disabled={zoom <= 1} onClick={() => degistir(zoom - 0.5)}>
            <Minus />
          </button>
          <button title="Sığdır" className="mono" onClick={sifirla}>
            %{Math.round(zoom * 100)}
          </button>
          <button title="Yakınlaştır" disabled={zoom >= 5} onClick={() => degistir(zoom + 0.5)}>
            <Plus />
          </button>
          <span className="vline" />
          <button title="Ortala" onClick={sifirla}>
            <Focus />
          </button>
        </div>
        <span>
          {renkli && mod !== 'fark' ? 'Renkli önizleme' : mod === 'fark' ? 'Mutlak fark' : 'Gri tonlama'}
        </span>
      </div>
    </section>
  )
}

function Dagilim({ bulgular, filtre, filtrele }) {
  const sayilar = turler.map((_, i) => bulgular.filter((s) => s.tur === i).length)
  let toplam = 0
  return (
    <section className="panel dagilim">
      <h3>Hata dağılımı</h3>
      <div className="ozet">
        <div className="halka">
          <svg viewBox="0 0 120 120" aria-label="Türlere göre bölge sayısı">
            <circle cx="60" cy="60" r="52" fill="none" stroke="var(--line)" strokeWidth="12" />
            {sayilar.map((n, i) => {
              if (!n) return null
              const pay = (n / bulgular.length) * 100,
                once = toplam
              toplam += pay
              return (
                <circle
                  key={i}
                  cx="60"
                  cy="60"
                  r="52"
                  fill="none"
                  stroke={renk[i]}
                  strokeWidth="12"
                  pathLength="100"
                  strokeDasharray={Math.max(0.1, pay - 0.75) + ' 100'}
                  strokeDashoffset={-once}
                  transform="rotate(-90 60 60)"
                  opacity={filtre && filtre !== i ? 0.23 : 1}
                  onClick={() => filtrele(i)}
                >
                  <title>
                    {turler[i]} · {n}
                  </title>
                </circle>
              )
            })}
          </svg>
          <div>
            <b>{filtre ? sayilar[filtre] : bulgular.length}</b>
            <span>Bölge</span>
          </div>
        </div>
        <div className="legend">
          {turler.slice(1).map((t, j) => (
            <button
              key={t}
              className={filtre && filtre !== j + 1 ? 'silik' : ''}
              disabled={!sayilar[j + 1]}
              aria-pressed={filtre === j + 1}
              onClick={() => filtrele(j + 1)}
            >
              <i style={{ background: renk[j + 1] }} />
              {t}
              <b>{sayilar[j + 1]}</b>
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}

function Detay({ data, sec, bulgu, sonraki, odakla }) {
  let [x, y, a, b] = bulgu.kutu
  return (
    <section className="panel detay">
      <div className="flex items-center gap-2">
        <button className="icon" title="Bulgulara dön" onClick={() => sec(null)}>
          <ArrowLeft />
        </button>
        <h3>Bölge {iki(bulgu.id)}</h3>
        <div className="ml-auto flex gap-1">
          <button className="icon" onClick={() => sonraki(-1)} title="Önceki bölge">
            <ChevronLeft />
          </button>
          <button className="icon" onClick={() => sonraki(1)} title="Sonraki bölge">
            <ChevronRight />
          </button>
        </div>
      </div>
      <div className="karsilastir grid grid-cols-3 gap-2.5 mt-4 text-xs text-center">
        {[
          ['referans', 'Referans'],
          ['kontrol', 'Kontrol'],
          ['fark', 'Fark'],
        ].map(([k, t]) => (
          <div key={k}>
            <Kesit data={data} src={data.goruntuler[k]} kutu={bulgu.kutu} />
            <span className="muted">{t}</span>
          </div>
        ))}
      </div>
      <div className="flex justify-between items-center mt-5 gap-2">
        <b className="flex gap-2 items-center">
          <i className="nokta" style={{ background: renk[bulgu.tur] }} />
          {bulgu.ad}
        </b>
        <b className="mono">{puan(bulgu.puan)}</b>
      </div>
      <div className="mt-3 text-xs muted mono">
        X {x} · Y {y} / {a - x} × {b - y} px
      </div>
      <button className="btn w-full mt-5" onClick={odakla}>
        <ZoomIn />
        Bölgeye odaklan
      </button>
      <p className="kucuk mt-4">
        Puan, altı tür arasındaki tercihi gösterir. Yüksek puan tek başına hata olduğunu kanıtlamaz.
      </p>
    </section>
  )
}

export default function Analiz({ data, renkli, renklendir }) {
  const [bulgu, sec] = useState(null),
    [filtre, ayarla] = useState(0),
    [odak, odakla] = useState(0)
  const alan = useRef()
  const odagiGoster = () => {
    odakla(odak + 1)
    if (alan.current.getBoundingClientRect().top < 0)
      alan.current.scrollIntoView({ block: 'start', behavior: 'smooth' })
  }
  const filtrele = (i) => {
    ayarla(filtre === i ? 0 : i)
    sec(null)
  }
  const liste = data.bulgular.filter((s) => !filtre || filtre === s.tur)
  return (
    <div className="analiz-grid" ref={alan}>
      <Inceleme {...{ data, bulgu, sec, filtre, renkli, renklendir, odak }} />
      <aside className="sag">
        <Dagilim bulgular={data.bulgular} filtre={filtre} filtrele={filtrele} />
        {bulgu ? (
          <Detay
            {...{ bulgu, sec, data }}
            odakla={odagiGoster}
            sonraki={(d) => sec(liste[(liste.indexOf(bulgu) + d + liste.length) % liste.length])}
          />
        ) : (
          <section className="panel bulgular">
            <div className="bulgu-baslik flex items-center gap-2">
              <h3>Bulgular</h3>
              <span className="badge">{liste.length}</span>
              {filtre ? (
                <button className="etiket ml-auto" onClick={() => filtrele(0)}>
                  {turler[filtre]} <X size={13} />
                </button>
              ) : (
                <span className="ml-auto muted text-xs flex items-center gap-1.5">
                  Model puanı{' '}
                  <button title="Model puanının anlamı" popoverTarget="puanAciklama">
                    <CircleHelp size={15} />
                  </button>
                </span>
              )}
              <div id="puanAciklama" popover="auto">
                CNN her şüpheli bölgeyi altı türden birine atar. Puan, seçilen sınıfın softmax değeridir.
                Yüksek puan tek başına hata olduğunu göstermez.
              </div>
            </div>
            <div className="liste">
              {!liste.length && <div className="bos">Bu kartta şüpheli bölge bulunmadı.</div>}
              {liste.map((s) => (
                <button
                  key={s.id}
                  className="satir"
                  onClick={() => {
                    sec(s)
                    if (window.matchMedia('(max-width:900px)').matches) odagiGoster()
                  }}
                >
                  <span className="sira" style={{ '--renk': renk[s.tur] }}>
                    {iki(s.id)}
                  </span>
                  <Kesit data={data} src={renkli ? data.renkler.kontrol : data.goruntuler.kontrol} kutu={s.kutu} />
                  <span>{s.ad}</span>
                  <span className="mono ml-auto">{puan(s.puan)}</span>
                  <ChevronRight className="muted" size={16} />
                </button>
              ))}
            </div>
          </section>
        )}
      </aside>
    </div>
  )
}
