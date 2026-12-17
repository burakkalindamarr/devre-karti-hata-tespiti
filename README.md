# Devre kartı hata tespiti

Dijital Görüntü Çözümleme dersi için hazırladığım bu projede, sağlam bir devre kartıyla kontrol edilecek kartı karşılaştırarak hatalı bölgeleri bulmayı amaçlıyorum.

İki görüntü arasındaki farkı OpenCV ile çıkarıp şüpheli bölgeleri kutu içine alıyorum. Bu aşamada yalnızca konumu buluyorum. Bir sonraki adımda bu bölgelerdeki hata türünü bir sinir ağıyla tahmin edeceğim.

## Veri seti

[DeepPCB](https://github.com/tangsanli5201/DeepPCB) veri setinde her örnek için bir referans görüntüsü, bir kontrol görüntüsü ve hataların yerlerini gösteren bir metin dosyası var. Veri seti araştırma amaçlı kullanıma açık. Görüntüleri bu depoya eklemiyorum.

## Kurulum

Python 3.10 ile proje klasöründe şu komutları çalıştırın.

```bash
python -m pip install -r requirements.txt
python veri_indir.py
```

İlk çalıştırmada yaklaşık 87 MB boyutunda bir arşiv indirilir. Görüntüler ve etiketler `veri/PCBData` klasörüne çıkarılır. Aynı komutu tekrar çalıştırınca mevcut dosyalar korunur.

## Veriyi hazırlama

```bash
python veri_hazirla.py
```

Kod, 640 × 640 piksellik görüntüleri okuyup her hata kutusunun kartın sınırları içinde kaldığını ve sınıf numarasının 1–6 arasında olduğunu kontrol eder. Kart numaraları başında sıfır içerebildiği için CSV dosyalarını okurken `no` sütununu metin olarak kullanın.

| Küme | Görüntü çifti | Etiketli hata | Dosya |
|---|---:|---:|---|
| Eğitim | 800 | 5.338 | `veri/egitim.csv` |
| Doğrulama | 200 | 1.535 | `veri/dogrulama.csv` |
| Test | 500 | 3.140 | `veri/test.csv` |
| **Toplam** | **1.500** | **10.013** | |

DeepPCB'nin test listesini olduğu gibi bıraktım. Eğitim ve doğrulama listesindeki `group00041` grubunu doğrulama için ayırdım. Böylece bu gruptaki benzer örnekler eğitim ve doğrulama arasında dağılmadı. Ayrıca kümeler arasında aynı görüntünün tekrarlanmadığını piksel değerleri üzerinden kontrol ettim.

Hata konumları ve türleri `veri/etiketler.csv` dosyasına yazılır. Tablodaki sayılar veri setindeki etiketlerden gelir. Model henüz eğitilmedi.

## Kart üzerinde hata arama

```bash
python goruntu_isleme.py 00041000
```

Kart numarasını `egitim.csv` veya `dogrulama.csv` içinden seçin. Kod iki görüntüyü karşılaştırır. Kutuları çizerken etiket dosyasını kullanmaz. `sonuclar/00041000/` klasöründe işaretli kartı (`sonuc.png`), ara görüntüleri ve kutu konumlarını (`kutular.csv`) bulabilirsiniz.

[Hata tespiti defterinde](hata_tespiti.ipynb) işlemleri adım adım gösterdim. Bu yöntem, aynı ölçekte ve hizalanmış kartlar için hazırlandı. 640 × 640 piksel görüntülerde mutlak farkın 5 × 5 komşuluk ortalamasını alıp 190 ile eşikledim. 3 × 3 çekirdekle açılma ince izleri temizledi. 21 × 21 çekirdekle kapanma yakın parçaları birleştirdi. Her kutuya çevreden 13 piksel pay ekledim.

## Doğrulama sonuçları

```bash
python dogrula.py
```

Tahmin ve etiket kutularının kesişim alanını birleşim alanına böldüm (IoU). En yüksek örtüşmeden başlayarak oranı en az 0,50 olan kutuları bire bir eşleştirdim. Hata türünü bu ölçüme katmadım.

| İşlem | Eşleşen | Yanlış alarm | Kaçan | F1 |
|---|---:|---:|---:|---:|
| Eşikleme | 1.527 | 667 | 8 | %81,90 |
| Açılma sonrası | 1.488 | 132 | 47 | %94,33 |
| Kapanma sonrası | 1.490 | 63 | 45 | %96,50 |

Açılma ve kapanma sonrasında 604 yanlış alarm elendi ama 37 ek bölge kaçtı. Sonuçlar ayarları seçerken kullandığım 200 doğrulama çiftine ait. 500 test çifti son değerlendirme için ayrıldı.

Kart bazında sonuçlar `sonuclar/dogrulama.csv` dosyasına yazılır. Örnek kontrolleri veri seti olmadan da `python -m unittest -v` ile çalıştırabilirsiniz.

## Örnek inceleme

[Veri inceleme defterinde](veri_inceleme.ipynb) altı hata türünün eğitim kümesinde kaç kez görüldüğünü gösteren grafik var. Bir görüntü çiftinde ortalama 6,67 hata işaretlenmiş.

Kartları yan yana görmek için defteri Jupyter'da açıp kurulum yaptığınız Python ortamını seçin. Son hücredeki `sira` değerini 0 ile 799 arasında değiştirerek başka bir örneğe bakabilirsiniz. Turuncu çerçeveler DeepPCB'nin işaretlediği hata bölgelerini gösterir.
