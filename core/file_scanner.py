"""File scanning: find images in directories, collect metadata."""

from pathlib import Path
from PIL import Image

INPUT_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".webp", ".avif", ".avifs",
    ".heic", ".heif", ".tiff", ".tif", ".bmp", ".gif",
    ".ico", ".jpe", ".jfif", ".pjpeg", ".pjp",
}


def scan_paths(paths: list[str], recursive: bool = True) -> list[Path]:
    """Scan file/directory paths and return deduplicated, sorted list of image files."""
    result: set[Path] = set()
    for p in paths:
        pp = Path(p)
        if not pp.exists():
            continue
        if pp.is_file():
            if pp.suffix.lower() in INPUT_EXTENSIONS:
                result.add(pp.resolve())
        elif pp.is_dir():
            pattern = "**/*" if recursive else "*"
            for f in pp.glob(pattern):
                if f.is_file() and f.suffix.lower() in INPUT_EXTENSIONS:
                    result.add(f.resolve())
    return sorted(result)


def quick_info(path: Path) -> dict | None:
    """Get image dimensions and format without fully loading pixel data."""
    try:
        with Image.open(path) as img:
            w, h = img.size
            fmt = img.format or path.suffix.upper().lstrip(".")
            return {
                "path": path,
                "filename": path.name,
                "width": w,
                "height": h,
                "format": fmt,
                "file_size": path.stat().st_size,
            }
    except Exception:
        return None
