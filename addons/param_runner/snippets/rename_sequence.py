"""Yerleşik örnek — enum parametresi ve iki geçişli yeniden adlandırma."""

SNIPPET = {
    "id": "object.rename_sequence",
    "label": "Sıralı Yeniden Adlandır",
    "category": "Object",
    "order": 20,
    "description": "Seçili objeleri 'taban + numara' düzeninde yeniden adlandırır.",
    "params": [
        {"id": "base", "type": "string", "label": "Taban ad", "default": "Part"},
        {"id": "separator", "type": "string", "label": "Ayraç", "default": "_"},
        {"id": "start", "type": "int", "label": "Başlangıç", "default": 1, "min": 0},
        {"id": "digits", "type": "int", "label": "Basamak", "default": 3, "min": 1, "max": 8},
        {"id": "sort_by", "type": "enum", "label": "Sıralama",
         "items": [
             ("NAME", "Mevcut ada göre", ""),
             ("X", "X konumuna göre", ""),
             ("Y", "Y konumuna göre", ""),
         ],
         "default": "NAME"},
    ],
}

_SORT_KEY = {
    "NAME": lambda o: o.name,
    "X": lambda o: o.matrix_world.translation.x,
    "Y": lambda o: o.matrix_world.translation.y,
}


def run(P, ctx):
    objs = list(ctx.selected_objects)
    if not objs:
        raise RuntimeError("Seçili obje yok.")

    objs.sort(key=_SORT_KEY[P.sort_by])
    base = P.base.strip() or "Object"

    # İKİ GEÇİŞ: Blender ad çakışırsa sessizce ".001" ekler. Hepsini önce çakışmayan
    # geçici adlara alıyoruz ki hedef adlar birebir istenen hali alsın. (Seçim
    # dışında kalan bir obje hedef adı zaten tutuyorsa Blender yine son ekleyecektir —
    # bu ancak o objeyi de yeniden adlandırarak çözülür, snippet buna karışmıyor.)
    for i, obj in enumerate(objs):
        obj.name = "__param_runner_tmp_%d__" % i

    names = []
    for i, obj in enumerate(objs):
        obj.name = "%s%s%0*d" % (base, P.separator, P.digits, P.start + i)
        names.append(obj.name)

    return {"adlandirilan": len(names), "ilk": names[0], "son": names[-1]}
