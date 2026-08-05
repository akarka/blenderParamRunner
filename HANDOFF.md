# HANDOFF — Param Runner (Blender addon)

Bu repo `F:\PROGRAMCILIK\blenderClaude` oturumunda başlatıldı, kod yazımı yarıda
bırakıldı ve buraya devredildi. Aşağısı **tek kaynak**: karar gerekçeleri, doğrulanmış
ortam bilgileri, biten/bitmeyen iş ve bilinen hatalar.

---

## 1. Amaç

Kullanıcı, Claude'un Blender'da MCP üzerinden çalıştırdığı tek seferlik Python
kodlarından bıktı. İstenen: **o kodların parametrik, kalıcı, tıklanabilir UI'ya
dönüşmesi.** Yani her seferinde "şu scripti şu değerle çalıştır" demek yerine,
Blender'ın N-panelinde slider/checkbox/dosya seçici ile duran bir araç kutusu.

Kullanıcının iki ek şartı (kendi sözleriyle):

1. **"itemleri çok net indexlemek gerekir"** → her snippet'in kanonik, benzersiz,
   biçimi dar bir `id`'si olacak; çakışma sessizce çözülmeyecek, hata olarak
   raporlanacak. Bu şart mimarinin merkezinde, süs değil.
2. **"belki biraz generalize edilmiş hallere getirilebilir"** → snippet'ler
   "gap=60 ile flatten çalıştır" gibi tek seferlik değil, parametreleri açığa
   çıkarılmış genel araçlar olacak.

## 2. Neden ayrı repo

Kullanıcı açıkça istedi ("başka bir repo açalım bu addon için"). Sonuç mimari:

- **Bu repo = jenerik snippet motoru.** Hiçbir projeye bağlı değil, `blenderClaude`
  hakkında hiçbir şey bilmez.
- **Projeye özgü kodlar = snippet paketi.** Dışarıdan bir klasör olarak yüklenir.
  `blenderClaude`'un dolap/kesim snippet'leri ORAYA yazılacak, buraya değil.

Bu ayrım korunmalı. Addon'a `import blender_cabinet_kit` girerse tasarım bozulmuş
demektir.

---

## 3. Doğrulanmış ortam (tahmin değil, canlı Blender'a sorularak ölçüldü)

| Şey | Değer |
|---|---|
| Blender | **5.2.0 LTS** |
| Legacy `bl_info` addon desteği | **VAR** — `addon_utils` içinde `bl_info` 44 kez geçiyor, `addon_utils.module_bl_info` mevcut. Extension manifest'e (`blender_manifest.toml`) geçmek ZORUNLU değil. |
| `bpy.utils.script_paths(subdir="addons")` | **boş liste** |
| `preferences.filepaths.script_directories` | **boş** |
| User scripts kökü | `C:\Users\rekorz\AppData\Roaming\Blender Foundation\Blender\5.2\scripts` |
| MCP bağlantısı | `localhost:9876` (Blender + eklenti açık olmalı) |

### Kurulum yolu kararı

Addon'u Blender'ın addons klasörüne **kopyalamak yok** — kopyalanırsa `__file__`
repo dışına düşer, git takibi ve yerinde düzenleme biter.

Karar: **Script Directory** yöntemi.

```
Preferences > File Paths > Script Directories > +   →   F:\PROGRAMCILIK\blenderParamRunner
```

Bunun çalışması için addon paketi şu konumda olmalı:

```
F:\PROGRAMCILIK\blenderParamRunner\addons\param_runner\
```

✅ Taşındı. Blender bir script directory içinde addon'ları yalnız `addons/` alt
klasöründe arar.

Bu bir kullanıcı tercihi değişikliği; yapılırken kullanıcıya söylenmeli ve geri
alınabilir olduğu belirtilmeli (aynı listeden `−` ile silinir).

### Export kopyası tartışıldı ve reddedildi

Ara oturumda "`addons/param_runner` bir export klasörü olsun, kaynak ayrı dursun"
fikri gündeme geldi, sonra bırakıldı. Gerekçe: Blender'ın yüklediği ile düzenlenen
dosya ayrılırsa **export bayatladığında Blender eski kodu sessizce çalıştırır** —
hata vermez, yanlış sonuç verir. Kaynak = yüklenen klasör olduğunda bu sınıf hata
mümkün değil. Addon dışı dosyalar (`tests/`) repo kökünde durur, addon klasörü
zaten temiz kalır.

Dağıtılabilir `.zip` üretmek ayrı bir ihtiyaç; gerekirse `build.py` sonradan eklenir
ve günlük döngünün ortasında durmaz.

---

## 4. Snippet sözleşmesi (tasarlandı, `schema.py`'de kodlandı)

