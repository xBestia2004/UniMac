# PyInstaller build for UniMac (Linux / Windows / macOS).
#   pip install pyinstaller -r requirements.txt
#   pyinstaller unimac.spec
# Output: dist/UniMac (Linux), dist/UniMac.exe (Windows), dist/UniMac.app (macOS)
import sys

block_cipher = None
IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform.startswith("win")

a = Analysis(
    ["main.py"],
    pathex=["."],
    datas=[("assets", "assets")],
    hiddenimports=["engine.usb_writer", "engine.gpt", "engine.udif"],
    excludes=["tkinter", "wx"],
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

icon = "assets/icon.icns" if IS_MAC else None

if IS_MAC:
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="UniMac",
              console=False, icon=icon)
    coll = COLLECT(exe, a.binaries, a.zipfiles, a.datas, name="UniMac")
    app = BUNDLE(coll, name="UniMac.app", icon=icon, bundle_identifier="pl.wilczysprzet.unimac",
                 info_plist={"NSHighResolutionCapable": True, "LSMinimumSystemVersion": "11.0"})
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.zipfiles, a.datas, name="UniMac",
              console=False, icon=icon, upx=False)
