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

def _reload_submodules():
    """Alt modülleri bağımlılık sırasıyla tazeler.

    Blender alt modülleri KENDİLİĞİNDEN yeniden yüklemez; `from . import x`
    sys.modules'teki ESKİ nesneyi verir. Bu döngü modül düzeyinde durursa yetmiyor:
    `addon_utils` paketi yalnız `__init__.py`'nin mtime'ı DEĞİŞTİYSE reload eder,
    yani sadece `schema.py`/`ui.py` düzenlendiğinde Eklentiler'den kapat-aç yapmak
    hiçbir şeyi tazelemez (ölçüldü — eski sınıflar bellekte kalıyor).

    Bu yüzden reload `register()` içinde: kapat-aç artık gerçek bir reload.
    `importlib.reload` modül nesnesini YERİNDE tazeler, yukarıdaki adlar geçerli
    kalır. Sıra önemli — registry schema'ya, ui registry'ye bakıyor.
    """
    for mod in (schema, registry, prefs, ui):
        importlib.reload(mod)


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
    _reload_submodules()
    prefs.register()
    ui.register()
    refresh()


def unregister():
    ui.unregister()
    registry.free_props()
    prefs.unregister()
