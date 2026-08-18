# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = [('model', 'model'), ('plugins', 'plugins'), ('agents', 'agents')]
binaries = []
hiddenimports = [
    'customtkinter', 'vosk', 'pygame', 'gtts', 'pydub', 'sounddevice', 
    'soundfile', 'queue', 'numpy', 'requests', 'speaker_verification', 
    'cloud_bridge', 'setup_wizard', 'agents', 'agents.master_agent',
    'agents.messaging_agent', 'agents.system_agent', 'agents.browser_agent',
    'psutil', 'floating_avatar_ui'
]

tmp_ret = collect_all('pygame')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]

tmp_ret_ctk = collect_all('customtkinter')
datas += tmp_ret_ctk[0]; binaries += tmp_ret_ctk[1]; hiddenimports += tmp_ret_ctk[2]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='DeltaAssistant',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
