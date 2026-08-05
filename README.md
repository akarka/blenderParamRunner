# Param Runner

Blender eklentisi. Tek seferlik Python kodlarını, 3D görünümün N-kenar çubuğunda
slider/checkbox/dosya seçicisiyle duran **kalıcı, parametrik araçlara** çevirir.

> **Eklenti jeneriktir; hiçbir projeyi bilmez. Projeye özgü snippet'ler dışarıdan,
> `_pack.py` bildiren klasörlerden gelir.**

Bu sınır tasarımın merkezinde. Eklentinin içine bir projenin modülü girerse
(`import blender_cabinet_kit` gibi) tasarım bozulmuş demektir.

```
Param Runner  (bu repo, jenerik motor)
      └── snippet klasörü  ──►  senin projenin araçları (başka bir repo)
```

Mimari kararların gerekçeleri: [DECISIONS.md](DECISIONS.md).

---

## Kurulum

Addon repodan **kopyalanmaz** — Blender doğrudan buradaki dosyaları yükler, böylece
düzenleme ve git takibi yerinde sürer.

1. `Edit > Preferences > File Paths > Script Directories > +`
2. Bu reponun kökünü seç: `F:\PROGRAMCILIK\blenderParamRunner`
3. **`Edit > Preferences > Add-ons` → "Param Runner" → kutuyu işaretle.**
   Listede çıkmazsa Blender'ı yeniden başlat (script dizinleri açılışta taranır).
4. 3D görünümde `N` → **Param** sekmesi.

Geri almak: Script Directories listesinden `−`.

> Blender bir script dizini içinde eklentileri yalnız `addons/` altında arar — paketin
> `addons/param_runner/` konumunda olmasının sebebi bu.

### ⚠️ 3. adım atlanamaz

Sınıfları elle `register()` çağırarak da kaydedebilirsin ve **panel çalışıyor
görünür** — ama eklenti Blender'a göre etkin değildir. Belirtisi şudur:

| Belirti | Sebep |
|---|---|
| Panel var, ama Tercihler'den **snippet klasörü eklenemiyor** | `preferences.addons` içinde girdi yok → `prefs.get()` → `None` |
| Konsolda *"found module but without `__addon_enabled__` field"* | aynı sebep |

Çözüm: elle kaydı geri al (`param_runner.unregister()`), sonra Tercihler'den düzgün
etkinleştir.

### ⚠️ Kapat-aç, snippet klasörü listesini siler

`bpy.ops.preferences.addon_disable()` eklenti girdisini `preferences.addons`'tan
tümüyle kaldırır — **o girdiye bağlı AddonPreferences verisi, yani snippet klasörü
listesi de gider.** Kapat-aç yaptıysan klasörlerini yeniden eklemen gerekir.

---

## Snippet klasörü tanıtmak

```
Preferences > Add-ons > Param Runner > Snippet Klasörü Ekle
```

Listedeki her klasör taranır; kutucuğuyla silmeden devre dışı bırakabilirsin.
Yerleşik örnekler her zaman yüklenir, listede görünmez.

---

## Snippet yazmak

Her snippet **bir `.py` dosyası**. Adı `_` ile başlıyorsa taranmaz.

