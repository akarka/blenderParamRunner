"""Snippet tanımının BİÇİMİ ve DOĞRULANMASI.

Bu dosya bilerek `bpy`'siz tutulur: snippet'ler Blender açmadan doğrulanabilsin
(bkz. tests/). Blender'a özgü çeviri (param -> bpy.props) `registry.py`'de.

Bir snippet dosyası şunu tanımlar:

    SNIPPET = {
        "id":     "mesh.grid_array",     # ZORUNLU, evrensel benzersiz anahtar
        "label":  "Izgara Dizilim",
        "category": "Mesh",
        "order":  10,
        "description": "Aktif objeyi X/Y ızgarasında çoğaltır.",
        "confirm": "Sahnedeki her şey silinecek. Devam?",   # opsiyonel; True de olur
        "params": [
            {"id": "count_x", "type": "int",  "label": "X adet", "default": 3, "min": 1, "max": 256},
            {"id": "gap",     "type": "float","label": "Boşluk",  "default": 0.1, "unit": "LENGTH"},
        ],
    }

    def run(P, ctx):                      # tercih edilen gövde
        return {"yapildi": P.count_x}

`run()` yoksa `SNIPPET["code"]` (düz metin Python) çalıştırılır — MCP'den yapıştırılan
ham kodu hızlıca parametrik hale getirmek için. İkisi de varsa `run()` kazanır.

INDEKSLEME SÖZLEŞMESİ
---------------------
`id` tek kanonik anahtardır: panelde gösterilir, operatör onunla çağrılır, ayarlar
onun slug'ıyla saklanır. Bu yüzden biçimi dar tutulur (küçük harf, nokta ayraçlı) ve
iki paket aynı id'yi verirse bu SESSİZCE kazanan seçilerek değil, hata olarak raporlanır.
"""

import re

# ---- kabul edilen tipler -------------------------------------------------
# "vector"/"color" 3 bileşenli; "path"/"dir" string ama dosya seçici ile çizilir.
PARAM_TYPES = ("int", "float", "bool", "string", "enum", "path", "dir", "vector", "color")

NUMERIC_TYPES = ("int", "float", "vector", "color")

# id biçimi: kucuk.harf.nokta_ayrac — panel başlığı değil, kalıcı anahtar.
RE_SNIPPET_ID = re.compile(r"^[a-z0-9]+(?:[._][a-z0-9]+)*$")
# param id'si doğrudan Python/bpy property adı olacak → tam bir tanımlayıcı olmalı.
RE_PARAM_ID = re.compile(r"^[a-z_][a-z0-9_]*$")

# bpy.props'a rezerve/çakışan adlar — param id'si olarak kullanılamaz.
RESERVED_PARAM_IDS = frozenset({"name", "rna_type", "bl_rna", "id_data", "items", "keys", "values"})

DEFAULT_CATEGORY = "Genel"
DEFAULT_ORDER = 100

# `"confirm": True` yazıldığında kullanılan metin. Snippet kendi metnini verebilir.
DEFAULT_CONFIRM = "'%s' çalıştırılacak. Devam edilsin mi?"


def slug(snippet_id):
    """`id` -> Python/bpy property adı. Deterministik; indeksin ikinci yüzü."""
    return snippet_id.replace(".", "_")


class Param(object):
    """Doğrulanmış tek bir parametre."""

    __slots__ = ("id", "type", "label", "description", "default", "min", "max",
                 "soft_min", "soft_max", "step", "precision", "unit", "items", "subtype")

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))

    def __repr__(self):
        return "<Param %s:%s>" % (self.id, self.type)


class Snippet(object):
    """Doğrulanmış tek bir snippet. `origin` = geldiği dosya (hata mesajları için)."""

    __slots__ = ("id", "slug", "label", "category", "order", "description",
                 "params", "func", "code", "origin", "pack", "confirm")

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))

    def __repr__(self):
        return "<Snippet %s (%d param)>" % (self.id, len(self.params or ()))

    def defaults(self):
        return {p.id: p.default for p in self.params}


