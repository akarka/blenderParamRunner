"""Snippet keşfi, indeksi, bpy.props üretimi ve çalıştırma.

Akış:
    klasörler -> .py dosyaları -> SNIPPET sözlüğü -> schema.validate -> Snippet
              -> PropertyGroup sınıfı (her snippet için) -> Scene'e tek kök pointer

Kritik nokta (Blender tuzağı): PropertyGroup sınıfları ÇALIŞMA ANINDA `type()` ile
üretilir, çünkü alanlar snippet'ten gelir. Üretilen her sınıf `bpy.utils.register_class`
ile kaydedilmeli ve yeniden yüklemede TERS sırayla silinmeli — yoksa Blender'da
"already registered" ve öksüz RNA sınıfları kalır.
"""

import os
import sys
import importlib.util
import traceback

import bpy

from . import schema


# ---- durum ---------------------------------------------------------------
# Modül reload'undan sağ çıkması gerekmeyen, register/unregister ile yönetilen durum.
INDEX = {}          # snippet_id -> Snippet   (kanonik indeks)
ORDERED = []        # panel sırasıyla Snippet listesi
ERRORS = []         # yükleme sırasında biriken insan-okur hatalar
_PG_CLASSES = []    # üretilmiş PropertyGroup sınıfları (kayıt sırasıyla)
_ROOT_CLASS = None  # hepsini tutan kök PropertyGroup

# Yüklenmiş snippet modülleri. Snippet nesnesine bağlanamaz (`__slots__`), ama
# referans CANLI KALMALI: `run` fonksiyonunun __globals__'ı bu modülün sözlüğü;
# modül çöp toplanırsa global'ler None'lanır ve snippet çalışırken patlar.
_MODULES = []

_MISSING = object()   # `None` gerçek bir değer (= zehirli id), sentinel ayrı olmalı


def categories():
    """[(kategori, [Snippet, ...]), ...] — panel sırasında."""
    out, seen = [], {}
    for s in ORDERED:
        if s.category not in seen:
            seen[s.category] = []
            out.append((s.category, seen[s.category]))
        seen[s.category].append(s)
    return out


# ---- keşif ---------------------------------------------------------------

def _load_module(path, modname):
    """Tek bir .py dosyasını sys.modules'ü kirletmeden yükler."""
    spec = importlib.util.spec_from_file_location(modname, path)
    if spec is None or spec.loader is None:
        raise ImportError("spec kurulamadı: %s" % path)
    mod = importlib.util.module_from_spec(spec)
    # Paket içi göreli olmayan import'lar için modülün kendisi sys.modules'te
    # görünmeli (dataclass/pickle gibi şeyler bunu bekler); iş bitince silinir.
    sys.modules[modname] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception:
        sys.modules.pop(modname, None)
        raise
    return mod


def _read_pack(folder):
    """Klasörde `_pack.py` varsa oku: {"name": ..., "sys_path": [...]}.

    `sys_path`, snippet'lerin import edeceği harici proje klasörleri içindir
    (ör. blenderClaude kökü) — addon'un kendisi hiçbir projeye bağlı değil.
    """
    meta = {"name": os.path.basename(folder.rstrip("\\/")), "sys_path": []}
    pf = os.path.join(folder, "_pack.py")
    if os.path.isfile(pf):
        try:
            mod = _load_module(pf, "param_runner_pack_%d" % abs(hash(folder)))
            got = getattr(mod, "PACK", None)
            if isinstance(got, dict):
                meta["name"] = str(got.get("name") or meta["name"])
                sp = got.get("sys_path") or []
                meta["sys_path"] = [str(x) for x in sp] if isinstance(sp, (list, tuple)) else []
            sys.modules.pop(mod.__name__, None)
        except Exception:
            ERRORS.append("%s: _pack.py okunamadı\n%s" % (pf, traceback.format_exc(limit=2)))
    return meta


