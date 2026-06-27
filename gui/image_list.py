"""Center panel: image list with Treeview and control buttons."""

import tkinter as tk
from tkinter import ttk, filedialog
from pathlib import Path
import threading

from core.file_scanner import scan_paths, quick_info
from core.ratio import find_closest_ratio, get_enabled_ratios, is_within_tolerance


class ImageItem:
    """Represents one image in the list with its metadata."""

    __slots__ = ("path", "width", "height", "format", "file_size",
                 "matched_ratio", "target_value", "log_diff", "within_tolerance", "action")

    def __init__(self, info: dict):
        self.path: Path = info["path"]
        self.width: int = info["width"]
        self.height: int = info["height"]
        self.format: str = info["format"]
        self.file_size: int = info["file_size"]
        self.matched_ratio: str = ""
        self.target_value: float = 0.0
        self.log_diff: float = 0.0
        self.within_tolerance: bool = False
        self.action: str = ""

    def analyze(self, config):
        """Recompute ratio matching and action based on current config."""
        enabled = get_enabled_ratios(config)
        if not enabled:
            self.action = "无可用比例"
            return
        name, tr, diff = find_closest_ratio(self.width, self.height, enabled)
        self.matched_ratio = name
        self.target_value = tr
        self.log_diff = diff
        self.within_tolerance = is_within_tolerance(diff, config.tolerance_pct)

        actions = []
        r = max(self.width, self.height) / min(self.width, self.height)
        if not self.within_tolerance:
            actions.append(f"加边至 {name}")
        largest = max(self.width, self.height)
        if largest > config.max_size:
            actions.append(f"缩放到 {config.max_size}px")
        ext = self.path.suffix.lower()
        from core.processor import UNSUPPORTED_EXTENSIONS
        if config.convert_unsupported and ext in UNSUPPORTED_EXTENSIONS:
            actions.append(f"转换为 {config.output_format}")
        self.action = ", ".join(actions) if actions else "无需处理"


class ImageListPanel(ttk.Frame):

    def __init__(self, parent, config, on_selection_changed=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.config = config
        self._on_selection_changed = on_selection_changed
        self._items: list[ImageItem] = []
        self._build()

    def _build(self):
        # Treeview
        columns = ("filename", "dimensions", "format", "ratio", "action")
        self._tree = ttk.Treeview(self, columns=columns, show="headings", selectmode="extended")
        self._tree.heading("filename", text="文件名")
        self._tree.heading("dimensions", text="尺寸")
        self._tree.heading("format", text="格式")
        self._tree.heading("ratio", text="匹配比例")
        self._tree.heading("action", text="处理动作")

        self._tree.column("filename", width=160, minwidth=80)
        self._tree.column("dimensions", width=90, minwidth=60)
        self._tree.column("format", width=50, minwidth=40)
        self._tree.column("ratio", width=80, minwidth=60)
        self._tree.column("action", width=140, minwidth=80)

        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self._tree.bind("<<TreeviewSelect>>", self._on_select)
        self._tree.bind("<Delete>", lambda e: self.remove_selected())
        self._tree.bind("<Double-1>", lambda e: self.remove_selected())

        # Button bar
        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))

        ttk.Button(btn_frame, text="添加文件", command=self.add_files).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="添加文件夹", command=self.add_folder).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="移除选中", command=self.remove_selected).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="清空", command=self.clear).pack(side=tk.LEFT, padx=2)

        self._count_label = ttk.Label(btn_frame, text="")
        self._count_label.pack(side=tk.RIGHT, padx=4)

    def _on_select(self, event=None):
        sel = self._tree.selection()
        if self._on_selection_changed:
            items = [self._items[int(i[1:])] for i in sel if i.startswith("I")]
            self._on_selection_changed(items[0] if len(items) == 1 else None)

    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="选择图片文件",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.webp *.bmp *.gif *.tiff *.tif"),
                       ("所有文件", "*.*")],
        )
        if paths:
            self._add_paths(list(paths))

    def add_folder(self):
        d = filedialog.askdirectory(title="选择包含图片的文件夹")
        if d:
            self._add_paths([d])

    def _add_paths(self, paths: list[str]):
        files = scan_paths(paths, recursive=True)
        new_items = []
        existing = {item.path for item in self._items}
        for f in files:
            if f in existing:
                continue
            info = quick_info(f)
            if info is None:
                continue
            item = ImageItem(info)
            item.analyze(self.config)
            new_items.append(item)
        if new_items:
            self._items.extend(new_items)
            self._rebuild_tv()
        self._update_count()

    def remove_selected(self):
        sel = self._tree.selection()
        if not sel:
            return
        indices = sorted([int(i[1:]) for i in sel if i.startswith("I")], reverse=True)
        for idx in indices:
            if 0 <= idx < len(self._items):
                self._items.pop(idx)
        self._rebuild_tv()
        self._on_selection_changed(None)
        self._update_count()

    def clear(self):
        self._items.clear()
        self._rebuild_tv()
        self._on_selection_changed(None)
        self._update_count()

    def _rebuild_tv(self):
        self._tree.delete(*self._tree.get_children())
        for i, item in enumerate(self._items):
            dims = f"{item.width}x{item.height}"
            self._tree.insert("", tk.END, iid=f"I{i}", values=(
                item.path.name, dims, item.format, item.matched_ratio, item.action))

    def _update_count(self):
        self._count_label.configure(text=f"{len(self._items)} 张图片")

    def refresh_analysis(self):
        """Re-analyze all items with current config (called when config changes)."""
        for item in self._items:
            item.analyze(self.config)
        self._rebuild_tv()

    @property
    def items(self) -> list[ImageItem]:
        return list(self._items)
