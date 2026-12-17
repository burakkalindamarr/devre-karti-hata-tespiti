# Devre kartı hata tespiti

Dijital Görüntü Çözümleme dersi için hazırladığım bu projede, sağlam bir devre kartıyla kontrol edilecek kartı karşılaştırarak hatalı bölgeleri bulmayı amaçlıyorum.

Önce iki görüntü arasındaki farkı çıkarıp eşikleme ve morfolojik işlemlerle küçük gürültüleri temizleyeceğim. Ardından işaretlenen bölgelerdeki hata türünü bir sinir ağıyla tahmin edeceğim.

## Veri seti

[DeepPCB](https://github.com/tangsanli5201/DeepPCB) veri setinde her örnek için bir referans görüntüsü, bir kontrol görüntüsü ve hataların yerlerini gösteren bir metin dosyası var. Veri seti araştırma amaçlı kullanıma açık. Görüntüleri bu depoya eklemiyorum.

## Kurulum

Python 3.10 ile proje klasöründe şu komutları çalıştırın.

```bash
python -m pip install -r requirements.txt
python veri_indir.py
```

İlk çalıştırmada yaklaşık 87 MB boyutunda bir arşiv indirilir. Görüntüler ve etiketler `veri/PCBData` klasörüne çıkarılır. Aynı komutu tekrar çalıştırınca mevcut dosyalar korunur.
