"""Operatörler ve N-paneli.

Panel yapısı:

    Param (sekme)
    └── Param Runner            (PR_PT_main — sabit)
        ├── Mesh                (kategori başına ÜRETİLEN alt-panel)
        └── Genel

Kategori alt-panelleri çalışma anında `type()` ile üretilir. Bunun tek sebebi
açık/kapalı durumun kullanıcıda kalması: gerçek `Panel` sınıfı olduklarında bu
durumu Blender'ın kendisi hatırlar, bizim saklamamıza gerek kalmaz.
"""

import hashlib
import re
import traceback

import bpy

from . import registry


# ---- operatörler ---------------------------------------------------------

class PR_OT_run(bpy.types.Operator):
    """Tek jenerik çalıştırıcı: hangi snippet olduğu `snippet_id` ile gelir.

    Snippet başına operatör üretmiyoruz — o zaman her yeniden taramada onlarca
    operatör sınıfı kaydedip silmek gerekirdi; indeks zaten `id` üzerinden tekil.
    """

    bl_idname = "param_runner.run"
    bl_label = "Çalıştır"
    bl_options = {'REGISTER', 'UNDO'}

    snippet_id: bpy.props.StringProperty(name="Snippet id", default="")

    @classmethod
    def description(cls, context, props):
        snip = registry.INDEX.get(props.snippet_id)
        if snip is None:
            return "Snippet bulunamadı"
        return "%s\n\n[%s]" % (snip.description or snip.label, snip.id)

    def invoke(self, context, event):
        """Yıkıcı snippet'ler için onay penceresi.

        Onay sorumluluğu motorda: snippet başına yeniden yazılsaydı biri unuturdu
        ve tek tıkla iş kaybı olurdu. `SNIPPET["confirm"]` boşsa doğrudan çalışır.

        Yalnız KULLANICI tıklamasında devreye girer — `bpy.ops...run(...)` çağrısı
        varsayılan olarak `EXEC_DEFAULT` ile gelir ve doğrudan `execute()`e gider,
        yani scriptler bu pencerede kilitlenmez.
        """
        snip = registry.INDEX.get(self.snippet_id)
        if snip is not None and snip.confirm:
            return context.window_manager.invoke_confirm(
                self, event,
                title=snip.label,
                message=snip.confirm,
                confirm_text="Çalıştır",
                icon='WARNING',
            )
        return self.execute(context)

    def execute(self, context):
        snip = registry.INDEX.get(self.snippet_id)
        if snip is None:
            self.report({'ERROR'}, "Snippet indekste yok: %r" % self.snippet_id)
            return {'CANCELLED'}

        params = registry.collect(context.scene, snip)
        try:
            result = registry.execute(snip, context, params)
        except Exception as exc:
            # İstisna YUTULMAZ: konsola tam traceback (dosya/satır ile), panele özet.
            print("\n[param_runner] '%s' çalışırken hata — %s" % (snip.id, snip.origin))
            print("[param_runner] parametreler: %r" % (params,))
            traceback.print_exc()
            self.report({'ERROR'}, "%s → %s: %s" % (snip.id, type(exc).__name__, exc))
            return {'CANCELLED'}

        self.report({'INFO'}, "%s → %s" % (snip.id, _format_result(result)))
        return {'FINISHED'}


def _format_result(result):
    if result is None:
        return "tamam"
    if isinstance(result, dict):
        return ", ".join("%s=%s" % kv for kv in result.items()) or "tamam"
    return str(result)


class PR_OT_reload(bpy.types.Operator):
    """Snippet klasörlerini yeniden tarar. Dosyayı düzenle → bas → yeni hali burada."""

    bl_idname = "param_runner.reload"
    bl_label = "Snippet'leri Yeniden Yükle"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        # Yerel import: paketin __init__'i bu modülü içe aktarıyor.
        from . import refresh
        count, errors = refresh(context)
        if errors:
            self.report({'WARNING'}, "%d snippet, %d hata" % (count, errors))
        else:
            self.report({'INFO'}, "%d snippet yüklendi" % count)
        return {'FINISHED'}


# ---- çizim yardımcıları --------------------------------------------------

def _draw_errors(layout):
    if not registry.ERRORS:
        return
    box = layout.box()
    box.alert = True
    box.label(text="%d snippet hatası:" % len(registry.ERRORS), icon='ERROR')
    col = box.column(align=True)
    for msg in registry.ERRORS:
        for line in str(msg).splitlines():
            line = line.rstrip()
            if line:
                col.label(text=line)


