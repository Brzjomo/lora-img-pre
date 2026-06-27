"""Single-image processing: load → orient → pad → resize → convert."""

from PIL import Image, ImageOps, ImageFile
import io

ImageFile.LOAD_TRUNCATED_IMAGES = True

UNSUPPORTED_EXTENSIONS = {".webp", ".avif", ".avifs", ".heic", ".heif", ".tiff", ".tif", ".bmp", ".gif"}

Image.MAX_IMAGE_PIXELS = 200_000_000  # 200MP safety limit


def _exif_orientation(image: Image.Image) -> Image.Image:
    """Apply EXIF orientation tag, return possibly rotated image."""
    try:
        exif = image.getexif()
        tag = exif.get(0x0112)
        if tag == 2:
            return image.transpose(Image.FLIP_LEFT_RIGHT)
        elif tag == 3:
            return image.transpose(Image.ROTATE_180)
        elif tag == 4:
            return image.transpose(Image.FLIP_TOP_BOTTOM)
        elif tag == 5:
            image = image.transpose(Image.FLIP_LEFT_RIGHT)
            return image.transpose(Image.ROTATE_270)
        elif tag == 6:
            return image.transpose(Image.ROTATE_270)
        elif tag == 7:
            image = image.transpose(Image.FLIP_LEFT_RIGHT)
            return image.transpose(Image.ROTATE_90)
        elif tag == 8:
            return image.transpose(Image.ROTATE_90)
    except Exception:
        pass
    return image


def _apply_padding(image: Image.Image, new_w: int, new_h: int, color: tuple, mode: str,
                   alignment: str) -> Image.Image:
    """Pad image to new_w × new_h with solid color or mirrored edges."""
    from .ratio import compute_borders
    left, top, right, bottom = compute_borders(image.width, image.height, new_w, new_h, alignment)

    if mode == "solid":
        result = Image.new("RGB" if image.mode != "RGBA" else "RGBA", (new_w, new_h), color)
        result.paste(image, (left, top))
        return result

    if mode == "mirror":
        result = Image.new("RGB" if image.mode != "RGBA" else "RGBA", (new_w, new_h))
        result.paste(image, (left, top))

        # Top border
        if top > 0:
            strip = image.crop((0, 0, image.width, 1))
            for y in range(top):
                flipped = strip.transpose(Image.FLIP_TOP_BOTTOM) if (top - y) % 2 == 1 else strip
                result.paste(flipped, (left, y))
        # Bottom border
        if bottom > 0:
            strip = image.crop((0, image.height - 1, image.width, image.height))
            for y in range(bottom):
                flipped = strip.transpose(Image.FLIP_TOP_BOTTOM) if y % 2 == 1 else strip
                result.paste(flipped, (left, new_h - bottom + y))
        # Left border
        if left > 0:
            strip = image.crop((0, 0, 1, image.height))
            for x in range(left):
                flipped = strip.transpose(Image.FLIP_LEFT_RIGHT) if (left - x) % 2 == 1 else strip
                result.paste(flipped, (x, top))
        # Right border
        if right > 0:
            strip = image.crop((image.width - 1, 0, image.width, image.height))
            for x in range(right):
                flipped = strip.transpose(Image.FLIP_LEFT_RIGHT) if x % 2 == 1 else strip
                result.paste(flipped, (new_w - right + x, top))
        return result

    raise ValueError(f"Unknown pad_mode: {mode}")


def _compute_resize(w: int, h: int, max_size: int) -> tuple[int, int]:
    """Return (new_w, new_h) that fit within max_size, preserving aspect ratio."""
    largest = max(w, h)
    if largest <= max_size:
        return w, h
    scale = max_size / largest
    return int(w * scale), int(h * scale)


def _load_image(path) -> Image.Image:
    """Load image, handle animations, apply EXIF orientation."""
    img = Image.open(path)

    # Handle animated formats — take first frame
    if getattr(img, "is_animated", False):
        img.seek(0)

    # Apply EXIF orientation before any other processing
    img = _exif_orientation(img)
    return img


