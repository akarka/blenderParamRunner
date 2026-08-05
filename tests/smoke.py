"""Blender'sız duman testi:  python tests/smoke.py

`bpy` sahte bir modülle değiştirilir ve addon baştan sona register/unregister
edilir. Blender açmadan yakalananlar: snippet doğrulama, id çakışması, indeks
sırası, panel sınıfı üretimi, modül ömrü, kayıt/silme dengesi.

Yakalayamaz: gerçek `bpy.props` kısıtları, panel yerleşimi, snippet gövdelerinin
sahnede ne yaptığı. Onlar için Blender'da çalıştır (bkz. README).
"""

import os
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ADDONS = os.path.join(os.path.dirname(HERE), "addons")


# ---- bpy stub ------------------------------------------------------------
# Amaç sadakat değil, addon'un kod yollarının çalışması. Property'ler işaretçi
# döndürür; önemli olan hangi tipin hangi argümanlarla istendiği değil, kurulum
# akışının hatasız yürümesi.

def _install_bpy_stub():
    def prop(**kw):
        return ("PROP", kw)

    props = types.ModuleType("bpy.props")
    for name in ("IntProperty", "FloatProperty", "BoolProperty", "StringProperty",
                 "EnumProperty", "FloatVectorProperty", "PointerProperty",
                 "CollectionProperty"):
        setattr(props, name, prop)

    btypes = types.ModuleType("bpy.types")
    for name in ("PropertyGroup", "Panel", "Operator", "AddonPreferences", "Scene"):
        setattr(btypes, name, type(name, (), {}))

    registered = []
    utils = types.ModuleType("bpy.utils")
    utils.register_class = registered.append
    utils.unregister_class = registered.remove

    path = types.ModuleType("bpy.path")
    path.abspath = lambda p: p

    bpy = types.ModuleType("bpy")
    bpy.props, bpy.types, bpy.utils, bpy.path = props, btypes, utils, path
    bpy.context = types.SimpleNamespace(preferences=types.SimpleNamespace(addons={}))

    for name, mod in (("bpy", bpy), ("bpy.props", props), ("bpy.types", btypes),
                      ("bpy.utils", utils), ("bpy.path", path)):
        sys.modules[name] = mod
    return registered


def check(label, got, want):
    status = "ok  " if got == want else "HATA"
    print("  %s %-38s %r%s" % (status, label, got, "" if got == want else "  (beklenen %r)" % (want,)))
    return got == want


