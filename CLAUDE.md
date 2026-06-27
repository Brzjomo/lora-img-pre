# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

LoRA 训练素材图片处理工具 — GUI image dataset processor for AI training. Smart ratio matching + padding (no crop/distortion) + resize + format conversion.

## Commands

```bash
python main.py              # Launch the GUI
python -c "from core.config import Config; ..."  # Quick core lib tests
```

No test suite or linter configured — verify changes by running the pipeline on test images and launching the GUI.

## Architecture

```
main.py          → Entry point, creates tk root, launches gui.app.App
core/            → Pure logic, zero GUI dependency, importable standalone
  config.py      → @dataclass Config with JSON load/save. Single source of truth for all settings.
  ratio.py       → Long-side ratio matching (max(w,h)/min(w,h)), log-scale diff, pad dims.
  processor.py   → Single-image pipeline: _load_image → _exif_orientation → _apply_padding → _compute_resize → save_processed.
  file_scanner.py→ scan_paths() / quick_info() — discover images, read metadata.
  pipeline.py    → process_batch() — loop with progress_callback and threading.Event cancel.
gui/             → tkinter layer, depends on core
  app.py         → MainWindow: 3-pane PanedWindow layout, menu bar, keyboard shortcuts.
  settings_panel.py → Left panel, binds tk vars to Config fields. Calls on_config_changed.
  image_list.py  → Center: ttk.Treeview of ImageItems. Each ImageItem holds path + analyzed action.
  preview_panel.py → Right: before/after thumbnails via process_single().
  process_dialog.py → Modal Toplevel with ttk.Progressbar, runs pipeline in daemon thread.
  widgets.py     → ColorPickerButton, RatioCheckboxList.
  dialogs.py     → About, save/load config file dialogs.
```

## Key patterns

- **Config flow**: GUI controls → `_sync_to_config()` → `on_config_changed` → `image_list.refresh_analysis()` + `preview.update_config()`. Processing reads config directly.
- **Thread safety**: Batch processing in `threading.Thread`, progress posted via `root.after(0, callback)`, cancel via `threading.Event`.
- **Ratio matching**: Uses `max(w,h)/min(w,h)` so landscape and portrait both match the same target (e.g. 9:16 portrait matches 16:9). Tolerance on log scale.
- **Output directory**: When left empty, auto-creates `output/` subdir in the first input file's parent directory.
- **Sequential rename**: When `rename_sequential=True`, output files named `1.png, 2.png...`. Conflicts get `_dup` suffix.
- **Format conversion**: WebP/AVIF/HEIC/GIF/TIFF/BMP auto-converted to PNG/JPEG. RGBA composited onto white for JPEG output. Animated formats take frame 0.
- **Config persistence**: Auto-saves to `~/.imgre_config.json` on exit. Can also save/load manually via File menu.
