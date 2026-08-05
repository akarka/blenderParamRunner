"""Addon tercihleri: snippet klasörlerinin listesi.

Addon hiçbir projeye bağlı değildir; projeye özgü snippet'ler DIŞARIDAN, buradaki
listeye eklenen klasörlerden gelir. Kullanıcı `blenderClaude`'un snippet paketini
de buradan gösterir.

Liste `AddonPreferences` üzerinde durur → Blender'ın kullanıcı tercihlerine yazılır,
`.blend`'den bağımsızdır (snippet kütüphanesi kullanıcıya aittir, sahneye değil).
"""

import os

import bpy


# Paket adı = `preferences.addons` sözlüğündeki anahtar. Elle yazılmaz: addon
# klasörünün adı değişirse burası kendiliğinden takip etsin.
PKG = __package__

# Addon'la birlikte gelen örnek/şablon snippet'ler. Her zaman taranır, listede
# görünmez — kullanıcı silemesin diye değil, silmesi anlamsız olduğu için.
BUILTIN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snippets")


class PR_FolderItem(bpy.types.PropertyGroup):
    path: bpy.props.StringProperty(
        name="Klasör", subtype='DIR_PATH', default="",
        description="İçindeki .py snippet dosyaları taranacak klasör")
    enabled: bpy.props.BoolProperty(
        name="Etkin", default=True,
        description="Kapalıysa bu klasör taranmaz (listeden silmeden devre dışı bırak)")


class PR_OT_folder_add(bpy.types.Operator):
    bl_idname = "param_runner.folder_add"
    bl_label = "Snippet Klasörü Ekle"
    bl_options = {'INTERNAL'}

    directory: bpy.props.StringProperty(subtype='DIR_PATH')

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        p = get()
        if p is None:
            self.report({'ERROR'}, "Addon tercihleri okunamadı")
            return {'CANCELLED'}
        path = (self.directory or "").strip()
        if not path:
            return {'CANCELLED'}
        norm = os.path.normcase(os.path.normpath(bpy.path.abspath(path)))
        for it in p.folders:
            if os.path.normcase(os.path.normpath(bpy.path.abspath(it.path))) == norm:
                self.report({'WARNING'}, "Bu klasör listede zaten var")
                return {'CANCELLED'}
        p.folders.add().path = path
        _refresh_and_report(self)
        return {'FINISHED'}


class PR_OT_folder_remove(bpy.types.Operator):
    bl_idname = "param_runner.folder_remove"
    bl_label = "Klasörü Çıkar"
    bl_options = {'INTERNAL'}

    index: bpy.props.IntProperty(default=-1)

    def execute(self, context):
        p = get()
        if p is None or not (0 <= self.index < len(p.folders)):
            return {'CANCELLED'}
        p.folders.remove(self.index)
        _refresh_and_report(self)
        return {'FINISHED'}


def _refresh_and_report(op):
    """Klasör listesi değişti → kütüphaneyi anında yeniden tara."""
    # Yerel import: paket __init__'i bu modülü içe aktarıyor, tepeden `from . import`
    # yazmak yarı kurulmuş pakete erişmek olurdu.
    from . import refresh
    count, errors = refresh()
    if errors:
        op.report({'WARNING'}, "%d snippet yüklendi, %d hata (panelde listeli)" % (count, errors))
    else:
        op.report({'INFO'}, "%d snippet yüklendi" % count)


class PR_Preferences(bpy.types.AddonPreferences):
    bl_idname = PKG

    folders: bpy.props.CollectionProperty(type=PR_FolderItem)

    def draw(self, context):
        layout = self.layout

        col = layout.column(align=True)
        col.label(text="Snippet klasörleri:")
        if not self.folders:
            col.box().label(text="Liste boş — yalnız yerleşik örnekler yükleniyor.",
                            icon='INFO')
        for i, it in enumerate(self.folders):
            row = col.box().row(align=True)
            row.prop(it, "enabled", text="")
            sub = row.row(align=True)
            sub.enabled = it.enabled
            sub.prop(it, "path", text="")
            row.operator(PR_OT_folder_remove.bl_idname, text="", icon='X').index = i

        layout.operator(PR_OT_folder_add.bl_idname, icon='ADD')

        box = layout.box()
        box.label(text="Yerleşik örnekler: %s" % BUILTIN_DIR, icon='FILE_FOLDER')


def get(context=None):
    """Bu addon'un tercihleri (kayıtlı değilse None)."""
    ctx = context or bpy.context
    addon = ctx.preferences.addons.get(PKG)
    return None if addon is None else addon.preferences


def snippet_folders(context=None):
    """Taranacak klasörler: yerleşikler + kullanıcının etkin klasörleri, tekrarsız."""
    out, seen = [], set()
    p = get(context)
    candidates = [BUILTIN_DIR]
    if p is not None:
        candidates += [it.path for it in p.folders if it.enabled and it.path.strip()]

    for raw in candidates:
        path = os.path.normpath(bpy.path.abspath(raw))
        key = os.path.normcase(path)
        if key not in seen:
            seen.add(key)
            out.append(path)
    return out


CLASSES = (PR_FolderItem, PR_OT_folder_add, PR_OT_folder_remove, PR_Preferences)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
