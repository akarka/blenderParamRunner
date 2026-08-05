# HANDOFF — tüketici tarafından geri bildirim (blenderClaude → Param Runner)

Bu dosya `F:\PROGRAMCILIK\blenderClaude` oturumundan geliyor. Param Runner orada
**gerçek bir işte kullanıldı**: dolap hattı için bir snippet paketi yazıldı, Blender'da
kuruldu ve çalıştırıldı. Aşağısı o kullanımdan çıkan bulgular ve bu reponun
toparlanması için istenenler.

**Bu oturumda Param Runner'ın kaynağı incelenmedi** (kullanıcı istemedi). Aşağıdaki
"ölçüldü" işaretli maddeler canlı Blender'da fiilen gözlendi; geri kalanı öneridir ve
kodu açan oturumun doğrulaması gerekir.

---

## 1. Tüketici tarafının son hali

`blenderClaude` reposu `master`'da, 6 commit eklendi. İlgili kısım:

```
F:\PROGRAMCILIK\blenderClaude\blender_snippets\      ← Param Runner snippet paketi
├── _pack.py            PACK = {"name":"cabinet", "sys_path":[<repo kökü>]}
├── import_layout.py    cabinet.import_layout   — Dolap ▸ Planı İçe Aktar
├── clear_scene.py      cabinet.clear_scene     — Dolap ▸ Her Şeyi Sil
└── NOTES.md            bulgular (açık madde kalmadı)
```

Dökümantasyon `SYSTEM.md §10`'da; mimari sınır orada da yazılı.

**`sys_path` mutlak yol değil**, `_pack.py` içinde `__file__`'dan türetiliyor. Repo
taşınsa/klonlansa da çalışır. Param Runner'ın dökümanı mutlak yol öneriyorsa
güncellenmeli — makinede iki checkout varsa mutlak yol sessizce yanlış kopyayı
import ettirir.

### Bağımlılık yüzeyi dar — böyle kalsın

Snippet'ler eklentinin **hiçbir iç API'sini** kullanmıyor. Tek bağ:

- modül düzeyinde `SNIPPET` sözlüğü
- `def run(P, ctx)` (ya da `SNIPPET["code"]`)
- `_pack.py` içindeki `PACK`

`registry`/`prefs`/`ui` içinde ne olursa olsun paket kırılmaz. Bu sözleşme kırılırsa
tüketici tarafı kırılır — sürüm notu gerektiren tek yüzey burası.

---

## 2. Gerçek kullanımda çıkan bulgular

### 2.1 ☠️ Yıkıcı snippet için onay yok — en önemli madde

**Ölçüldü.** `PR_OT_run` yalnız `execute()` tanımlıyor, `invoke()` yok → operatör
düğmeye basıldığı an çalışıyor, **onay diyaloğu yok**. "Sahneyi tamamen temizle" gibi
bir düğme için bu tek tıkla iş kaybı demek.

Tüketici tarafında şöyle çözüldü (`clear_scene.py`): snippet'e `onay` adında bir bool
parametre kondu, gövde işaretli değilse `RuntimeError` atıyor, iş bitince kutuyu
kendi kendine geri kapatıyor.

**Bu bir geçici çözüm, doğru yeri burası değil.** Her yıkıcı snippet aynı kalıbı
yeniden yazacak ve biri unutacak. Öneri — şemaya bildirim ekle:

```python
SNIPPET = { "id": "...", "confirm": "Sahnedeki her şey silinecek. Devam?" , ... }
```

Operatör `invoke()` tanımlar ve `confirm` doluysa
`context.window_manager.invoke_confirm(self, event)` ile sorar. Jenerik, motora ait,
tek yerde. (`invoke_confirm`'ün bu Blender sürümündeki imzası **doğrulanmadı** —
5.2'de `invoke_confirm(self, event)` ya da mesajlı bir varyant olabilir, açan oturum
API dökümanından baksın.)