def main():
    if hasattr(sys.stdout, "reconfigure"):     # Windows konsolu cp1252 olabilir
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    registered = _install_bpy_stub()
    sys.path.insert(0, ADDONS)
    import param_runner as pr

    ok = True
    builtin = os.path.join(ADDONS, "param_runner", "snippets")

    print("\n[1] yerleşik snippet'ler yükleniyor")
    pr.register()
    for s in pr.registry.ORDERED:
        print("      %-24s %-8s params=%d  gövde=%s"
              % (s.id, s.category, len(s.params), "run()" if s.func else "code"))
    for err in pr.registry.ERRORS:
        print("      ! %s" % err.replace("\n", " | "))
    ok &= check("snippet sayısı", len(pr.registry.INDEX), 3)
    ok &= check("hata sayısı", len(pr.registry.ERRORS), 0)
    ok &= check("kategori paneli", len(pr.ui._CATEGORY_PANELS), 2)

    print("\n[2] modül ömrü — run()'ın global'leri canlı mı")
    import gc
    gc.collect()
    snip = pr.registry.INDEX["object.grid_array"]
    ok &= check("_MODULES canlı", len(pr.registry._MODULES), 3)
    ok &= check("func.__globals__ dolu", "SNIPPET" in snip.func.__globals__, True)

    print("\n[3] id çakışması — aynı id'yi üç dosya veriyor")
    tmp = tempfile.mkdtemp(prefix="param_runner_test_")
    for i in (1, 2, 3):
        with open(os.path.join(tmp, "dup%d.py" % i), "w", encoding="utf-8") as fh:
            fh.write('SNIPPET = {"id": "x.dup", "label": "D%d", "code": "result = 1"}\n' % i)

    pr.registry.free_props()
    pr.registry.discover([builtin, tmp])
    for err in pr.registry.ERRORS:
        print("      ! %s" % err.replace("\n", " | "))
    # Üçüncü dosya, önceki değeri zaten None ("zehirli") olan bir id'yi verir:
    # sentinel olmadan burada AttributeError patlardı.
    ok &= check("çakışan id indekste yok", "x.dup" in pr.registry.INDEX, False)
    ok &= check("çakışma hatası sayısı", len(pr.registry.ERRORS), 2)
    ok &= check("sağlam snippet'ler duruyor", len(pr.registry.INDEX), 3)

    print("\n[4] geçersiz snippet'ler tek tek düşer, kütüphaneyi düşürmez")
    bad = tempfile.mkdtemp(prefix="param_runner_bad_")
    cases = {
        "no_id.py": 'SNIPPET = {"label": "id yok", "code": "result = 1"}',
        "bad_id.py": 'SNIPPET = {"id": "Buyuk.Harf", "code": "result = 1"}',
        "no_body.py": 'SNIPPET = {"id": "x.bos"}',
        "bad_param.py": ('SNIPPET = {"id": "x.p", "code": "result = 1",'
                         ' "params": [{"id": "1kotu", "type": "int"}]}'),
        "bad_enum.py": ('SNIPPET = {"id": "x.e", "code": "result = 1",'
                        ' "params": [{"id": "m", "type": "enum", "items": []}]}'),
        "boom.py": 'raise RuntimeError("içe aktarırken patlar")',
        "_skipped.py": 'SNIPPET = {"id": "x.skip", "code": "result = 1"}',
    }
    for fname, body in cases.items():
        with open(os.path.join(bad, fname), "w", encoding="utf-8") as fh:
            fh.write(body + "\n")

    pr.registry.discover([builtin, bad])
    ok &= check("sağlam snippet'ler duruyor", len(pr.registry.INDEX), 3)
    ok &= check("her bozuk dosya raporlandı", len(pr.registry.ERRORS) >= 6, True)
    ok &= check("_ ile başlayan atlandı", "x.skip" in pr.registry.INDEX, False)

    print("\n[5] confirm alanı — yıkıcı snippet onayı")
    from param_runner import schema
    cases = [
        ("yok", {"id": "c.a", "code": "x=1"}, None),
        ("True -> varsayılan metin", {"id": "c.b", "label": "Sil", "code": "x=1", "confirm": True},
         schema.DEFAULT_CONFIRM % "Sil"),
        ("metin", {"id": "c.c", "code": "x=1", "confirm": "Emin misin?"}, "Emin misin?"),
        ("False -> sormaz", {"id": "c.d", "code": "x=1", "confirm": False}, None),
        ("boş metin -> varsayılan", {"id": "c.e", "label": "Z", "code": "x=1", "confirm": "  "},
         schema.DEFAULT_CONFIRM % "Z"),
    ]
    for label, raw, want in cases:
        snip, errs = schema.validate(raw)
        ok &= check("confirm %s" % label, (snip.confirm if snip else "SNIPPET YOK"), want)
        ok &= check("confirm %s (hatasız)" % label, errs, [])

    snip, errs = schema.validate({"id": "c.f", "code": "x=1", "confirm": 42})
    ok &= check("confirm geçersiz tip raporlandı", len(errs), 1)

    print("\n[6] kayıt/silme dengesi")
    pr.registry.build_props()
    pr.ui.sync_panels()
    pr.unregister()
    ok &= check("kayıtlı sınıf kalmadı", len(registered), 0)

    print("\n%s\n" % ("TÜMÜ GEÇTİ" if ok else "BAŞARISIZ"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
