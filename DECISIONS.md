# Kararlar — Param Runner

Bu dosya **neden** böyle yapıldığını tutar. Nasıl kullanılacağı [README.md](README.md)'de;
burada yalnız tekrar tartışılmasın diye kayda geçirilmiş kararlar ve gerekçeleri var.

Geçmişi: repo `F:\PROGRAMCILIK\blenderClaude` oturumunda açıldı, açılış devir dosyası
olarak `HANDOFF.md` yazıldı. Oradaki iş listesi bitti ve bilinen hatalar düzeltildi;
dosya bayat bir devir belgesi olarak kalmasın diye karar dökümanına dönüştürüldü.

---

## 1. Amaç

Kullanıcı, Claude'un Blender'da MCP üzerinden çalıştırdığı tek seferlik Python
kodlarından bıktı. İstenen: **o kodların parametrik, kalıcı, tıklanabilir UI'ya
dönüşmesi.**

Kullanıcının iki şartı, kendi sözleriyle:

1. **"itemleri çok net indexlemek gerekir"** → her snippet'in kanonik, benzersiz,
   biçimi dar bir `id`'si olacak; çakışma sessizce çözülmeyecek, hata olarak
   raporlanacak. Bu şart mimarinin merkezinde, süs değil.
2. **"belki biraz generalize edilmiş hallere getirilebilir"** → snippet'ler
   "gap=60 ile flatten çalıştır" gibi tek seferlik değil, parametreleri açığa
   çıkarılmış genel araçlar olacak.

## 2. Neden ayrı repo

Kullanıcı açıkça istedi ("başka bir repo açalım bu addon için"). Sonuç mimari:

- **Bu repo = jenerik snippet motoru.** Hiçbir projeye bağlı değil.
- **Projeye özgü kodlar = snippet paketi.** Dışarıdan bir klasör olarak yüklenir.

Bu ayrım korunmalı. Eklentiye `import blender_cabinet_kit` girerse tasarım bozulmuş
demektir. Sınır karşılıklı olarak `blenderClaude/AGENTS.md` ve `SYSTEM.md §10`'da da
yazılı.

---

## 3. Doğrulanmış ortam

Tahmin değil — canlı Blender'a sorularak ölçüldü.

| Şey | Değer |
|---|---|
| Blender | **5.2.0 LTS** |
| Legacy `bl_info` addon desteği | **VAR** — `addon_utils.module_bl_info` mevcut; extension manifest'e geçmek zorunlu değil |
| `bpy.utils.script_paths(subdir="addons")` | boş liste |
| User scripts kökü | `C:\Users\rekorz\AppData\Roaming\Blender Foundation\Blender\5.2\scripts` |
| MCP bağlantısı | `localhost:9876` |
| `invoke_confirm` imzası | `(operator, event, title="", message="", confirm_text="", icon='NONE', ...)` |

### Kurulum yolu

Eklenti Blender'ın addons klasörüne **kopyalanmaz** — kopyalanırsa `__file__` repo
dışına düşer, git takibi ve yerinde düzenleme biter. Bunun yerine repo kökü
**Script Directory** olarak eklenir, paket `addons/param_runner/` altında durur
(Blender bir script dizininde eklentileri yalnız `addons/` içinde arar).

#### Export kopyası tartışıldı ve reddedildi

"`addons/param_runner` bir export klasörü olsun, kaynak ayrı dursun" fikri gündeme
geldi, sonra bırakıldı. Gerekçe: Blender'ın yüklediği ile düzenlenen dosya ayrılırsa
**export bayatladığında Blender eski kodu sessizce çalıştırır** — hata vermez, yanlış
sonuç verir. Kaynak = yüklenen klasör olduğunda bu sınıf hata mümkün değil. Addon dışı
dosyalar (`tests/`) repo kökünde durur, addon klasörü zaten temiz kalır.

Dağıtılabilir `.zip` üretmek ayrı bir ihtiyaç; gerekirse `build.py` sonradan eklenir
ve günlük döngünün ortasında durmaz.

---

## 4. Kararlar tablosu

