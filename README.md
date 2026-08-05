# Param Runner

Blender eklentisi. Tek seferlik Python kodlarını, N-panelinde slider/checkbox/dosya
seçicisiyle duran **kalıcı, parametrik araçlara** çevirir.

Motor jeneriktir: hiçbir projeyi bilmez. Projeye özgü araçlar dışarıdan, Tercihler'den
gösterilen **snippet klasörlerinden** gelir.

```
Param Runner  (bu repo, jenerik motor)
      └── snippet klasörü  ──►  senin projenin araçları (başka bir repo)
```

## Kurulum

Addon repodan **kopyalanmaz** — Blender doğrudan buradaki dosyaları yükler, böylece
düzenleme ve git takibi yerinde sürer.

1. `Edit > Preferences > File Paths > Script Directories > +`
2. Bu reponun kökünü seç: `F:\PROGRAMCILIK\blenderParamRunner`
3. `Preferences > Add-ons` → **Param Runner** → etkinleştir.
   Listede çıkmazsa Blender'ı yeniden başlat (script dizinleri açılışta taranır).
4. 3D görünümde `N` → **Param** sekmesi.

Geri almak: aynı listeden `−` ile dizini çıkar.

> Blender bir script dizini içinde eklentileri yalnız `addons/` altında arar — paketin
> `addons/param_runner/` konumunda olmasının sebebi bu.

## Snippet yazmak

Her snippet **bir `.py` dosyası**. Adı `_` ile başlıyorsa taranmaz.

```python
SNIPPET = {
    "id":       "mesh.grid_array",      # ZORUNLU, kanonik anahtar
    "label":    "Izgara Dizilim",       # panelde görünen ad
    "category": "Mesh",                 # alt-panel başlığı
    "order":    10,                     # kategori içi sıra
    "description": "Aktif objeyi X/Y ızgarasında çoğaltır.",
    "params": [
        {"id": "count_x", "type": "int",   "label": "X adet", "default": 3, "min": 1, "max": 256},
        {"id": "gap",     "type": "float", "label": "Boşluk", "default": 0.1, "unit": "LENGTH"},
        {"id": "mode",    "type": "enum",  "label": "Mod",
         "items": [("A", "Kopya", ""), ("B", "Instance", "")], "default": "A"},
    ],
}


def run(P, ctx):
    return {"olusturulan": P.count_x}
```

`P` parametreleri nokta ile verir (`P.count_x`), `ctx` Blender bağlamıdır.
Döndürülen sözlük panelde durum satırı olarak görünür.

### İki gövde biçimi

| Biçim | Ne zaman |
|---|---|
| `def run(P, ctx)` | **Tercih edilen.** Gerçek fonksiyon: linting, doğru traceback. |
| `SNIPPET["code"]` (düz metin) | MCP'den yapıştırılan ham kodu saniyeler içinde parametrik yapmak için. Namespace'te `bpy`, `P`, `ctx`, `result` hazır. |

İkisi de varsa `run()` kazanır. Örnekler: [`addons/param_runner/snippets/`](addons/param_runner/snippets/).

### Parametre tipleri

`int` · `float` · `bool` · `string` · `enum` · `path` · `dir` · `vector` · `color`

Ortak alanlar: `label`, `description`, `default`, `min`, `max`, `soft_min`, `soft_max`,
`step`, `precision`, `unit`, `subtype`. `enum` ayrıca `items` ister.

Parametre değerleri **Scene üzerinde** durur → `.blend` ile kaydedilir; dosyayı
yeniden açtığında son kullandığın değerler yerindedir.

### İndeksleme kuralları

`id` tek kanonik anahtardır; panelde gösterilir, operatör onunla çağrılır, ayarlar
onun slug'ıyla saklanır. Bu yüzden biçimi dardır ve çakışma **sessizce çözülmez**:

- `id` biçimi: `^[a-z0-9]+(?:[._][a-z0-9]+)*$` — ör. `mesh.grid_array`
- parametre `id` biçimi: `^[a-z_][a-z0-9_]*$` (doğrudan bpy property adı olur)
- **Aynı `id`'yi iki dosya verirse ikisi de yüklenmez** ve hata raporlanır.
- **Parametresi geçersiz snippet hiç yüklenmez** — yarım çalışan araç, olmayan
  araçtan kötüdür.
- Doğrulama asla exception fırlatmaz: hatalar toplanır, panelin üstünde kırmızı
  listelenir. Tek bozuk dosya kütüphaneyi düşürmez.

### Snippet paketi (`_pack.py`)

Klasöre proje bağlamı vermek için:

```python
PACK = {
    "name": "cabinet",
    "sys_path": [r"F:\PROGRAMCILIK\blenderClaude"],
}
```

`sys_path` girdileri `sys.path`'e eklenir → snippet içinde `import blender_cabinet_kit`
çalışır. Addon'un bir projeye bağlanmadan o projeyi kullanmasının yolu budur.

## Geliştirme döngüsü

Snippet düzenledin → panelde **Yeniden Yükle**. Blender'ı kapatmaya gerek yok.

Addon'un kendi modüllerini (`schema.py`, `registry.py`, `ui.py`) düzenlediysen
Blender'ın `Reload Scripts` komutu (F3 → "Reload Scripts") gerekir.

### Test

```bash
python tests/smoke.py
```

`bpy` sahte bir modülle değiştirilir; Blender açmadan doğrulama, id çakışması,
panel üretimi ve kayıt/silme dengesi sınanır. `schema.py` bilerek `bpy`'siz tutulur.

## Yapı

```
addons/param_runner/
├── __init__.py     bl_info, register/unregister, refresh()
├── schema.py       snippet biçimi + doğrulama   (bpy'siz)
├── registry.py     keşif, indeks, bpy.props üretimi, çalıştırma
├── prefs.py        snippet klasörleri listesi
├── ui.py           operatörler + panel
└── snippets/       yerleşik örnekler (aynı zamanda şablon)
tests/smoke.py      Blender'sız duman testi
```