```python
SNIPPET = {
    "id":       "mesh.grid_array",      # ZORUNLU, kanonik anahtar
    "label":    "Izgara Dizilim",       # panelde görünen ad — KISA tut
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
| `SNIPPET["code"]` (düz metin) | MCP'den yapıştırılan ham kodu saniyeler içinde parametrik yapmak için. Namespace'te `bpy`, `P`, `ctx`, `result` hazır; dönüş `result`'a yazılır. |

İkisi de varsa `run()` kazanır. Örnekler: [`addons/param_runner/snippets/`](addons/param_runner/snippets/).

### Parametre tipleri

`int` · `float` · `bool` · `string` · `enum` · `path` · `dir` · `vector` · `color`

Ortak alanlar: `label`, `description`, `default`, `min`, `max`, `soft_min`, `soft_max`,
`step`, `precision`, `unit`, `subtype`. `enum` ayrıca `items` ister.
`path` dosya seçici, `dir` klasör seçici çizer; `unit: "LENGTH"` değeri `1 m` diye gösterir.

Parametre değerleri **Scene üzerinde** durur → `.blend` ile kaydedilir; dosyayı
yeniden açtığında son kullandığın değerler yerindedir.

### Etiketleri kısa tut

N-kenar çubuğu dar. 16 karakteri aşan etiketler kendi satırında tam genişlikte
çizilir (kırpılmaz), ama yerleşim yine de bozulur. Kural: **etiket kısa, ayrıntı
`description`'a** — açıklama zaten tooltip'te görünür.

### Yıkıcı snippet'ler — `confirm`

Sahne silen, dosya üzerine yazan, geri alınamayan bir şey yapan snippet'e onay
penceresi ekle:

```python
SNIPPET = {
    "id": "cabinet.clear_scene",
    "label": "Her Şeyi Sil",
    "confirm": "Sahnedeki her şey silinecek. Devam?",   # ya da sadece True
    ...
}
```

Onay **motorun işi**, snippet'in değil: her yıkıcı snippet aynı kalıbı yeniden
yazsaydı biri unuturdu ve tek tıkla iş kaybı olurdu. `confirm` doluysa panelde
düğmenin yanında uyarı ikonu çıkar ve tıklandığında Blender'ın onay penceresi açılır.

`True` verirsen metin `label`'dan üretilir. Alan yoksa/boşsa onay sorulmaz.

Not: onay yalnız **kullanıcı tıklamasında** devreye girer. `bpy.ops.param_runner.run(...)`
çağrısı `EXEC_DEFAULT` ile geldiği için doğrudan çalışır — scriptlerin önü kesilmez.

### İndeksleme kuralları — sessiz çözüm yok

`id` tek kanonik anahtardır: panelde gösterilir, operatör onunla çağrılır, ayarlar
onun slug'ıyla saklanır. Bu yüzden biçimi dardır ve hatalar gizlenmez:

- `id` biçimi: `^[a-z0-9]+(?:[._][a-z0-9]+)*$` — ör. `mesh.grid_array`
- parametre `id` biçimi: `^[a-z_][a-z0-9_]*$` (doğrudan bpy property adı olur)
- **Aynı `id`'yi iki dosya verirse ikisi de yüklenmez** ve hata raporlanır.
  "Son yüklenen kazanır" yok.
- **Parametresi geçersiz snippet hiç yüklenmez** — yarım çalışan araç, olmayan
  araçtan kötüdür.
- Doğrulayıcı değer **onarmaz** (min/max takası, default zorlaması yok). Tek
  istisna: enum'da `default` hiç yazılmamışsa ilk item alınır.
- Doğrulama asla exception fırlatmaz: hatalar toplanır, panelin üstünde **kırmızı**
  listelenir. Tek bozuk dosya kütüphaneyi düşürmez.

Bir snippet panelde görünmüyorsa sebebi panelin tepesindeki kırmızı satırlardadır.

### Snippet paketi (`_pack.py`)

Klasöre proje bağlamı vermek için:

```python
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PACK = {
    "name": "cabinet",
    "sys_path": [_ROOT],
}
```

`sys_path` girdileri `sys.path`'e eklenir → snippet içinde `import blender_cabinet_kit`
çalışır. Eklentinin bir projeye bağlanmadan o projeyi kullanmasının yolu budur.

**Yolu `__file__`'dan türet, mutlak yazma.** Mutlak yol repo taşınınca/klonlanınca
sessizce yanlış checkout'u import ettirir.

---

## Geliştirme döngüsü

| Ne değişti | Ne yapmalı |
|---|---|
| Snippet dosyası | Panelde **Yeniden Yükle** |
| Snippet klasörü listesi | Kendiliğinden yeniden taranır |
| Eklentinin kendi modülleri (`schema.py`, `registry.py`, `ui.py`, `prefs.py`) | Tercihler'den eklentiyi kapat-aç, ya da F3 → *Reload Scripts* |

Alt modüller `register()` içinde açıkça `importlib.reload` ediliyor. Bu şart:
`addon_utils` paketi yalnız `__init__.py`'nin mtime'ı değiştiyse yeniden yükler,
yani sadece `ui.py` düzenlenmişse kapat-aç hiçbir şeyi tazelemezdi.

Snippet gövdesinde hata olursa istisna **yutulmaz**: panelde özet, Blender
konsolunda tam traceback — gerçek dosya ve satır numarasıyla.

### Test

```bash
python tests/smoke.py
```

`bpy` sahte bir modülle değiştirilir; Blender açmadan doğrulama, id çakışması,
`confirm` alanı, panel üretimi ve kayıt/silme dengesi sınanır.

`schema.py` bilerek **`bpy`'siz** tutulur — tüketici taraf bu sayede snippet
paketini Blender açmadan doğrulayabiliyor. İçine `import bpy` girerse o imkân ölür.

---

## Yapı

```
addons/param_runner/
├── __init__.py     bl_info, register/unregister, refresh(), reload kalıbı
├── schema.py       snippet biçimi + doğrulama   (bpy'siz)
├── registry.py     keşif, indeks, bpy.props üretimi, çalıştırma
├── prefs.py        snippet klasörleri listesi
├── ui.py           operatörler + panel
└── snippets/       yerleşik örnekler (aynı zamanda şablon)
tests/smoke.py      Blender'sız duman testi
DECISIONS.md        mimari kararlar ve gerekçeleri
```

### Sözleşme yüzeyi

Snippet paketlerinin eklentiye tek bağı şudur — burası kırılırsa tüketici taraf kırılır:

- modül düzeyinde `SNIPPET` sözlüğü
- `def run(P, ctx)` ya da `SNIPPET["code"]`
- `_pack.py` içindeki `PACK`

`registry` / `prefs` / `ui` içinde ne değişirse değişsin paketler kırılmaz.
