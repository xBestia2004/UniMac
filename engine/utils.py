import os
import sys

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resource_path(relative_path: str) -> str:
    """
    Resolve resource paths for:
      - PyInstaller ONEFILE (_MEIPASS)
      - PyInstaller ONEDIR macOS (Contents/Resources)
      - Running from source (any working directory)
    """
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)

    if getattr(sys, "frozen", False) and sys.platform == "darwin":
        bundle_dir = os.path.dirname(sys.executable)
        resources = os.path.abspath(os.path.join(bundle_dir, "..", "Resources"))
        return os.path.join(resources, relative_path)

    return os.path.join(PROJECT_DIR, relative_path)
