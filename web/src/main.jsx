import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ChartNoAxesCombined, FlaskConical,
  ChevronDown,
  ChevronRight,
  ScanSearch,
  CircleHelp,
  Download,
  FileText,
  FileSpreadsheet,
  Image,
  Layers,
  LayoutDashboard,
  LoaderCircle,
  Plus,
  ScanLine,
} from 'lucide-react'
import '@fontsource-variable/inter'
import '@fontsource-variable/jetbrains-mono'
import './stil.css'
import Deney from './Deney'
import Analiz from './Analiz'
import YeniAnaliz, { ornekler } from './YeniAnaliz'
import { Adimlar, Genel, Performans } from './Sayfalar'
import { getir, indir, kartRengi, kaynak, Modal, oran, Uyari } from './ortak'

const sayfalar = [
  ['genel', 'Genel bakış', LayoutDashboard],
  ['analiz', 'Kart analizi', ScanLine],
  ['adimlar', 'İşlem adımları', Layers],
  ['deney','Deney',FlaskConical],
  ['performans', 'Performans', ChartNoAxesCombined],
]
const sayfaAdi = () => sayfalar.find(([k]) => location.hash === '#' + k) || sayfalar[1]

function Ust({ sayfa, model, yardim }) {
  return (
    <header className="ust">
      <div className="kapsayici">
        <a href="#analiz" className="marka">
          <svg viewBox="0 0 40 40" width="36" height="36" fill="none" aria-hidden="true">
            <rect width="40" height="40" rx="10" fill="currentColor" />
            <g stroke="#0b2722" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
              <path d="M9 29V18L17 10H29M17 29V22L22 17H30M24 29V26L26 24H30" />
              <circle cx="9" cy="29" r="1.6" fill="#0b2722" />
              <circle cx="17" cy="29" r="1.6" fill="#0b2722" />
              <circle cx="29" cy="10" r="1.6" fill="#0b2722" />
              <circle cx="30" cy="17" r="1.6" fill="#0b2722" />
            </g>
          </svg>{' '}
          PCB Vision
        </a>
        <nav>
          {sayfalar.map(([id, ad, Ikon]) => (
            <a key={id} href={'#' + id} aria-current={sayfa === id ? 'page' : undefined}>
              <Ikon />
              {ad}
            </a>
          ))}
        </nav>
        <div className="durum">
          <span className={model ? 'hazir' : ''}>
            <i className="nokta" />
            {model == null ? 'Bağlanıyor' : model ? 'Model hazır' : 'Model eksik'}
          </span>
          <span className="vline" />
          <button className="icon" title="Yardım" onClick={yardim}>
            <CircleHelp />
          </button>
        </div>
      </div>
    </header>
  )
}

function Rapor({ data }) {
  const [acik, ac] = useState(false)
  useEffect(() => {
    if (!acik) return
    const kapat = (e) => {
      if (e.key === 'Escape' || (e.type === 'pointerdown' && !e.target.closest('.rapor'))) ac(false)
    }
    window.addEventListener('pointerdown', kapat)
    window.addEventListener('keydown', kapat)
    return () => {
      window.removeEventListener('pointerdown', kapat)
      window.removeEventListener('keydown', kapat)
    }
  }, [acik])
  const kaydet = (tur) => {
    let belge
    if (tur === 'html') {
      belge = new Blob([Uint8Array.from(atob(data.rapor), (c) => c.charCodeAt(0))], {
        type: 'text/html;charset=utf-8',
      })
    } else if (tur === 'csv') {
      const baslik = 'Bölge;Tahmin;Puan;x1;y1;x2;y2'
      const satirlar = data.bulgular.map((b) =>
        [b.id, b.ad, String(b.puan).replace('.', ','), ...b.kutu].join(';'),
      )
      belge = new Blob(['\uFEFF' + [baslik, ...satirlar].join('\r\n')], { type: 'text/csv;charset=utf-8' })
    } else belge = data.goruntuler.sonuc
    indir('kart-' + data.no + '.' + tur, belge)
    ac(false)
  }
  return (
    <div className="rapor">
      <button className="btn" disabled={!data} aria-expanded={acik} onClick={() => ac(!acik)}>
        <Download />
        Rapor indir
        <ChevronDown size={14} />
      </button>
      {acik && (
        <div className="panel rapor-menu">
          <button onClick={() => kaydet('html')}>
            <FileText />
            Analiz raporu <small>HTML</small>
          </button>
          <button onClick={() => kaydet('csv')}>
            <FileSpreadsheet />
            Bulgular <small>CSV</small>
          </button>
          <button onClick={() => kaydet('png')}>
            <Image />
            İşaretli kart <small>PNG</small>
          </button>
        </div>
      )}
    </div>
  )
}