Her snippet **bir .py dosyası**. Dosya adı `_` ile başlıyorsa atlanır.

```python
SNIPPET = {
    "id":       "mesh.grid_array",      # ZORUNLU. kucuk.harf.nokta. Kanonik anahtar.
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

def run(P, ctx):                        # TERCİH EDİLEN gövde
    return {"yapildi": P.count_x}
```

Alternatif gövde: `SNIPPET["code"]` içinde düz metin Python (namespace'te `bpy`, `P`,
`ctx`, `result` hazır). **Bu bilerek var**: MCP'den yapıştırılan ham kodu 10 saniyede
parametrik hale getirmek için. İkisi de varsa `run()` kazanır.

### Tip listesi
`int, float, bool, string, enum, path, dir, vector, color`

### İndeksleme kuralları (kullanıcının 1. şartı)
- `id` biçimi: `^[a-z0-9]+(?:[._][a-z0-9]+)*$`
- param `id` biçimi: `^[a-z_][a-z0-9_]*$` (doğrudan bpy property adı olacak)
- `slug = id.replace(".", "_")` → Scene üzerindeki ayar grubu adı
- **Aynı id iki dosyadan gelirse ikisi de düşer** ve hata raporlanır. Sessizce
  "son yüklenen kazanır" YOK.
- Doğrulama **asla exception fırlatmaz**; hatalar toplanıp panelde kırmızı
  gösterilecek. Tek bozuk snippet bütün kütüphaneyi düşürmemeli.

### Paket metadata (opsiyonel)
Snippet klasöründe `_pack.py`:

```python
PACK = {"name": "cabinet", "sys_path": [r"F:\PROGRAMCILIK\blenderClaude"]}
```

`sys_path` girdileri `sys.path`'e eklenir → snippet içinde `import blender_cabinet_kit`
çalışır. Addon'un projeye bağlanmadan projeyi kullanmasının yolu budur.

---

## 5. Dosya durumu

```
F:\PROGRAMCILIK\blenderParamRunner\
├── HANDOFF.md          ← bu dosya
├── README.md           ✅
├── .gitignore          ✅
├── addons\param_runner\
│   ├── __init__.py     ✅ bl_info, reload kalıbı, register/unregister, refresh()
│   ├── schema.py       ✅ bpy'siz doğrulama katmanı
│   ├── registry.py     ✅ keşif/indeks/props/çalıştırma  (2 hata düzeltildi)
│   ├── prefs.py        ✅ snippet klasörleri listesi
│   ├── ui.py           ✅ PR_OT_run / PR_OT_reload / PR_PT_main + kategori panelleri
│   └── snippets\       ✅ 3 yerleşik örnek
└── tests\smoke.py      ✅ bpy stub'lu, Blender'sız duman testi
```

