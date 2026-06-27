"""Main application window: menu bar, three-pane layout, status bar."""

import tkinter as tk
from tkinter import ttk, messagebox

from core.config import Config
from gui.settings_panel import SettingsPanel
from gui.image_list import ImageListPanel
from gui.preview_panel import PreviewPanel
from gui.process_dialog import ProcessDialog
from gui.dialogs import show_about, save_config_dialog, load_config_dialog


WINDOW_TITLE = "LoRA 训练素材图片处理工具"
WINDOW_SIZE = "1280x780"


class App:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.config = Config.load()

        self._setup_window()
        self._build_menu()
        self._build_layout()
        self._bind_keys()

        self.root.protocol("WM_DELETE_WINDOW", self._on_exit)

    def _setup_window(self):
        self.root.title(WINDOW_TITLE)
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(960, 560)

        # Style
        style = ttk.Style()
        style.theme_use("clam" if "clam" in style.theme_names() else style.theme_names()[0])

    def _build_menu(self):
        menubar = tk.Menu(self.root)
        self.root.configure(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="添加文件", accelerator="Ctrl+O", command=self._add_files)
        file_menu.add_command(label="添加文件夹", accelerator="Ctrl+Shift+O", command=self._add_folder)
        file_menu.add_separator()
        file_menu.add_command(label="保存配置...", command=self._save_config)
        file_menu.add_command(label="加载配置...", command=self._load_config)
        file_menu.add_separator()
        file_menu.add_command(label="退出", accelerator="Ctrl+Q", command=self._on_exit)
        menubar.add_cascade(label="文件", menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=lambda: show_about(self.root))
        menubar.add_cascade(label="帮助", menu=help_menu)

    def _build_layout(self):
        # PanedWindow for three columns
        self._paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        self._paned.pack(fill=tk.BOTH, expand=True)

        # Left: settings
        self._settings = SettingsPanel(self._paned, self.config, on_config_changed=self._on_config_changed)
        self._paned.add(self._settings, weight=0)

        # Center: image list
        self._image_list = ImageListPanel(self._paned, self.config, on_selection_changed=self._on_selection)
        self._paned.add(self._image_list, weight=1)

        # Right: preview
        self._preview = PreviewPanel(self._paned, self.config)
        self._paned.add(self._preview, weight=1)

        # Bottom bar
        bottom = ttk.Frame(self.root)
        bottom.pack(fill=tk.X, padx=8, pady=(2, 6))

        self._process_btn = ttk.Button(bottom, text="开始处理", command=self._process)
        self._process_btn.pack(side=tk.RIGHT, padx=(4, 0))

        self._preview_all_btn = ttk.Button(bottom, text="预览全部", command=self._preview_all)
        self._preview_all_btn.pack(side=tk.RIGHT, padx=2)

        self._status_label = ttk.Label(bottom, text="就绪", foreground="#888")
        self._status_label.pack(side=tk.LEFT)

    def _bind_keys(self):
        self.root.bind("<Control-o>", lambda e: self._add_files())
        self.root.bind("<Control-O>", lambda e: self._add_folder())
        self.root.bind("<Control-p>", lambda e: self._process())
        self.root.bind("<Control-P>", lambda e: self._process())
        self.root.bind("<Control-q>", lambda e: self._on_exit())
        self.root.bind("<Escape>", lambda e: None)  # prevent accidental close

    # --- Callbacks ---

    def _on_config_changed(self):
        self._image_list.refresh_analysis()
        self._preview.update_config(self.config)

    def _on_selection(self, item):
        self._preview.show(item)

    def _add_files(self):
        self._image_list.add_files()

    def _add_folder(self):
        self._image_list.add_folder()

    def _process(self):
        items = self._image_list.items
        if not items:
            messagebox.showinfo("提示", "请先添加图片。")
            return
        paths = [item.path for item in items]

        # Determine output directory
        self._status_label.configure(text="处理中...")
        out_dir = self._settings._out_dir_var.get()
        if not out_dir:
            # Default: output/ under the first input file's parent directory
            default_out = paths[0].parent / "output"
            self.config.output_dir = str(default_out)

        ProcessDialog(self.root, paths, self.config)

    def _preview_all(self):
        items = self._image_list.items
        if not items:
            messagebox.showinfo("提示", "请先添加图片。")
            return

        # Select all items to trigger individual preview
        tv = self._image_list._tree
        tv.selection_set(tv.get_children())
        # Show the first one in preview panel
        if items:
            self._preview.show(items[0])

    def _save_config(self):
        save_config_dialog(self.root, self.config)

    def _load_config(self):
        config = load_config_dialog(self.root)
        if config:
            self.config = config
            self._rebuild_settings()

    def _rebuild_settings(self):
        """Rebuild settings panel when config is loaded from file."""
        self._settings.destroy()
        self._settings = SettingsPanel(self._paned, self.config, on_config_changed=self._on_config_changed)
        self._paned.insert(0, self._settings, weight=0)
        self._image_list.config = self.config
        self._image_list.refresh_analysis()
        self._preview.config = self.config

    def _on_exit(self):
        if self.config:
            self.config.save()
        self.root.destroy()