# ---- doğrulama -----------------------------------------------------------
# Kural: ASLA exception fırlatma. Hataları toplayıp döndür; panel bunları kırmızı
# satır olarak gösterir. Tek bozuk snippet bütün kütüphaneyi düşürmemeli.

_DEFAULT_BY_TYPE = {
    "int": 0, "float": 0.0, "bool": False, "string": "", "enum": None,
    "path": "", "dir": "", "vector": (0.0, 0.0, 0.0), "color": (1.0, 1.0, 1.0),
}


def _validate_param(raw, where, seen):
    errs = []
    if not isinstance(raw, dict):
        return None, ["%s: parametre bir sözlük olmalı, %s geldi" % (where, type(raw).__name__)]

    pid = raw.get("id")
    if not isinstance(pid, str) or not RE_PARAM_ID.match(pid):
        return None, ["%s: geçersiz param id %r (kural: kucuk_harf_alt_tire)" % (where, pid)]
    if pid in RESERVED_PARAM_IDS:
        return None, ["%s: %r rezerve bir ad, param id'si olamaz" % (where, pid)]
    if pid in seen:
        return None, ["%s: param id %r bu snippet'te iki kez tanımlı" % (where, pid)]
    seen.add(pid)

    ptype = raw.get("type", "float")
    if ptype not in PARAM_TYPES:
        return None, ["%s.%s: bilinmeyen tip %r (geçerli: %s)"
                      % (where, pid, ptype, ", ".join(PARAM_TYPES))]

    items = None
    if ptype == "enum":
        items, e = _validate_enum_items(raw.get("items"), "%s.%s" % (where, pid))
        errs += e

    default = raw.get("default", _DEFAULT_BY_TYPE[ptype])
    if ptype == "enum" and items:
        valid = [i[0] for i in items]
        if default is None:
            default = valid[0]          # tek onarım: default yazılmamışsa ilki
        elif default not in valid:
            errs.append("%s.%s: default %r items içinde yok (%s)" % (where, pid, default, valid))

    if ptype in ("vector", "color") and not (isinstance(default, (list, tuple)) and len(default) == 3):
        errs.append("%s.%s: %s tipi 3 elemanlı default ister, %r geldi" % (where, pid, ptype, default))

    for bound in ("min", "max", "soft_min", "soft_max"):
        if raw.get(bound) is not None and ptype not in NUMERIC_TYPES:
            errs.append("%s.%s: %r yalnız sayısal tiplerde anlamlı" % (where, pid, bound))

    lo, hi = raw.get("min"), raw.get("max")
    if lo is not None and hi is not None and lo > hi:
        errs.append("%s.%s: min (%s) > max (%s)" % (where, pid, lo, hi))

    # Kural: hata varsa parametre TAHMİN EDİLEREK onarılmaz, düşer. Onaran bir
    # doğrulayıcı, kullanıcının yazdığından başka bir aracı sessizce panele koyar.
    if errs:
        return None, errs

    return Param(
        id=pid, type=ptype,
        label=raw.get("label") or pid.replace("_", " "),
        description=raw.get("description", ""),
        default=default, min=lo, max=hi,
        soft_min=raw.get("soft_min"), soft_max=raw.get("soft_max"),
        step=raw.get("step"), precision=raw.get("precision"),
        unit=raw.get("unit"), items=items, subtype=raw.get("subtype"),
    ), []


