# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = [('dashboard.html', '.'), ('favicon.png', '.')]
binaries = []
hiddenimports = ['funasr', 'funasr_recognizer', 'modelscope', 'omegaconf', 'librosa', 'sentencepiece', 'scipy.signal', 'soundfile', 'jieba', 'tensorboardX', 'tiktoken', 'kaldiio', 'umap', 'torch_complex', 'websockets', 'pynput.keyboard._win32', 'pynput.keyboard._xorg', 'pynput.mouse._win32', 'zeroconf._utils.ipaddress', 'zeroconf._handlers.answers']
tmp_ret = collect_all('funasr')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('modelscope')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['run_dashboard.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['playwright', 'panel', 'bokeh', 'selenium', 'sphinx', 'botocore', 'babel', 'sklearn', 'skimage', 'matplotlib', 'PIL', 'PyQt5', 'PySide2', 'scipy.spatial', 'scipy.optimize', 'scipy.special', 'scipy.linalg', 'scipy.integrate', 'scipy.interpolate', 'scipy.io', 'scipy.stats', 'scipy.signal', 'scipy.ndimage', 'scipy.fft', 'torchvision', 'tensorflow', 'IPython', 'notebook', 'jupyter'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='NearMic-PC',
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
    icon=['icon.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='NearMic-PC',
)
