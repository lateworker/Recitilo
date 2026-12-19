# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['D:\\CProjects\\recitilo\\launcher.py'],
    pathex=[],
    binaries=[],
    datas=[('D:\\CProjects\\recitilo\\web', 'web'), ('D:\\CProjects\\recitilo\\content', 'content'), ('D:\\CProjects\\recitilo\\data\\corpus.json', 'data'), ('D:\\CProjects\\recitilo\\data\\english.json', 'data')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'unittest', 'pydoc'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Recitilo',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['D:\\CProjects\\recitilo\\build\\recitilo.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Recitilo',
)