function Hazirlik({ data, kapat }) {
  const { dx, dy, aci, kapsama, once, sonra, referans_ton, kontrol_ton, alan } = data.hazirlik
  const [x, y, a, b] = alan
  const hareket = [
    dx && Math.abs(dx) + (dx > 0 ? ' px sağa' : ' px sola'),
    dy && Math.abs(dy) + (dy > 0 ? ' px aşağı' : ' px yukarı'),
  ]
    .filter(Boolean)
    .join(', ')
  const ton = (aralik) => (aralik ? aralik.join('–') + ' → 0–255' : 'Korundu')
  const skor = (n) => n.toFixed(3).replace('.', ',')
  return (
    <Modal baslik="Ön işlem" kapat={kapat}>
      <div className="grid grid-cols-2 gap-4">
        {[
          ['ham_fark', 'İlk fark'],
          ['fark', 'Analizdeki fark'],
        ].map(([key, ad]) => (
          <figure key={key}>
            <img src={data.goruntuler[key]} className="rounded-lg w-full border border-white/10" alt={ad} />
            <figcaption className="flex flex-wrap justify-between mt-2 gap-1 text-sm">
              <span>{ad}</span>
              <span className="mono muted">{skor(key === 'fark' ? sonra : once)}</span>
            </figcaption>
          </figure>
        ))}
      </div>
      <p className="kucuk mt-3">
        Sayılar merkezdeki desenlerin benzerliğini gösterir. 1’e yakın değerler daha iyi eşleşmeyi ifade eder.
        Benzer desenler farklı kartlarda da olabilir.
      </p>
      <dl className="hazirlik-listesi">
        {data.hazirlik.referans_boyutu && (
          <div>
            <dt>Referans boyutu</dt>
            <dd>{data.hazirlik.referans_boyutu.join(' × ')} → {data.genislik} × {data.yukseklik} px</dd>
          </div>
        )}
        <div>
          <dt>Referans dönüşü</dt>
          <dd>
            {aci
              ? Math.abs(aci).toLocaleString('tr-TR') + '° ' + (aci < 0 ? 'saat yönünde' : 'saat yönünün tersine')
              : 'Gerekmedi'}
          </dd>
        </div>
        <div>
          <dt>Referans kaydırması</dt>
          <dd>{hareket || 'Gerekmedi'}</dd>
        </div>
        <div>
          <dt>Referans tonları</dt>
          <dd>{ton(referans_ton)}</dd>
        </div>
        <div>
          <dt>Kontrol tonları</dt>
          <dd>{ton(kontrol_ton)}</dd>
        </div>
        <div>
          <dt>Fark eşiği</dt>
          <dd>{data.esik}</dd>
        </div>
        <div>
          <dt>İncelenen alan</dt>
          <dd>{aci ? oran(kapsama, 1) : `${a - x} × ${b - y} px`}</dd>
        </div>
      </dl>
      {(hareket || aci !== 0) && (
        <p className="kucuk mt-3">
          Kontrol kartı sabit tutuldu. Örtüşmeyen kenarlar karşılaştırma dışında kaldı. Kutular kontrol
          görüntüsünün koordinatlarını kullanır.
        </p>
      )}
    </Modal>
  )
}

