"""Left panel: settings controls bound to a Config instance."""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from .widgets import ColorPickerButton, RatioCheckboxList


class SettingsPanel(ttk.Frame):

    def __init__(self, parent, config, on_config_changed=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.config = config
        self._on_config_changed = on_config_changed
        self._build()

    def _build(self):
        # --- Target ratios ---
        ratio_frame = ttk.LabelFrame(self, text="目标比例", padding=6)
        ratio_frame.pack(fill=tk.X, padx=4, pady=(4, 2))

        self._ratio_list = RatioCheckboxList(ratio_frame, self.config.target_ratios,
                                             on_change=self._notify_change)
        self._ratio_list.pack(fill=tk.X)

        # --- Tolerance ---
        tol_frame = ttk.Frame(self)
        tol_frame.pack(fill=tk.X, padx=4, pady=2)
        ttk.Label(tol_frame, text="容差 (%):").pack(side=tk.LEFT, padx=(0, 4))
        self._tol_var = tk.DoubleVar(value=self.config.tolerance_pct)
        ttk.Scale(tol_frame, from_=0.1, to=10.0, variable=self._tol_var,
                  orient=tk.HORIZONTAL, command=self._on_tol_changed).pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._tol_label = ttk.Label(tol_frame, text=f"{self.config.tolerance_pct:.1f}%", width=5)
        self._tol_label.pack(side=tk.LEFT, padx=(4, 0))

        # --- Max size ---
        size_frame = ttk.Frame(self)
        size_frame.pack(fill=tk.X, padx=4, pady=2)
        ttk.Label(size_frame, text="最大尺寸:").pack(side=tk.LEFT, padx=(0, 4))
        self._size_var = tk.IntVar(value=self.config.max_size)
        sb = ttk.Spinbox(size_frame, textvariable=self._size_var, from_=64, to=8192,
                         increment=64, width=6, command=self._notify_change)
        sb.pack(side=tk.LEFT)
        sb.bind("<FocusOut>", lambda e: self._notify_change())

        # --- Output format ---
        fmt_frame = ttk.LabelFrame(self, text="输出格式", padding=6)
        fmt_frame.pack(fill=tk.X, padx=4, pady=(4, 2))
        self._fmt_var = tk.StringVar(value=self.config.output_format)
        ttk.Radiobutton(fmt_frame, text="PNG", value="PNG", variable=self._fmt_var,
                        command=self._notify_change).pack(anchor=tk.W)
        jpg_frame = ttk.Frame(fmt_frame)
        jpg_frame.pack(anchor=tk.W, fill=tk.X)
        ttk.Radiobutton(jpg_frame, text="JPEG", value="JPEG", variable=self._fmt_var,
                        command=self._notify_change).pack(side=tk.LEFT)
        ttk.Label(jpg_frame, text="质量:").pack(side=tk.LEFT, padx=(8, 2))
        self._quality_var = tk.IntVar(value=self.config.output_quality)
        ttk.Spinbox(jpg_frame, textvariable=self._quality_var, from_=1, to=100,
                    width=4, command=self._notify_change).pack(side=tk.LEFT)
        self._quality_var.trace_add("write", lambda *a: self._notify_change())

        # --- Pad color ---
        pad_frame = ttk.LabelFrame(self, text="加边设置", padding=6)
        pad_frame.pack(fill=tk.X, padx=4, pady=(4, 2))

        self._color_picker = ColorPickerButton(pad_frame, default_color=self.config.pad_color)
        self._color_picker.pack(anchor=tk.W, pady=(0, 4))

        # Pad mode
        mode_frame = ttk.Frame(pad_frame)
        mode_frame.pack(fill=tk.X, pady=2)
        ttk.Label(mode_frame, text="加边模式:").pack(side=tk.LEFT, padx=(0, 4))
        self._mode_var = tk.StringVar(value=self.config.pad_mode)
        ttk.Combobox(mode_frame, textvariable=self._mode_var, values=["solid", "mirror"],
                     state="readonly", width=10).pack(side=tk.LEFT)
        self._mode_var.trace_add("write", lambda *a: self._notify_change())

        # --- Output directory ---
        out_frame = ttk.LabelFrame(self, text="输出目录", padding=6)
        out_frame.pack(fill=tk.X, padx=4, pady=(4, 2))
        dir_row = ttk.Frame(out_frame)
        dir_row.pack(fill=tk.X)
        self._out_dir_var = tk.StringVar(value=self.config.output_dir)
        ttk.Entry(dir_row, textvariable=self._out_dir_var).pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(dir_row, text="浏览...", command=self._browse_output).pack(side=tk.LEFT, padx=(4, 0))

        auto_label = ttk.Label(out_frame, text="(留空则自动在输入目录下创建 output/)", foreground="#888")
        auto_label.pack(anchor=tk.W, pady=(2, 0))

        # --- Other options ---
        opt_frame = ttk.LabelFrame(self, text="其他", padding=6)
        opt_frame.pack(fill=tk.X, padx=4, pady=(4, 2))
        self._keep_subdirs_var = tk.BooleanVar(value=self.config.keep_subdirs)
        ttk.Checkbutton(opt_frame, text="保留子目录结构", variable=self._keep_subdirs_var,
                        command=self._notify_change).pack(anchor=tk.W)
        self._convert_var = tk.BooleanVar(value=self.config.convert_unsupported)
        ttk.Checkbutton(opt_frame, text="自动转换不支持的格式", variable=self._convert_var,
                        command=self._notify_change).pack(anchor=tk.W)
        self._rename_var = tk.BooleanVar(value=self.config.rename_sequential)
        ttk.Checkbutton(opt_frame, text="按数字重命名 (1, 2, 3...)", variable=self._rename_var,
                        command=self._notify_change).pack(anchor=tk.W)

    def _on_tol_changed(self, val):
        self._tol_label.configure(text=f"{float(val):.1f}%")
        self._notify_change()

    def _browse_output(self):
        d = filedialog.askdirectory(title="选择输出目录")
        if d:
            self._out_dir_var.set(d)
            self._notify_change()

    def _notify_change(self):
        self._sync_to_config()
        if self._on_config_changed:
            self._on_config_changed()

    def _sync_to_config(self):
        self.config.tolerance_pct = self._tol_var.get()
        self.config.max_size = self._size_var.get()
        self.config.output_format = self._fmt_var.get()
        self.config.output_quality = self._quality_var.get()
        self.config.pad_color = self._color_picker.get()
        self.config.pad_mode = self._mode_var.get()
        self.config.output_dir = self._out_dir_var.get()
        self.config.keep_subdirs = self._keep_subdirs_var.get()
        self.config.convert_unsupported = self._convert_var.get()
        self.config.rename_sequential = self._rename_var.get()

    def get_config(self):
        self._sync_to_config()
        return self.config
