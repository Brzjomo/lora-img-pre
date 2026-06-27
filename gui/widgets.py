"""Reusable GUI widgets."""

import tkinter as tk
from tkinter import ttk, colorchooser


class LabeledSpinbox(ttk.Frame):
    """Label + Spinbox combo."""

    def __init__(self, parent, text: str, from_: int, to: int, default: int, width=6, **kwargs):
        super().__init__(parent, **kwargs)
        ttk.Label(self, text=text).pack(side=tk.LEFT, padx=(0, 4))
        self.var = tk.IntVar(value=default)
        sb = ttk.Spinbox(self, textvariable=self.var, from_=from_, to=to, width=width)
        sb.pack(side=tk.LEFT)

    def get(self) -> int:
        return self.var.get()

    def set(self, value: int):
        self.var.set(value)


class ColorPickerButton(ttk.Frame):
    """Button that shows current color and opens a color picker on click."""

    def __init__(self, parent, default_color: tuple = (0, 0, 0), **kwargs):
        super().__init__(parent, **kwargs)
        ttk.Label(self, text="加边颜色:").pack(side=tk.LEFT, padx=(0, 4))
        self.color = default_color
        self.swatch = tk.Canvas(self, width=24, height=24, highlightthickness=1,
                                highlightbackground="#888")
        self.swatch.pack(side=tk.LEFT, padx=(0, 4))
        self._draw_swatch()
        ttk.Button(self, text="选择...", command=self._pick).pack(side=tk.LEFT)
        self._callback = None

    def _draw_swatch(self):
        hex_color = f"#{self.color[0]:02x}{self.color[1]:02x}{self.color[2]:02x}"
        self.swatch.configure(bg=hex_color)

    def _pick(self):
        hex_color = f"#{self.color[0]:02x}{self.color[1]:02x}{self.color[2]:02x}"
        result = colorchooser.askcolor(hex_color, title="选择加边颜色")
        if result[0] is not None:
            self.color = tuple(int(c) for c in result[0])
            self._draw_swatch()

    def get(self) -> tuple:
        return self.color

    def set(self, color: tuple):
        self.color = tuple(color)
        self._draw_swatch()


class RatioCheckboxList(ttk.Frame):
    """Scrollable checkbox list for target ratios."""

    def __init__(self, parent, ratios: list[dict], on_change=None, **kwargs):
        super().__init__(parent, **kwargs)
        self._on_change = on_change
        self._vars: list[tuple[tk.BooleanVar, dict]] = []
        self._rebuild(ratios)

    def _rebuild(self, ratios: list[dict]):
        for w in self.winfo_children():
            w.destroy()
        self._vars.clear()
        for r in ratios:
            var = tk.BooleanVar(value=r["enabled"])
            cb = ttk.Checkbutton(self, text=r["name"], variable=var, command=self._changed)
            cb.pack(anchor=tk.W, pady=1)
            self._vars.append((var, r))

    def _changed(self):
        for var, r in self._vars:
            r["enabled"] = var.get()
        if self._on_change:
            self._on_change()

    def get_ratios(self) -> list[dict]:
        return self._vars[0][1] if self._vars else []  # list is mutated in place

    def set_ratios(self, ratios: list[dict]):
        self._rebuild(ratios)
