"""Local configuration; no dependency on GTK."""
import json
import os
from pathlib import Path
import tempfile
import zipfile
import shutil

HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config")) / "kuroshell"
DATA = Path(os.environ.get("XDG_DATA_HOME", HOME / ".local/share")) / "kuroshell"
DEFAULTS = {"texture": 15, "logo_opacity": 15, "logo_size": 100, "logo": "", "font": "Monospace 11", "background": True}
EXTENSIONS = {".svg", ".png", ".webp", ".jpg", ".jpeg"}
CATEGORIES = {"Academies", "Clubs_and_Teams", "Organizations"}

def load():
    settings = DEFAULTS.copy()
    try:
        raw = json.loads((CONFIG / "settings.json").read_text())
        if isinstance(raw, dict):
            for key, default in DEFAULTS.items():
                if type(raw.get(key)) is type(default):
                    settings[key] = raw[key]
    except (OSError, ValueError):
        pass
    for key, lo, hi in (("texture", 0, 60), ("logo_opacity", 0, 60), ("logo_size", 50, 150)):
        settings[key] = max(lo, min(hi, settings[key]))
    return settings

def save(settings):
    CONFIG.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=CONFIG, delete=False, encoding="utf-8") as f:
        path = Path(f.name)
        json.dump(settings, f, ensure_ascii=False, indent=2)
    try:
        path.replace(CONFIG / "settings.json")
    finally:
        path.unlink(missing_ok=True)

def catalog():
    root = DATA / "icons"
    result = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix.lower() in EXTENSIONS:
            rel = p.relative_to(root)
            if rel.parts[0] in CATEGORIES or rel.parts[0] == "Custom":
                result.append((str(rel), str(p)))
    return result

def import_zip(source):
    """Import only recognizable classified icon files and their attribution, never executable files."""
    root = DATA / "icons"
    count = 0
    with zipfile.ZipFile(source) as archive:
        selected = []
        total = 0
        for info in archive.infolist():
            p = Path(info.filename)
            if info.is_dir(): continue
            if p.is_absolute() or ".." in p.parts or "\\" in info.filename:
                raise ValueError("Unsafe ZIP path")
            if len(p.parts) < 3 or p.parts[0] not in CATEGORIES: continue
            if p.suffix.lower() not in EXTENSIONS and p.name.lower() != "readme.txt": continue
            total += info.file_size
            if info.file_size > 16 * 1024**2 or total > 64 * 1024**2:
                raise ValueError("Icon ZIP exceeds size limits")
            selected.append((info, p))
        if not selected: raise ValueError("No classified icons found")
        for info, p in selected:
            out = root / p
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(archive.read(info))
            if p.suffix.lower() in EXTENSIONS: count += 1
    return count

def import_image(source):
    src = Path(source)
    if src.suffix.lower() not in EXTENSIONS or src.stat().st_size > 16 * 1024**2:
        raise ValueError("Unsupported image format or file too large")
    target = DATA / "icons/Custom" / src.name
    target.parent.mkdir(parents=True, exist_ok=True)
    if src.resolve() != target.resolve(): shutil.copy2(src, target)
    return str(target)