def _scan_folder(folder, found):
    if not os.path.isdir(folder):
        ERRORS.append("Snippet klasörü yok: %s" % folder)
        return

    meta = _read_pack(folder)
    # Paketin kendi klasörü + bildirdiği yollar import edilebilir olsun.
    for extra in [folder] + meta["sys_path"]:
        if extra and os.path.isdir(extra) and extra not in sys.path:
            sys.path.insert(0, extra)

    for fname in sorted(os.listdir(folder)):
        if not fname.endswith(".py") or fname.startswith("_"):
            continue
        path = os.path.join(folder, fname)
        modname = "param_runner_snip_%s_%s" % (abs(hash(folder)), fname[:-3])
        try:
            mod = _load_module(path, modname)
        except Exception:
            ERRORS.append("%s: yüklenemedi\n%s" % (path, traceback.format_exc(limit=3)))
            continue

        raw = getattr(mod, "SNIPPET", None)
        if raw is None:
            ERRORS.append("%s: SNIPPET tanımı yok (atlandı)" % path)
            sys.modules.pop(modname, None)
            continue

        snip, errs = schema.validate(raw, origin=path, func=getattr(mod, "run", None),
                                     pack=meta["name"])
        ERRORS.extend(errs)
        if snip is None:
            sys.modules.pop(modname, None)
            continue

        # ---- indeksin kalbi: çakışma sessizce kazanana bırakılmaz ----
        # `found[id]` üç durumda olabilir: yok / Snippet / None(=zehirli, daha önce
        # çakıştı). Üçüncü dosya aynı id'yi verirse önceki zaten None olacağından
        # `.origin` okunamaz — bu yüzden tek dalda, sentinel ile ayrıştırılıyor.
        prev = found.get(snip.id, _MISSING)
        if prev is not _MISSING:
            where = prev.origin if prev is not None else "(önceki çakışan dosyalar)"
            ERRORS.append(
                "id ÇAKIŞMASI %r — hiçbiri yüklenmedi:\n    1) %s\n    2) %s"
                % (snip.id, where, snip.origin))
            found[snip.id] = None       # None = zehirli, hepsi düşer
            sys.modules.pop(modname, None)
            continue

        found[snip.id] = snip
        # sys.modules'ü kirletmeden modülü canlı tut (bkz. _MODULES).
        sys.modules.pop(modname, None)
        _MODULES.append(mod)


def discover(folders):
    """Verilen klasörleri tarar, INDEX/ORDERED/ERRORS'u yeniden kurar."""
    INDEX.clear()
    del ORDERED[:]
    del ERRORS[:]
    # Eski modülleri bırak: karşılık gelen snippet'ler de bu satırda düştü.
    del _MODULES[:]

    found = {}
    for folder in folders:
        _scan_folder(os.path.abspath(bpy.path.abspath(folder)), found)

    for sid, snip in found.items():
        if snip is not None:
            INDEX[sid] = snip

    ORDERED.extend(sorted(INDEX.values(), key=lambda s: (s.category.lower(), s.order, s.label.lower())))
    return len(INDEX), len(ERRORS)


# ---- param -> bpy.props --------------------------------------------------

def _bounds(p, kw):
    if p.min is not None:
        kw["min"] = p.min
    if p.max is not None:
        kw["max"] = p.max
    if p.soft_min is not None:
        kw["soft_min"] = p.soft_min
    if p.soft_max is not None:
        kw["soft_max"] = p.soft_max
    return kw


def _prop_for(p):
    """Doğrulanmış Param -> bpy.props tanımı."""
    kw = {"name": p.label, "description": p.description or ""}

    if p.type == "int":
        _bounds(p, kw)
        if p.step:
            kw["step"] = int(p.step)
        return bpy.props.IntProperty(default=int(p.default), **kw)

    if p.type == "float":
        _bounds(p, kw)
        if p.unit:
            kw["unit"] = p.unit
        if p.subtype:
            kw["subtype"] = p.subtype
        if p.step:
            kw["step"] = float(p.step)
        if p.precision is not None:
            kw["precision"] = int(p.precision)
        return bpy.props.FloatProperty(default=float(p.default), **kw)

    if p.type == "bool":
        return bpy.props.BoolProperty(default=bool(p.default), **kw)

    if p.type == "string":
        if p.subtype:
            kw["subtype"] = p.subtype
        return bpy.props.StringProperty(default=str(p.default), **kw)

    if p.type in ("path", "dir"):
        kw["subtype"] = p.subtype or ("FILE_PATH" if p.type == "path" else "DIR_PATH")
        return bpy.props.StringProperty(default=str(p.default), **kw)

    if p.type == "enum":
        return bpy.props.EnumProperty(items=list(p.items), default=p.default, **kw)

    if p.type == "vector":
        _bounds(p, kw)
        kw["subtype"] = p.subtype or "XYZ"
        if p.unit:
            kw["unit"] = p.unit
        return bpy.props.FloatVectorProperty(size=3, default=tuple(p.default), **kw)

    if p.type == "color":
        kw["subtype"] = "COLOR"
        kw.setdefault("min", 0.0)
        kw.setdefault("max", 1.0)
        return bpy.props.FloatVectorProperty(size=3, default=tuple(p.default), **kw)

    raise ValueError("kapsanmayan tip: %s" % p.type)   # schema doğruladı, buraya düşmemeli


