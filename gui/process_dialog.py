"""Batch processing progress dialog with threading and cancellation."""

import tkinter as tk
from tkinter import ttk
import threading

from core.pipeline import process_batch


class ProcessDialog(tk.Toplevel):

    def __init__(self, parent, file_list: list, config):
        super().__init__(parent)
        self.title("批量处理中...")
        self.geometry("520x360")
        self.minsize(400, 250)
        self.transient(parent)
        self.grab_set()

        self._cancel_event = threading.Event()
        self._thread = None
        self._result = None
        self._file_list = file_list
        self._config = config

        self._build()
        self._center_on_parent()

        self._start()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _center_on_parent(self):
        self.update_idletasks()
        pw, ph = self.master.winfo_width(), self.master.winfo_height()
        px, py = self.master.winfo_rootx(), self.master.winfo_rooty()
        dw, dh = self.winfo_width(), self.winfo_height()
        x = px + (pw - dw) // 2
        y = py + (ph - dh) // 2
        self.geometry(f"+{x}+{y}")

    def _build(self):
        # Progress bar
        bar_frame = ttk.Frame(self)
        bar_frame.pack(fill=tk.X, padx=12, pady=(12, 4))
        self._progress = ttk.Progressbar(bar_frame, mode="determinate", maximum=len(self._file_list))
        self._progress.pack(fill=tk.X)
        self._progress_label = ttk.Label(bar_frame, text=f"0 / {len(self._file_list)}")
        self._progress_label.pack(anchor=tk.E, pady=(2, 0))

        # Status
        self._status_label = ttk.Label(self, text="准备中...")
        self._status_label.pack(fill=tk.X, padx=12, pady=2)

        # Log area
        log_frame = ttk.LabelFrame(self, text="日志", padding=4)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)
        self._log = tk.Text(log_frame, height=10, width=60, wrap=tk.WORD, state=tk.DISABLED,
                            font=("Consolas", 9))
        vsb = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self._log.yview)
        self._log.configure(yscrollcommand=vsb.set)
        self._log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        # Buttons
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=12, pady=(4, 12))
        self._cancel_btn = ttk.Button(btn_frame, text="取消", command=self._cancel)
        self._cancel_btn.pack(side=tk.RIGHT)
        self._close_btn = ttk.Button(btn_frame, text="关闭", command=self.destroy, state=tk.DISABLED)
        self._close_btn.pack(side=tk.RIGHT, padx=(4, 0))

    def _start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        def progress(index, total, filename, status):
            self.after(0, self._update_progress, index, total, filename, status)

        self._result = process_batch(self._file_list, self._config, progress, self._cancel_event)
        self.after(0, self._on_done)

    def _update_progress(self, index, total, filename, status):
        self._progress["value"] = index
        self._progress_label.configure(text=f"{index} / {total}")

        status_cn = {"processing": "处理中", "success": "成功", "skipped": "跳过", "failed": "失败"}
        self._status_label.configure(text=f"{status_cn.get(status, status)} — {filename}")

        if status in ("success", "skipped", "failed"):
            self._log.configure(state=tk.NORMAL)
            tag = status
            self._log.insert(tk.END, f"[{status_cn[status]}] {filename}\n", tag)
            self._log.see(tk.END)
            self._log.tag_configure("success", foreground="green")
            self._log.tag_configure("skipped", foreground="orange")
            self._log.tag_configure("failed", foreground="red")
            self._log.configure(state=tk.DISABLED)

    def _on_done(self):
        self._cancel_btn.configure(state=tk.DISABLED)
        self._close_btn.configure(state=tk.NORMAL)
        total, succeeded, skipped, failed, errors = self._result

        self._status_label.configure(
            text=f"完成 — 成功: {succeeded}, 跳过: {skipped}, 失败: {failed}")
        self._progress_label.configure(text=f"{total} / {total}")

        self._log.configure(state=tk.NORMAL)
        if errors:
            self._log.insert(tk.END, "\n--- 错误详情 ---\n", "failed")
            for e in errors:
                self._log.insert(tk.END, f"{e}\n", "failed")
        self._log.insert(tk.END, f"\n处理完成: 共 {total} 张, 成功 {succeeded}, 跳过 {skipped}, 失败 {failed}\n")
        self._log.configure(state=tk.DISABLED)

    def _cancel(self):
        self._cancel_event.set()
        self._status_label.configure(text="正在取消...")
        self._cancel_btn.configure(state=tk.DISABLED)

    def _on_close(self):
        if self._thread and self._thread.is_alive():
            self._cancel()
        else:
            self.destroy()