| Karar | Gerekçe |
|---|---|
| Ayrı repo, jenerik motor | Kullanıcı istedi; eklenti hiçbir projeye bağlı olmamalı |
| Script Directory, kopyalama yok | Addon repoda kalsın, git + yerinde düzenleme sürsün |
| Export kopyası yok, kaynak = yüklenen klasör | Bayat export = Blender'ın eski kodu sessizce çalıştırması |
| Legacy `bl_info`, extension manifest değil | 5.2'de desteği canlı doğrulandı; daha az sürtünme |
| Ayarlar `Scene` üzerinde | `.blend` ile kaydedilir; dosyayı açınca son değerler yerinde |
| Snippet klasörü listesi `AddonPreferences`'ta | Kütüphane kullanıcıya ait, sahneye değil |
| `run(P, ctx)` tercih, `code` metni yedek | Gerçek fonksiyon = linting/traceback; `code` = MCP'den hızlı yapıştırma |
| Doğrulama hata fırlatmaz, toplar | Tek bozuk snippet kütüphaneyi düşürmesin |
| Parametresi bozuk snippet hiç yüklenmez | Yarım çalışan araç, olmayan araçtan kötü |
| Doğrulayıcı değer onarmaz | Onaran doğrulayıcı, yazılandan başka bir aracı sessizce panele koyar |
| `id` çakışmasında ikisi de düşer | Kullanıcının açık şartı; "son yüklenen kazanır" sessiz bir seçimdir |
| Onay (`confirm`) motorda, snippet'te değil | Snippet başına yazılsa biri unutur → tek tıkla iş kaybı |
| Tek jenerik `PR_OT_run` operatörü | Snippet başına operatör = her taramada onlarca sınıf kaydı; indeks zaten `id` ile tekil |
| Kategori alt-panelleri çalışma anında üretilir | Gerçek `Panel` sınıfı olunca açık/kapalı durumu Blender'ın kendisi hatırlar |
| Alt modül reload'u `register()` içinde | `addon_utils` yalnız `__init__.py` mtime'ı değişince reload eder (ölçüldü) |
| `schema.py` bpy'siz | Blender'sız test; tüketici taraf paketi Blender açmadan doğruluyor |

---

## 5. Sonradan öğrenilenler

Gerçek kullanımda ortaya çıkıp düzeltilenler. Kaynak: `HANDOFF_from_cabinet.md`
(tüketici tarafın — `blenderClaude` — geri bildirimi) ve canlı ölçümler.

### 5.1 Yıkıcı snippet'e onay yoktu

`PR_OT_run` yalnız `execute()` tanımlıyordu → düğmeye basıldığı an çalışıyordu.
"Sahneyi temizle" gibi bir araç için tek tıkla iş kaybı. Tüketici taraf snippet'e
`onay` bool'u koyup gövdede `RuntimeError` atarak geçici çözmüştü.

Çözüm motora alındı: `SNIPPET["confirm"]` + operatörde `invoke()`. Bkz. README.

### 5.2 Elle `register()` yarı-kurulu durum yaratıyor

Sınıflar elle kaydedilince panel çalışıyor ama `preferences.addons` içinde girdi
olmadığı için `prefs.get()` `None` dönüyor → snippet klasörü eklenemiyor.
Teşhis tablosu README'ye kondu.

### 5.3 `addon_disable` snippet klasörü listesini siliyor

`default_set=True` ile çalıştığı için eklenti girdisini `preferences.addons`'tan
kaldırıyor; ona bağlı `AddonPreferences` verisi de gidiyor. Bu oturumda fiilen
yaşandı — kullanıcının eklediği `blender_snippets` klasörü silindi, geri konuldu.
README'ye uyarı olarak yazıldı.

### 5.4 Reload döngüsü modül düzeyinde yetmiyordu

`__init__.py` gövdesindeki `importlib.reload` yalnız `__init__` yeniden
çalıştırılırsa devreye giriyor; `addon_utils` ise paketi ancak `__init__.py`'nin
mtime'ı değiştiyse reload ediyor. Yani sadece `ui.py` düzenlenip Tercihler'den
kapat-aç yapıldığında hiçbir şey tazelenmiyordu (ölçüldü). Döngü `register()`
içine alındı.

### 5.5 Dar panelde etiketler kırpılıyordu

`use_property_split` etiketi sol sütuna sıkıştırdığı için uzun etiketler
`Önce sahneyi te…` diye kesiliyordu. 16 karakteri aşan etiketler artık kendi
satırında tam genişlikte çiziliyor; ayrıca "etiket kısa, ayrıntı `description`'a"
kuralı README'ye yazıldı.

---

## 6. Sınanmamış kalanlar

- Yerleşik `object.grid_array` ve `object.rename_sequence` snippet'leri gerçek
  sahnede hiç çalıştırılmadı. Kullanıcının sahnesi kaydedilmemiş 58 objelik canlı
  bir çalışma olduğu için bilerek denenmedi; ikisi de obje çoğaltıp adlandırıyor.
- `confirm` penceresi kod yolundan doğrulandı (`invoke` mevcut, imza canlı Blender'dan
  okundu) ama kullanıcının ekranında fiilen açılıp kapandığı görülmedi.

## 7. Tüketici taraf

`blenderClaude` reposundaki `blender_snippets/` paketi bu motorun ilk gerçek
tüketicisi: `cabinet.import_layout`, `cabinet.clear_scene`. Sıradaki snippet'ler ve
`kit` imzaları oradaki `HANDOFF_param_runner_snippets.md` ile `NOTES.md`'de.

Kural: **parça kimliğini yalnız `kit` üretir; snippet'ler yeniden adlandırma yapmaz.**
