"""Yerleşik örnek — `run(P, ctx)` gövdesi, tercih edilen biçim."""

SNIPPET = {
    "id": "object.grid_array",
    "label": "Izgara Dizilim",
    "category": "Object",
    "order": 10,
    "description": "Aktif objeyi X/Y ızgarasında çoğaltır.",
    "params": [
        {"id": "count_x", "type": "int", "label": "X adet", "default": 3, "min": 1, "max": 256},
        {"id": "count_y", "type": "int", "label": "Y adet", "default": 1, "min": 1, "max": 256},
        {"id": "gap_x", "type": "float", "label": "X aralık", "default": 1.0, "unit": "LENGTH"},
        {"id": "gap_y", "type": "float", "label": "Y aralık", "default": 1.0, "unit": "LENGTH"},
        {"id": "link_data", "type": "bool", "label": "Veriyi paylaş", "default": True,
         "description": "Açık: bağlı kopya (mesh paylaşılır, hafif). "
                        "Kapalı: bağımsız kopya (mesh de çoğaltılır)."},
    ],
}


def run(P, ctx):
    obj = ctx.active_object
    if obj is None:
        raise RuntimeError("Aktif obje yok — önce bir obje seç.")

    base = obj.location.copy()
    made = 0
    for ix in range(P.count_x):
        for iy in range(P.count_y):
            if ix == 0 and iy == 0:
                continue                      # orijinalin yeri, boş bırakılır
            new = obj.copy()
            if not P.link_data and obj.data is not None:
                new.data = obj.data.copy()
            # Kaynağın bulunduğu her koleksiyona bağla: sahne organizasyonu korunur.
            for coll in obj.users_collection:
                coll.objects.link(new)
            new.location = (base.x + ix * P.gap_x, base.y + iy * P.gap_y, base.z)
            made += 1

    return {"olusturulan": made}
