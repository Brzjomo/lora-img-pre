"""Miscellaneous dialogs."""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from core.config import Config


def show_about(parent):
    t = tk.Toplevel(parent)
    t.title("关于 — LoRA 训练素材图片处理工具")
    t.geometry("360x240")
    t.resizable(False, False)
    t.transient(parent)
    t.grab_set()

    bg = ttk.Style().lookup("TFrame", "background") or "#f0f0f0"
    t.configure(bg=bg)

    frame = ttk.Frame(t, padding=16)
    frame.pack(fill=tk.BOTH, expand=True)

    ttk.Label(frame, text="LoRA 训练素材图片处理工具", font=("", 14, "bold")).pack(pady=(12, 4))
    ttk.Label(frame, text="v1.0", foreground="#888").pack()
    ttk.Label(frame, text="\n智能比例匹配 · 无损加边 · 批量处理\n"
                          "支持 PNG/JPEG/WebP/AVIF/HEIC 等格式",
              justify=tk.CENTER).pack(pady=8)
    ttk.Button(frame, text="确定", command=t.destroy).pack(pady=(8, 0))

    t.update_idletasks()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    dw, dh = t.winfo_width(), t.winfo_height()
    x = px + (pw - dw) // 2
    y = py + (ph - dh) // 2
    t.geometry(f"+{x}+{y}")

    t.wait_window()


def save_config_dialog(parent, config: Config):
    """Prompt user to save config to file."""
    path = filedialog.asksaveasfilename(
        parent=parent,
        title="保存配置",
        defaultextension=".json",
        filetypes=[("JSON 文件", "*.json")],
    )
    if path:
        config.save(path)
        return True
    return False


def load_config_dialog(parent) -> Config | None:
    """Prompt user to load config from file."""
    path = filedialog.askopenfilename(
        parent=parent,
        title="加载配置",
        filetypes=[("JSON 文件", "*.json")],
    )
    if path:
        try:
            return Config.load(path)
        except Exception as e:
            messagebox.showerror("错误", f"加载配置失败:\n{e}", parent=parent)
    return None