`schema.py` bilerek **bpy'siz** — Blender açmadan test edilebilsin diye
(`blenderClaude`'daki `nesting.py bpy'siz kalmalı` kuralının aynısı).

---

## 6. ✅ Bilinen hatalar — DÜZELTİLDİ

İkisi de `registry.py / _scan_folder()` içindeydi. Aşağıdaki teşhis ve çözümler
kayıt olarak duruyor; `tests/smoke.py` her ikisini de sınıyor ([2] ve [3] adımları).

### Hata 1 — `__slots__` ihlali (kesin çöker)
```python
snip._module = mod      # AttributeError
```
`schema.Snippet` `__slots__` kullanıyor, `_module` orada yok. Ama modül referansı
CANLI KALMALI: `run` fonksiyonunun global'leri o modüle bağlı, çöp toplanırsa
snippet çalışırken patlar.

**Çözüm:** `registry.py`'de modül düzeyinde `_MODULES = []` listesi tut, `_MODULES.append(mod)`
yap, `free_props()`/yeniden yüklemede temizle. (`__slots__`'a `_module` eklemek de olur
ama schema'yı bpy/registry detayından uzak tutmak daha temiz.)

### Hata 2 — çakışma dalında `None.origin`
```python
if snip.id in found:
    ERRORS.append(... % (snip.id, found[snip.id].origin, snip.origin))   # found[...] None olabilir
    found[snip.id] = None
    continue
if snip.id in found and found[snip.id] is None:    # ← ERİŞİLEMEZ, ölü kod
    continue
```
Üçüncü dosya aynı id'yi verirse `found[snip.id]` zaten `None`'dır → `AttributeError`.
İkinci `if` bloğu hiç çalışmaz.

**Çözüm:** tek dalda topla —
```python
prev = found.get(snip.id, _MISSING)
if prev is not _MISSING:
    where = prev.origin if prev is not None else "(önceki çakışan dosyalar)"
    ERRORS.append("id ÇAKIŞMASI %r: %s  ve  %s" % (snip.id, where, snip.origin))
    found[snip.id] = None
    sys.modules.pop(modname, None)
    continue
```

---

## 7. İş durumu

§7'nin 1–8. maddeleri tamamlandı: taşıma, hata düzeltmeleri, `__init__.py`
(reload kalıbı dahil), `ui.py` (`PR_OT_run` / `PR_OT_reload` / `PR_PT_main` +
üretilen kategori panelleri + kırmızı hata satırları), `prefs.py`
(`AddonPreferences` + klasör ekle/çıkar), 3 yerleşik örnek, README, `.gitignore`,
ilk commit.

9. madde de doğrulandı — canlı Blender 5.2.0 LTS'te (MCP), `sys.path`'e `addons`
eklenip elle `register()` çağrılarak. Ölçülen: 3 snippet, 0 hata, iki kategori
paneli, `Scene.param_runner` prop grubu kuruldu, `scene.report` operatörü
`FINISHED` döndü ve sahneyi değiştirmedi, geçersiz id düzgün `ERROR` verdi.
Panel N-kenar çubuğunda `Param` sekmesinde göründü.

**Kalan tek şey — KALICI KURULUM:** yukarıdaki kayıt geçiciydi, Blender kapanınca
gider. §3'teki Script Directory adımı henüz yapılmadı; bu bir kullanıcı tercihi
değişikliği olduğu için kullanıcının onayına bırakıldı.

### Sonradan eklenen tasarım kararı

**Parametresi geçersiz snippet hiç yüklenmez.** Önce yalnız bozuk parametre
düşürülüyordu; snippet panelde görünüyor, tıklanınca `P.<param>` → `AttributeError`
veriyordu. Bunu `tests/smoke.py` [4] yakaladı. Aynı sebeple `_validate_param`
artık değer "onarmıyor" (min/max takası, default zorlaması kaldırıldı) — onaran bir
doğrulayıcı, kullanıcının yazdığından başka bir aracı sessizce panele koyar.
Tek istisna: enum'da `default` hiç yazılmamışsa ilk item alınır.

## 8. Sonraki adım (bu repo bittikten sonra, ORADA yapılacak)

> Devir dosyası yazıldı: **`F:\PROGRAMCILIK\blenderClaude\HANDOFF_param_runner_snippets.md`**
> — snippet sözleşmesinin tamamını, doğrulanmış/doğrulanmamış olguları ve
> `import_layout`'taki `clear=True` yıkıcılık uyarısını taşıyor. Oradan devam edilecek.

`blenderClaude` reposunda `blender_snippets/` paketi:
`_pack.py` + `flatten`, `import_layout`, `serve/stop_serve`, `rebuild`, `summary`,
`cut_optimizer.run` için genelleştirilmiş snippet'ler. İmzalar zaten okundu:

```
kit.flatten(gap=60.0, y0=-700.0, sort=True, clear=True)
kit.import_layout(path=None, clear=True, context=True, plan=True, data=None,
                  dest_coll=None, prefix="", deco=None)
kit.serve(port=9877) / kit.stop_serve() / kit.live_status() / kit.summary()
cut_optimizer.run(source="auto", offset_mm=(0,0,0), clear=True, cfg=None, ...)
cut_optimizer.optimize(source="auto", stock=None, cfg=None)
```

`blenderClaude/AGENTS.md` kuralı: parça kimliğini yalnız `kit` üretir; snippet'ler
yeniden adlandırma yapmayacak.

---

## 9. Tekrar tartışılmasın diye — verilmiş kararlar

| Karar | Gerekçe |
|---|---|
| Ayrı repo, jenerik motor | Kullanıcı istedi; addon hiçbir projeye bağlı olmamalı |
| Script Directory, kopyalama yok | Addon repoda kalsın, git + yerinde düzenleme sürsün |
| Legacy `bl_info`, extension manifest değil | 5.2'de desteği canlı Blender'da doğrulandı; daha az sürtünme |
| Ayarlar `Scene` üzerinde | `.blend` ile kaydedilir; dosyayı açınca son değerler yerinde |
| `run(P, ctx)` fonksiyonu tercih, `code` metni yedek | Gerçek fonksiyon = linting/traceback; `code` = MCP'den hızlı yapıştırma |
| Doğrulama hata fırlatmaz, toplar | Tek bozuk snippet kütüphaneyi düşürmesin |
| `schema.py` bpy'siz | Blender'sız test |
| Export kopyası yok, kaynak = yüklenen klasör | Bayat export = Blender'ın eski kodu sessizce çalıştırması |
| Parametresi bozuk snippet hiç yüklenmez | Yarım çalışan araç, olmayan araçtan kötü |