function Yardim({ kapat }) {
  return (
    <Modal baslik="Kart nasıl incelenir?" className="yardim" kapat={kapat}>
      <h3>1 · Görüntüleri seç</h3>
      <p>
        Yeni analiz ile bir DeepPCB örneği seç veya sağlam kart ve kontrol kartı görüntülerini yükle.
        Kadraj ve en-boy oranı aynı olmalı. Referans gerekirse kontrol görüntüsüne göre ölçeklenir,
        en fazla 5° döndürülür ve her eksende 12 piksele kadar kaydırılır. Düzeltmeleri Ön işlem bölümünde görebilirsin.
      </p>
      <h3>2 · Bulguyu karşılaştır</h3>
      <p>
        İşaretli bölgeyi ya da listedeki satırı seç. Referans, kontrol ve fark görüntülerini karşılaştır.
        Renkli önizleme temsili. Palet düğmesiyle modelin kullandığı gri görüntüye dönebilirsin.
      </p>
      <p>
        Çift tıklayarak yakınlaştır, sürükleyerek gez. Dağılım grafiğinde bir türe tıklayarak filtrele. Aynı
        türe tekrar tıklayarak tüm bulgulara dön.
      </p>
      <h3>3 · Sonucu yorumla</h3>
      <p>
        Model, bulunan her bölgeye altı hata türünden birini atar. Yüksek puan, bölgenin gerçekten hatalı
        olduğunu göstermez. Eğitim örnekleri yalnızca gösterim amaçlıdır. Performans sayfasındaki ölçümler
        ayrı test verisinden gelir.
      </p>
      <div className="modal-alt">
        <button className="btn primary" onClick={kapat}>
          Anladım
        </button>
      </div>
    </Modal>
  )
}