def process_single(image_path, config) -> tuple[Image.Image, dict]:
    """Process a single image: load, pad, resize, convert format.

    Returns (processed_PIL_Image, metadata_dict).
    """
    from .ratio import find_closest_ratio, pad_dimensions, is_within_tolerance, get_enabled_ratios, image_ratio

    img = _load_image(image_path)
    orig_w, orig_h = img.size

    enabled = get_enabled_ratios(config)
    name, tr, diff = find_closest_ratio(orig_w, orig_h, enabled)
    within = is_within_tolerance(diff, config.tolerance_pct)

    meta = {
        "filename": str(image_path.name),
        "original_size": (orig_w, orig_h),
        "original_ratio": image_ratio(orig_w, orig_h),
        "matched_ratio": name,
        "target_value": tr,
        "log_diff": diff,
        "within_tolerance": within,
        "padded": False,
        "resized": False,
        "converted": False,
    }

    # Step 1: Pad to target ratio (unless already exact within tolerance)
    pad_w, pad_h = pad_dimensions(orig_w, orig_h, tr)
    if pad_w != orig_w or pad_h != orig_h:
        meta["padded"] = True
        img = _apply_padding(img, pad_w, pad_h, config.pad_color, config.pad_mode, config.pad_alignment)

    # Step 2: Resize to fit max_size
    resized_w, resized_h = _compute_resize(img.width, img.height, config.max_size)
    if (resized_w, resized_h) != (img.width, img.height):
        meta["resized"] = True
        img = img.resize((resized_w, resized_h), Image.LANCZOS)

    meta["processed_size"] = (img.width, img.height)

    # Step 3: Format conversion
    ext = image_path.suffix.lower()
    if config.convert_unsupported and ext in UNSUPPORTED_EXTENSIONS:
        meta["converted"] = True

    # Handle RGBA for JPEG output
    if config.output_format.upper() == "JPEG" and img.mode in ("RGBA", "P", "LA"):
        meta["converted"] = True
        background = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        background.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
        img = background
    elif img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGB")

    return img, meta


def save_processed(img: Image.Image, source_path, output_dir, config, meta: dict, seq_index: int = 0):
    """Save processed image to output_dir.

    If config.rename_sequential is True, files are named 1, 2, 3... avoiding conflicts.
    Otherwise preserves original filename.
    """
    ext = source_path.suffix.lower()
    out_ext = {"png": ".png", "jpg": ".jpeg", "jpeg": ".jpg"}.get(config.output_format.lower(), f".{config.output_format.lower()}")

    if config.rename_sequential and seq_index > 0:
        out_name = f"{seq_index}{out_ext}"
        out_dir = output_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        # Avoid name conflict: if a file with this number already exists, append _dup
        out_path = out_dir / out_name
        if out_path.exists():
            out_name = f"{seq_index}_dup{out_ext}"
            out_path = out_dir / out_name
    else:
        stem = source_path.stem
        out_name = f"{stem}{out_ext}"
        out_dir = output_dir
        if config.keep_subdirs:
            try:
                rel = source_path.relative_to(output_dir.parent) if output_dir.parent in source_path.parents else None
                if rel:
                    out_sub = output_dir / rel.parent.relative_to(output_dir.parent) if output_dir.parent != output_dir else output_dir
                    out_sub.mkdir(parents=True, exist_ok=True)
                    out_dir = output_dir / rel.parent.relative_to(output_dir.parent)
            except (ValueError, OSError):
                pass
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / out_name

    save_kwargs = {}
    fmt = config.output_format.upper()
    if fmt == "JPEG":
        save_kwargs["quality"] = config.output_quality
        if img.mode == "RGBA":
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background

    img.save(out_path, format=fmt, **save_kwargs)
    return out_path
