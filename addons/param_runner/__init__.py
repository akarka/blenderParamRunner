"""Param Runner — parametrik snippet çalıştırıcı.

Tek seferlik Python kodlarını, N-panelinde slider/checkbox/dosya seçicisiyle duran
kalıcı araçlara çevirir. Motor jeneriktir: hiçbir projeyi bilmez, projeye özgü
snippet'ler Tercihler'den gösterilen klasörlerden gelir.

Modüller:
    schema.py    snippet biçimi + doğrulama   (bpy'siz — Blender'sız test edilebilir)
    registry.py  keşif, indeks, bpy.props üretimi, çalıştırma
    prefs.py     snippet klasörleri listesi
    ui.py        operatörler + panel
"""

bl_info = {
    "name": "Param Runner",
    "author": "akarka",
    "version": (0, 1, 0),
    "blender": (4, 2, 0),
    "location": "3D Görünüm > Kenar Çubuğu (N) > Param",
    "description": "Python snippet'lerini parametrik, tıklanabilir araçlara çevirir",
    "category": "3D View",
}

import importlib

from . import schema
from . import registry
from . import prefs
from . import ui

# Blender alt modülleri KENDİLİĞİNDEN yeniden yüklemez: "Reload Scripts" yalnız
# paketin __init__'ini yeniden çalıştırır, `from . import x` ise sys.modules'teki
# ESKİ modül nesnesini geri verir — düzenlemeler Blender yeniden başlatılana kadar
# görünmez. Bağımlılık sırasıyla açıkça reload ediyoruz (reload aynı modül
# nesnesini yerinde tazeler, yukarıdaki adlar geçerli kalır).
for _mod in (schema, registry, prefs, ui):
    importlib.reload(_mod)
del _mod


def refresh(context=None):
    """Snippet kütüphanesini sıfırdan kurar. -> (snippet sayısı, hata sayısı)

    Sıra önemli: önce Blender'a kayıtlı olan her şey sökülür (paneller, sonra
    property'ler), sonra yeniden kurulur. Ters sırada yapılırsa Scene'e bağlı
    PropertyGroup'lar sökülemez ve "already registered" hataları başlar.
    """
    ui.clear_panels()
    registry.free_props()
    count, errors = registry.discover(prefs.snippet_folders(context))
    registry.build_props()
    ui.sync_panels()
    return count, errors


def register():
    prefs.register()
    ui.register()
    refresh()


def unregister():
    ui.unregister()
    registry.free_props()
    prefs.unregister()
