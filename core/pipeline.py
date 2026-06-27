"""Batch processing pipeline with progress callback and cancellation support."""

import threading
from collections import namedtuple
from pathlib import Path

BatchResult = namedtuple("BatchResult", ["total", "succeeded", "skipped", "failed", "errors"])


def process_batch(file_list: list[Path], config, progress_callback=None,
                  cancel_event: threading.Event = None) -> BatchResult:
    """Process a batch of images.

    progress_callback(index, total, filename, status) called for each image.
    status: "processing", "success", "skipped", "failed"
    """
    from .processor import process_single, save_processed
    from .file_scanner import quick_info

    total = len(file_list)
    succeeded = skipped = failed = 0
    errors: list[str] = []

    output_dir = Path(config.output_dir) if config.output_dir else None

    if cancel_event is None:
        cancel_event = threading.Event()

    for idx, path in enumerate(file_list):
        if cancel_event.is_set():
            break

        info = quick_info(path)
        if info is None:
            if progress_callback:
                progress_callback(idx + 1, total, path.name, "failed")
            failed += 1
            errors.append(f"{path.name}: 无法读取图片")
            continue

        if info["width"] < config.min_size or info["height"] < config.min_size:
            if progress_callback:
                progress_callback(idx + 1, total, path.name, "skipped")
            skipped += 1
            continue

        if progress_callback:
            progress_callback(idx + 1, total, path.name, "processing")

        try:
            img, meta = process_single(path, config)

            # Determine output directory
            if output_dir is None:
                out = path.parent / "output"
            else:
                out = output_dir

            seq_idx = idx + 1 if config.rename_sequential else 0
            save_processed(img, path, out, config, meta, seq_idx)

            if progress_callback:
                progress_callback(idx + 1, total, path.name, "success")
            succeeded += 1
        except Exception as e:
            if progress_callback:
                progress_callback(idx + 1, total, path.name, "failed")
            failed += 1
            errors.append(f"{path.name}: {e}")

    return BatchResult(total, succeeded, skipped, failed, errors)