def _validate_enum_items(items, where):
    if not isinstance(items, (list, tuple)) or not items:
        return None, ["%s: enum en az bir 'items' girdisi ister" % where]
    out, errs, seen = [], [], set()
    for it in items:
        if isinstance(it, str):
            it = (it, it, "")
        elif isinstance(it, (list, tuple)) and len(it) == 2:
            it = (it[0], it[1], "")
        elif isinstance(it, (list, tuple)) and len(it) == 3:
            it = tuple(it)
        else:
            errs.append("%s: geçersiz enum girdisi %r" % (where, it))
            continue
        if not isinstance(it[0], str) or not it[0]:
            errs.append("%s: enum tanımlayıcısı boş olamaz (%r)" % (where, it))
            continue
        if it[0] in seen:
            errs.append("%s: enum tanımlayıcısı %r tekrar ediyor" % (where, it[0]))
            continue
        seen.add(it[0])
        out.append(it)
    return (out or None), errs


def _validate_confirm(raw, label, where):
    """`confirm` -> gösterilecek onay metni, ya da None (onay sorulmaz).

    Yıkıcı bir aracın onay sorması SNIPPET'in değil MOTORUN işi: her snippet aynı
    kalıbı yeniden yazarsa biri mutlaka unutur ve tek tıkla iş kaybı olur.
    """
    if raw is None or raw is False:
        return None, []
    if raw is True:
        return DEFAULT_CONFIRM % label, []
    if isinstance(raw, str):
        text = raw.strip()
        return (text or DEFAULT_CONFIRM % label), []
    return None, ["%s: 'confirm' metin ya da True olmalı, %s geldi" % (where, type(raw).__name__)]


def validate(raw, origin="<bellek>", func=None, pack=""):
    """Ham SNIPPET sözlüğü -> (Snippet | None, [hata metni, ...])."""
    if not isinstance(raw, dict):
        return None, ["%s: SNIPPET bir sözlük olmalı, %s geldi" % (origin, type(raw).__name__)]

    errs = []
    sid = raw.get("id")
    if not isinstance(sid, str) or not RE_SNIPPET_ID.match(sid):
        return None, ["%s: geçersiz snippet id %r (kural: kucuk.harf.nokta)" % (origin, sid)]

    code = raw.get("code")
    if func is None and not (isinstance(code, str) and code.strip()):
        errs.append("%s [%s]: ne `def run(P, ctx)` ne de dolu bir 'code' var" % (origin, sid))
    if func is not None and not callable(func):
        errs.append("%s [%s]: `run` çağrılabilir değil" % (origin, sid))
        func = None

    params, seen = [], set()
    param_failed = False
    raw_params = raw.get("params", [])
    if not isinstance(raw_params, (list, tuple)):
        errs.append("%s [%s]: 'params' bir liste olmalı" % (origin, sid))
        param_failed = True
        raw_params = []
    for rp in raw_params:
        p, e = _validate_param(rp, "%s [%s]" % (origin, sid), seen)
        errs += e
        if p is None:
            param_failed = True
        else:
            params.append(p)

    # Parametresi bozuk snippet HİÇ yüklenmez. Eksik parametreyle yüklemek, aracı
    # panele koyup tıklanınca patlatmak olurdu; yarım çalışan araç, olmayan araçtan
    # kötüdür. Hata zaten toplandı, panelde kırmızı görünecek.
    if param_failed:
        return None, errs

    order = raw.get("order", DEFAULT_ORDER)
    if not isinstance(order, int):
        errs.append("%s [%s]: 'order' tamsayı olmalı, %r geldi" % (origin, sid, order))
        order = DEFAULT_ORDER

    label = raw.get("label") or sid
    confirm, e = _validate_confirm(raw.get("confirm"), label, "%s [%s]" % (origin, sid))
    errs += e

    snip = Snippet(
        id=sid, slug=slug(sid),
        label=label,
        category=str(raw.get("category") or DEFAULT_CATEGORY),
        order=order,
        description=raw.get("description", ""),
        params=params, func=func,
        code=code if isinstance(code, str) else None,
        origin=origin, pack=pack, confirm=confirm,
    )
    # Gövdesi olmayan snippet kayda değmez; hatası zaten raporlandı.
    if func is None and not snip.code:
        return None, errs
    return snip, errs
