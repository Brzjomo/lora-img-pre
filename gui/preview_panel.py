"""Right panel: before/after preview of selected image."""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

class PreviewPanel(ttk.Frame):

    def __init__(self, parent, config, **kwargs):
        super().__init__(parent, **kwargs)
        self.config = config
        self._current_item = None
        self._original_img = None
        self._processed_img = None
        self._original_tk = None
        self._processed_tk = None
        self._build()

    def _build(self):
        info_frame = ttk.Frame(self)
        info_frame.pack(fill=tk.X, padx=4, pady=2)

        self._info_label = ttk.Label(info_frame, text="未选择图片", foreground="#888")
        self._info_label.pack(anchor=tk.W)

        # Side-by-side preview
        preview_container = ttk.Frame(self)
        preview_container.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)

        preview_container.columnconfigure(0, weight=1)
        preview_container.columnconfigure(1, weight=1)
        preview_container.rowconfigure(0, weight=1)

        left_frame = ttk.LabelFrame(preview_container, text="原图", padding=2)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 2))
        left_frame.rowconfigure(0, weight=1)
        left_frame.columnconfigure(0, weight=1)
        self._before_label = ttk.Label(left_frame, background="#f0f0f0")
        self._before_label.grid(row=0, column=0, sticky="nsew")

        right_frame = ttk.LabelFrame(preview_container, text="处理后", padding=2)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(2, 0))
        right_frame.rowconfigure(0, weight=1)
        right_frame.columnconfigure(0, weight=1)
        self._after_label = ttk.Label(right_frame, background="#f0f0f0")
        self._after_label.grid(row=0, column=0, sticky="nsew")

    def show(self, item):
        """Show preview for the given ImageItem."""
        self._current_item = item
        if item is None:
            self._clear()
            return

        from core.ratio import find_closest_ratio, get_enabled_ratios, is_within_tolerance
        from core.processor import process_single

        enabled = get_enabled_ratios(self.config)
        if not enabled:
            self._info_label.configure(text="未启用任何目标比例")
            self._clear()
            return

        name, tr, diff = find_closest_ratio(item.width, item.height, enabled)
        within = is_within_tolerance(diff, self.config.tolerance_pct)
        w_ratio = max(item.width, item.height) / min(item.width, item.height)

        info_text = f"原图: {item.width}x{item.height} | 比例: {w_ratio:.2f}"
        if within:
            info_text += f" | 匹配: {name} (精确)"
        else:
            info_text += f" | 匹配: {name} (偏差 {diff:.3f})"
        info_text += f" | 动作: {item.action}"
        self._info_label.configure(text=info_text)

        try:
            img, meta = process_single(item.path, self.config)
            self._original_img = Image.open(item.path)
            # Thumbnail for display
            max_preview = min(self.winfo_width() // 2 - 8 or 300, 400)
            before = self._make_thumbnail(self._original_img, max_preview)
            after = self._make_thumbnail(img, max_preview)
            self._original_tk = ImageTk.PhotoImage(before)
            self._processed_tk = ImageTk.PhotoImage(after)
            self._before_label.configure(image=self._original_tk, text="")
            self._after_label.configure(image=self._processed_tk, text="")
        except Exception as e:
            self._info_label.configure(text=f"预览失败: {e}")
            self._clear()

    def _make_thumbnail(self, img: Image.Image, max_size: int) -> Image.Image:
        w, h = img.size
        scale = max_size / max(w, h)
        if scale < 1.0:
            new_size = (int(w * scale), int(h * scale))
            return img.resize(new_size, Image.LANCZOS)
        return img.copy()

    def _clear(self):
        self._before_label.configure(image="", text="无图片")
        self._after_label.configure(image="", text="无图片")
        self._original_tk = None
        self._processed_tk = None

    def update_config(self, config):
        """Called when config changes to refresh the preview."""
        self.config = config
        if self._current_item:
            from core.ratio import find_closest_ratio, get_enabled_ratios
            enabled = get_enabled_ratios(config)
            if enabled:
                name, tr, diff = find_closest_ratio(self._current_item.width, self._current_item.height, enabled)
            self.show(self._current_item)
