"""Yerleşik örnek — `code` metni gövdesi.

Bu yol bilerek var: MCP'den yapıştırılan ham kodu saniyeler içinde parametrik hale
getirmek için. Namespace'te `bpy`, `P`, `ctx` ve `result` hazırdır; döndürülen değer
`result` değişkenine yazılır. Kalıcı bir araç haline gelince `run(P, ctx)`
fonksiyonuna taşımak daha iyidir — linting ve düzgün traceback için.
"""

SNIPPET = {
    "id": "scene.report",
    "label": "Sahne Özeti",
    "category": "Sahne",
    "order": 10,
    "description": "Sahnedeki objeleri tipe göre sayar, dökümü konsola yazar.",
    "params": [
        {"id": "only_visible", "type": "bool", "label": "Yalnız görünenler", "default": False},
    ],
    "code": """
objs = [o for o in ctx.scene.objects if (not P.only_visible or o.visible_get())]

sayim = {}
for o in objs:
    sayim[o.type] = sayim.get(o.type, 0) + 1

print("[sahne ozeti] %s - %d obje" % (ctx.scene.name, len(objs)))
for tip, adet in sorted(sayim.items()):
    print("    %-14s %d" % (tip, adet))

result = {"obje": len(objs), "tip": len(sayim)}
""",
}