function Uygulama() {
  const [[sayfa, baslik], git] = useState(sayfaAdi)
  const [bilgi, bilgiAta] = useState({ kartlar: [] }),
    [perf, olcum] = useState(),
    [perfHata, uyar] = useState('')
  const [gecmis, kaydet] = useState([]),
    [pencere, ac] = useState('')
  const [renkli, renklendir] = useState(true),
    [hata, bildir] = useState(''),
    [bekle, beklet] = useState(true)
  const data = gecmis[0]
  const goster = (yeni, yonlendir = true) => {
    renklendir(!yeni.hazirlik)
    kaydet((liste) => [yeni, ...liste.filter((k) => k.no !== yeni.no)].slice(0, 5))
    ac('')
    bildir('')
    if (yonlendir) {
      location.hash = 'analiz'
      window.scrollTo(0, 0)
    }
  }
  const analiz = async (kart, body, yonlendir = true) => {
    beklet(true)
    bildir('')
    try {
      const d = body ? await getir('yukle', { method: 'POST', body }) : await getir('kart/' + kart.no)
      const [kontrol, referans] = await Promise.all(
        ['kontrol', 'referans'].map((k) => kartRengi(d.goruntuler[k])),
      )
      goster({ ...d, bolum: kart?.bolum, renkler: { kontrol, referans } }, yonlendir)
    } catch (e) {
      bildir(e.message || 'Görüntüler hazırlanamadı.')
    } finally {
      beklet(false)
    }
  }
  useEffect(() => {
    const gec = () => {
      git(sayfaAdi())
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', gec)
    getir('performans')
      .then(olcum)
      .catch((e) => uyar(e.message))
    getir('bilgi')
      .then((b) => {
        bilgiAta(b)
        if (!b.model) throw Error('Model veya filtre eksik. README’deki model ve aday filtresi kurulumunu tamamla.')
        if (!b.kartlar.length)
          throw Error('Örnek bulunamadı. Görüntü yükleyebilir veya veri setini hazırlayabilirsin.')
        analiz(ornekler(b.kartlar)[0], null, false)
      })
      .catch((e) => {
        bildir(e.message)
        beklet(false)
      })
    return () => window.removeEventListener('hashchange', gec)
  }, [])
  useEffect(() => {
    document.title = 'PCB Vision · ' + baslik
  }, [baslik])
  const yeni = (mod) => {
    ac(mod)
    bildir('')
  }
  const kartSayfasi = ['analiz', 'adimlar','deney'].includes(sayfa)
  const modal = ['ornek', 'yukle'].includes(pencere)
  return (
    <>
      <Ust sayfa={sayfa} model={bilgi.model} yardim={() => ac('yardim')} />
      <main className="kapsayici">
        <div className="baslik">
          <div>
            <div className="flex items-center gap-3 flex-wrap">
              <h1>{baslik}</h1>
              {kartSayfasi && data && (
                <button
                  title="Örnek kart seç"
                  className="kart-no mono"
                  disabled={bekle}
                  onClick={() => yeni('ornek')}
                >
                  #{data.no}
                  <ChevronDown size={14} />
                </button>
              )}
            </div>
            {kartSayfasi && data?.hazirlik ? (
              <div className="altbaslik flex flex-wrap items-center gap-2">
                Yüklenen kart <span>·</span>
                <button className="hazirlik-ac" onClick={() => ac('hazirlik')}>
                  <ScanSearch size={14} /> Ön işlem
                  {data.hazirlik.dx || data.hazirlik.dy ? ' · Hizalandı' : ''}
                  {data.hazirlik.kontrol_ton || data.hazirlik.referans_ton ? ' · Kontrast düzeltildi' : ''}
                  <ChevronRight size={13} />
                </button>
              </div>
            ) : (
              <p className="altbaslik">
                {kartSayfasi
                  ? data
                    ? (data.bolum ? 'DeepPCB  ·  ' : '') + kaynak(data)
                    : 'Referans ve kontrol görüntülerini karşılaştır'
                  : sayfa === 'performans'
                    ? 'DeepPCB  ·  Bağımsız test kümesi'
                    : 'Devre kartı hata tespiti  ·  OpenCV ve CNN'}
              </p>
            )}
          </div>
          <div className="eylemler">
            {kartSayfasi && sayfa!=='deney' && <Rapor data={data} />}
            <button className="btn primary" disabled={bekle} onClick={() => yeni('yukle')}>
              <Plus />
              Yeni analiz
            </button>
          </div>
        </div>
        {hata && !modal && <Uyari>{hata}</Uyari>}
        {bekle && !modal && sayfa !== 'performans' ? (
          <div className="panel bos">
            <LoaderCircle className="animate-spin" />
            Kart inceleniyor…
          </div>
        ) : kartSayfasi ? (
          data ? (
            sayfa === 'deney' ? <Deney data={data} key={data.no}/> : sayfa === 'analiz' ? (
              <Analiz key={data.no} {...{ data, renkli, renklendir }} />
            ) : (
              <Adimlar data={data} />
            )
          ) : (
            <div className="panel bos">Başlamak için yeni analiz aç.</div>
          )
        ) : sayfa === 'genel' ? (
          <Genel {...{ gecmis, goster, analiz, perf }} kartlar={bilgi.kartlar} />
        ) : (
          <Performans perf={perf} hata={perfHata} />
        )}
      </main>
      {modal && (
        <YeniAnaliz
          {...{ analiz, bekle, hata, bildir }}
          kartlar={bilgi.kartlar}
          mod={pencere}
          kapat={() => {
            ac('')
            bildir('')
          }}
        />
      )}
      {pencere === 'hazirlik' && data?.hazirlik && <Hazirlik data={data} kapat={() => ac('')} />}
      {pencere === 'yardim' && <Yardim kapat={() => ac('')} />}
    </>
  )
}
createRoot(document.getElementById('root')).render(<Uygulama />)
