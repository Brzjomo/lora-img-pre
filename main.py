"""LoRA Training Image Dataset Processor — Entry Point.

A GUI tool for preparing image datasets for LoRA training.
- Smart ratio matching and padding (no crop, no distortion)
- Batch processing with configurable output
- Format conversion for unsupported image types
"""

import sys
import tkinter as tk

from gui.app import App


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