Not: şu anki davranış aslında **belgelenebilir bir tercih** de olabilir ("motor sormaz,
snippet sorumludur"). O zaman da README'de açıkça yazmalı — çünkü sessizce yıkıcı bir
düğme üretmek mümkün.

### 2.2 Eklenti "kurulu" görünüyordu ama etkin değildi

**Ölçüldü.** Panel çalışıyordu (N ▸ Param sekmesi vardı, `Scene.param_runner` kuruluydu)
ama `bpy.context.preferences.addons` içinde `param_runner` girdisi **yoktu**. Sonuç:

- `prefs.get()` → `None`
- dolayısıyla Tercihler'den **snippet klasörü eklemek mümkün değildi**
- `addon_utils` uyarı basıyordu: *"found module but without `__addon_enabled__` field"*

Sebep: sınıflar elle `register()` ile kaydedilmiş, eklenti hiç etkinleştirilmemişti.
Çözüm:

```python
param_runner.unregister()                       # elle kaydı geri al
# sys.modules'ten param_runner* temizle
addon_utils.enable("param_runner", default_set=True, persistent=True)
```

**İstenen:** README'deki kurulum adımları yalnız "Script Directory ekle" demesin;
**Tercihler ▸ Eklentiler'den etkinleştir** adımı da açıkça yazsın, ve "panel görünüyor
ama klasör ekleyemiyorum" belirtisi teşhis notu olarak dursun. Geliştirirken elle
`register()` çağırmak bu yarı-kurulu duruma sokuyor.

### 2.3 Panelde etiketler kırpılıyor

N-kenar çubuğu dar; `Önce sahneyi te…`, `Evet, sahnedeki h…`, `Sıralı Yeniden Adl…`
şeklinde kesiliyordu (kullanıcının ekran görüntüsüyle sabit).

Tüketici tarafı etiketleri kısaltarak geçici olarak çözdü (tam metin `description`'da,
tooltip'te duruyor). **Asıl çözüm burada olabilir:** `use_property_split`, uzun etiket
için iki satırlı yerleşim, ya da etiketi üstte tam genişlikte çizmek. En azından
"etiketi kısa tut, açıklamayı `description`'a yaz" kuralı README'ye yazılmalı.

### 2.4 Çalıştığı doğrulanan kısımlar

Bunlar canlı Blender'da fiilen gözlendi, tekrar sınamaya gerek yok:

- Dinamik `PropertyGroup` üretimi ve `Scene` üzerinde saklanması
- `enum`, `path`, `bool`, `float`, `string`, `int` tipleri; `unit:"LENGTH"` panelde `1 m`
- Kategori alt-panelleri, açık/kapalı durumun korunması
- **Yeniden Yükle** döngüsü: snippet dosyasını düzenle → yenile → yeni parametreler geldi
- Hata yüzeyi: snippet içindeki istisna yutulmuyor; panelde özet, konsolda
  **gerçek dosya:satır** traceback (ör. `clear_scene.py:31`) — teşhis için çok iyi
- 5 snippet / 0 hata ile indeksleme; `cabinet.*` ve yerleşik `object.*`/`scene.*` bir arada

---

## 3. Bu reponun toparlanması için istenenler

1. **`HANDOFF.md` bayat.** Açılış dosyasıydı; "bilinen hatalar" bölümündeki iki madde
   (`__slots__` ihlali, çakışma dalında `None.origin`) düzeltildi, kalan iş listesi
   tamamlandı. Ya mimari/karar dökümanına dönüştürülüp adı değiştirilmeli, ya
   README'ye katlanıp silinmeli. Bayat handoff, sonraki oturumu yanlış yönlendirir.
2. **README tek giriş kapısı olsun:** kurulum (Script Directory **+ etkinleştir**),
   snippet sözleşmesi, iki gövde biçimi, parametre tipleri, indeksleme kuralları,
   düzenle→yenile döngüsü, ve yıkıcı snippet politikası (§2.1 hangi yolu seçerse).
3. **Sınır cümlesi README'de dursun:** *"Eklenti jeneriktir; hiçbir projeyi bilmez.
   Projeye özgü snippet'ler dışarıdan, `_pack.py` bildiren klasörlerden gelir."*
   Bu, `blenderClaude/AGENTS.md` ve `SYSTEM.md §10`'da karşılıklı olarak yazılı.
4. **`schema.py` bpy'siz kalmalı.** Tüketici tarafı bu sayede paketi Blender açmadan
   doğruluyor (snippet sözlüğü + `run()` gövdesindeki `kit.*` adları AST ile denetlendi).
   İçine `import bpy` girerse o denetim ölür.
5. İndeksleme kuralları korunmalı: aynı `id`'yi iki dosya verirse **ikisi de düşer**,
   sessiz "son yüklenen kazanır" yok; geçersiz parametreli snippet hiç yüklenmez;
   doğrulama exception atmaz, hatalar panelde listelenir. Kullanıcının açık şartıydı.

---

## 4. Sırada ne var (tüketici tarafında bekleyen)

`blenderClaude` paketine eklenmeyi bekleyen snippet'ler — imzaları doğrulanmış durumda:

```
kit.flatten(gap=60.0, y0=-700.0, sort=True, clear=True)
kit.serve(port=9877) / kit.stop_serve() / kit.live_status() / kit.summary()
kit.lock() / kit.unlock() / kit.lock_status()          # bu oturumda eklendi
cut_optimizer.run(source="auto", offset_mm=(0,0,0), clear=True, cfg=None, ...)
```

Bunlar oraya yazılacak, buraya değil. Ama §2.1'in sonucu ikisini de etkiler:
`clear_scene` gibi yıkıcı olanlar motorun onay mekanizmasını kullanacaksa, önce o
mekanizma burada olmalı.
