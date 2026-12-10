# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import time
from collections.abc import Callable
from tkinter import Event
from typing import Any

import customtkinter as ctk


class BrushPalette(ctk.CTkFrame):
    def __init__(
        self,
        master: Any,
        click_main_btn: Callable,
        click_second_btn: Callable,
        click_flip_btn: Callable,
        height: int = 40,
        width: int = 54,
        **kwargs,
    ):
        super().__init__(master, height=height, width=width, fg_color="transparent", **kwargs)

        self._main_color: str = "#000000"
        self._second_color: str = "#FFFFFF"

        ctk.CTkButton(
            self,
            text=None,
            width=12,
            height=12,
            border_width=0,
            corner_radius=0,
            command=click_flip_btn,
            fg_color="#707070",
            hover_color="#7f7f7f",
        ).place(x=32, y=0)

        self._second_color_btn = ctk.CTkButton(
            self,
            text=None,
            width=24,
            height=24,
            border_width=2,
            corner_radius=0,
            command=click_second_btn,
            fg_color=self._second_color,
            hover_color=self._second_color,
        )
        self._second_color_btn.place(x=22, y=14)

        self._main_color_btn = ctk.CTkButton(
            self,
            text=None,
            width=24,
            height=24,
            border_width=2,
            corner_radius=0,
            command=click_main_btn,
            fg_color=self._main_color,
            hover_color=self._main_color,
        )
        self._main_color_btn.place(x=6, y=2)

    @property
    def main_color(self) -> str:
        return self._main_color

    @main_color.setter
    def main_color(self, value: str):
        self._main_color = value
        self._main_color_btn.configure(fg_color=self._main_color, hover_color=self._main_color)

    @property
    def second_color(self) -> str:
        return self._second_color

    @second_color.setter
    def second_color(self, value: str):
        self._second_color = value
        self._second_color_btn.configure(fg_color=self._second_color, hover_color=self._second_color)


class IntSpinbox(ctk.CTkFrame):
    _PADDING = 3

    def __init__(self, master: Any, width: int = 150, height: int = 32, step_size: int = 1, **kwargs):
        super().__init__(master, width=width, height=height, **kwargs)

        self._step_size: int = step_size

        self.grid_columnconfigure((0, 2), weight=0)  # buttons don't expand
        self.grid_columnconfigure(1, weight=1)  # entry expands

        ctk.CTkButton(
            self,
            text="-",
            width=height - self._PADDING * 2,
            height=height - self._PADDING * 2,
            command=self._subtract_button_callback,
        ).grid(row=0, column=0, padx=(3, 0), pady=3)

        self._entry = ctk.CTkEntry(self, width=width - (2 * height), height=height - self._PADDING * 2, border_width=0)
        self._entry.grid(row=0, column=1, columnspan=1, padx=3, pady=3, sticky="ew")

        ctk.CTkButton(
            self,
            text="+",
            width=height - self._PADDING * 2,
            height=height - self._PADDING * 2,
            command=self._add_button_callback,
        ).grid(row=0, column=2, padx=(0, 3), pady=3)

        # default value
        self._entry.insert(0, "0")

    def _add_button_callback(self):
        try:
            value = int(self._entry.get()) + self._step_size
            self._entry.delete(0, "end")
            self._entry.insert(0, value)
        except ValueError:
            return

    def _subtract_button_callback(self):
        try:
            value = int(self._entry.get()) - self._step_size
            self._entry.delete(0, "end")
            self._entry.insert(0, value)
        except ValueError:
            return

    def get(self) -> int | None:
        try:
            return int(self._entry.get())
        except ValueError:
            return None

    def set(self, value: int):
        self._entry.delete(0, "end")
        self._entry.insert(0, str(int(value)))


class Tooltip(ctk.CTkToplevel):
    """Fork of Akascape's CTkToolTip"""

    _DELAY = 0.2
    _X_OFFSET = 20
    _Y_OFFSET = 10

    def __init__(self, widget: Any, message: str):
        super().__init__()

        self.withdraw()
        self.overrideredirect(True)

        self._widget = widget
        self._disable: bool = False
        self._status: str = "outside"
        self._last_moved: int | float = 0

        frame = ctk.CTkFrame(self, border_width=1)
        frame.pack(padx=0, pady=0, fill="both", expand=True)

        self._message_label = ctk.CTkLabel(frame, text=message)
        self._message_label.pack(fill="both", padx=10, pady=2, expand=True)

        self._widget.bind("<Enter>", self._on_enter, add="+")
        self._widget.bind("<Leave>", self._on_leave, add="+")
        self._widget.bind("<Motion>", self._on_enter, add="+")
        self._widget.bind("<B1-Motion>", self._on_enter, add="+")
        self._widget.bind("<Destroy>", lambda _: self._hide(), add="+")

    def _on_enter(self, event: Event):
        if self._disable:
            return
        self._last_moved = time.time()

        if self._status == "outside":
            self._status = "inside"

        root_width = self.winfo_screenwidth()
        widget_x = event.x_root
        space_on_right = root_width - widget_x
        text_width = self._message_label.winfo_reqwidth()
        offset_x = self._X_OFFSET
        if space_on_right < text_width + 20:  # Adjust the threshold as needed
            offset_x = -text_width - 20  # Negative offset when space is limited on the right side
        self.geometry(f"+{event.x_root + offset_x}+{event.y_root + self._Y_OFFSET}")
        self.after(int(self._DELAY * 1000), self._show)

    def _on_leave(self, event: Event):
        if self._disable:
            return
        self._status = "outside"
        self.withdraw()

    def _show(self):
        if not self._widget.winfo_exists():
            self._hide()
            return

        if self._status == "inside" and time.time() - self._last_moved >= self._DELAY:
            self._status = "visible"
            self.deiconify()

    def _hide(self):
        if not self.winfo_exists():
            return
        self.withdraw()
        self._disable = True

    def set(self, message: str):
        self._message_label.configure(text=message)
