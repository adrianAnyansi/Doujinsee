# -*- mode: python ; coding: utf-8 -*-


block_cipher = None


a = Analysis(
    ['src\\Doujinsee.py'],
    pathex=['.\\src\\'],
    binaries=[('.\\src\\ext_lib\\UnRAR.exe', 'ext_lib'), ('.\\src\\ext_lib\\7z.exe', 'ext_lib')],
    datas=[('.\\src\\icons\\black-flag-icon.webp', 'icons'), ('.\\src\\icons\\die.png', 'icons'), 
        ('.\\src\\icons\\sort.png', 'icons'), ('.\\src\\icons\\shuffle.png', 'icons'), ('.\\src\\icons\\*', 'icons'), 
        ('.\\src\\ui\\qml\\*', 'ui/qml'),
        ('.\\src\\Doujinsee.ico', '.')],
    hiddenimports=["Send2Trash"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Doujinsee',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['src\\Doujinsee.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Doujinsee',
)
