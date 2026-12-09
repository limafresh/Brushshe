# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Fork of Akascape's CTkToolTip"""

import time
from tkinter import Event
from typing import Any

from customtkinter import CTkFrame, CTkLabel, CTkToplevel


class Tooltip(CTkToplevel):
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

        frame = CTkFrame(self, border_width=1)
        frame.pack(padx=0, pady=0, fill="both", expand=True)

        self._message_label = CTkLabel(frame, text=message)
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