# N-kenar çubuğu dar. `use_property_split` etiketi sol sütuna sıkıştırdığı için
# uzun etiketler "Önce sahneyi te…" diye kırpılıyordu. Bu eşiğin üstündeki etiketler
# kendi satırında tam genişlikte çizilir; kısa olanlar hizalı kalmaya devam eder.
LABEL_SPLIT_MAX = 16


def _draw_snippet(layout, context, snip):
    box = layout.box()

    header = box.row(align=True)
    if snip.confirm:
        header.label(text="", icon='ERROR')     # onay soran = yıkıcı olabilir
    header.label(text=snip.label)
    op = header.operator(PR_OT_run.bl_idname, text="Çalıştır", icon='PLAY')
    op.snippet_id = snip.id

    if not snip.params:
        return

    grp = registry.group_for(context.scene, snip)
    if grp is None:
        # Prop kurulumu hata verdi; hatası zaten panelin üstünde listeli.
        box.label(text="ayarlar kurulamadı", icon='ERROR')
        return

    # Tek kapsayıcı: alt yerleşimler sırayla üretilmeli, yoksa uzun/kısa etiketler
    # panelde snippet'te yazıldıkları sıradan farklı görünür.
    container = box.column()
    for p in snip.params:
        if len(p.label) > LABEL_SPLIT_MAX:
            sub = container.column(align=True)
            sub.label(text=p.label)
            sub.prop(grp, p.id, text="")
        else:
            sub = container.column()
            sub.use_property_split = True
            sub.use_property_decorate = False
            sub.prop(grp, p.id)


# ---- sabit panel ---------------------------------------------------------

class PR_PT_main(bpy.types.Panel):
    bl_idname = "PR_PT_main"
    bl_label = "Param Runner"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Param"

    def draw(self, context):
        layout = self.layout
        row = layout.row(align=True)
        row.operator(PR_OT_reload.bl_idname, text="Yeniden Yükle", icon='FILE_REFRESH')
        row.label(text="%d snippet" % len(registry.INDEX))
        _draw_errors(layout)
        if not registry.INDEX and not registry.ERRORS:
            layout.label(text="Snippet yok — Tercihler'den klasör ekle.", icon='INFO')


# ---- kategori alt-panelleri (üretilen) -----------------------------------

_CATEGORY_PANELS = []


def _panel_idname(category):
    """Kategori adı -> kararlı bl_idname.

    Kararlı olması şart: Blender panelin açık/kapalı durumunu bl_idname ile saklar.
    Sıra numarası kullansaydık kategori eklenince durumlar kayardı. Okunabilir bir
    ASCII gövde + adın hash'i: Türkçe/emoji kategori adlarında da çakışmaz.
    """
    safe = re.sub(r"[^A-Za-z0-9]+", "_", category).strip("_")
    digest = hashlib.md5(category.encode("utf-8")).hexdigest()[:8]
    return "PR_PT_cat_%s_%s" % (safe or "x", digest)


def _make_category_panel(category):
    idname = _panel_idname(category)

    def draw(self, context):
        # `category` closure'dan gelir; her kategori için ayrı sınıf üretiliyor.
        for snip in _snippets_of(category):
            _draw_snippet(self.layout, context, snip)

    return type(idname, (bpy.types.Panel,), {
        "bl_idname": idname,
        "bl_label": category,
        "bl_space_type": 'VIEW_3D',
        "bl_region_type": 'UI',
        "bl_category": "Param",
        "bl_parent_id": PR_PT_main.bl_idname,
        "bl_options": {'DEFAULT_CLOSED'},
        "draw": draw,
    })


def _snippets_of(category):
    return [s for s in registry.ORDERED if s.category == category]


def sync_panels():
    """Mevcut indekse göre kategori panellerini kurar."""
    clear_panels()
    for category, _snips in registry.categories():
        cls = _make_category_panel(category)
        try:
            bpy.utils.register_class(cls)
        except Exception:
            registry.ERRORS.append("Kategori paneli kaydedilemedi: %r\n%s"
                                   % (category, traceback.format_exc(limit=2)))
            continue
        _CATEGORY_PANELS.append(cls)


def clear_panels():
    for cls in reversed(_CATEGORY_PANELS):
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass
    del _CATEGORY_PANELS[:]


# ---- kayıt ---------------------------------------------------------------

CLASSES = (PR_OT_run, PR_OT_reload, PR_PT_main)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    clear_panels()
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