def build_props():
    """Her snippet için bir PropertyGroup üretip kaydeder, kökü Scene'e bağlar.

    Parametreler Scene üzerinde durur → .blend ile birlikte KAYDEDİLİR; dosyayı
    yeniden açtığında son kullandığın değerler yerinde olur.
    """
    global _ROOT_CLASS
    root_anns = {}

    for snip in ORDERED:
        anns = {}
        ok = True
        for p in snip.params:
            try:
                anns[p.id] = _prop_for(p)
            except Exception as e:
                ERRORS.append("%s [%s]: %s parametresi kurulamadı: %s"
                              % (snip.origin, snip.id, p.id, e))
                ok = False
        if not ok:
            continue

        cls = type("PR_PG_" + snip.slug, (bpy.types.PropertyGroup,), {"__annotations__": anns})
        try:
            bpy.utils.register_class(cls)
        except Exception:
            ERRORS.append("%s: PropertyGroup kaydedilemedi\n%s" % (snip.id, traceback.format_exc(limit=2)))
            continue
        _PG_CLASSES.append(cls)
        root_anns[snip.slug] = bpy.props.PointerProperty(type=cls)

    _ROOT_CLASS = type("PR_PG_Root", (bpy.types.PropertyGroup,), {"__annotations__": root_anns})
    bpy.utils.register_class(_ROOT_CLASS)
    bpy.types.Scene.param_runner = bpy.props.PointerProperty(type=_ROOT_CLASS)


def free_props():
    """build_props'un yaptığı her şeyi TERS sırayla geri alır."""
    global _ROOT_CLASS
    if hasattr(bpy.types.Scene, "param_runner"):
        del bpy.types.Scene.param_runner
    if _ROOT_CLASS is not None:
        try:
            bpy.utils.unregister_class(_ROOT_CLASS)
        except Exception:
            pass
        _ROOT_CLASS = None
    for cls in reversed(_PG_CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass
    del _PG_CLASSES[:]


def group_for(scene, snip):
    """Snippet'in Scene üzerindeki ayar grubu (yoksa None)."""
    root = getattr(scene, "param_runner", None)
    return None if root is None else getattr(root, snip.slug, None)


# ---- çalıştırma ----------------------------------------------------------

class Params(object):
    """Snippet gövdesine geçen `P`. Nokta ile erişilir: `P.gap`."""

    def __init__(self, values):
        self.__dict__.update(values)

    def as_dict(self):
        return dict(self.__dict__)

    def __repr__(self):
        return "Params(%s)" % ", ".join("%s=%r" % kv for kv in sorted(self.__dict__.items()))


def collect(scene, snip):
    """Scene'deki ayarları düz sözlüğe çevirir (vector/color -> tuple)."""
    grp = group_for(scene, snip)
    out = {}
    for p in snip.params:
        if grp is None or not hasattr(grp, p.id):
            out[p.id] = p.default
            continue
        v = getattr(grp, p.id)
        out[p.id] = tuple(v) if p.type in ("vector", "color") else v
    return out


def execute(snip, ctx, params):
    """Snippet'i çalıştırır ve döndürdüğü değeri verir. İstisnayı YUTMAZ."""
    P = Params(params)
    if snip.func is not None:
        return snip.func(P, ctx)
    # `code` yolu: derlenirken gerçek dosya adı verilir → traceback doğru yeri gösterir.
    ns = {"bpy": bpy, "P": P, "ctx": ctx, "result": None,
          "__name__": "param_runner.snippet." + snip.slug, "__file__": snip.origin}
    exec(compile(snip.code, "%s:%s" % (snip.origin, snip.id), "exec"), ns)
    return ns.get("result")
