# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from typing import Any

from customtkinter import CTkButton, CTkEntry, CTkFrame


class IntSpinbox(CTkFrame):
    _PADDING = 3

    def __init__(self, master: Any, width: int = 150, height: int = 32, step_size: int = 1, **kwargs):
        super().__init__(master, width=width, height=height, **kwargs)

        self._step_size: int = step_size

        self.grid_columnconfigure((0, 2), weight=0)  # buttons don't expand
        self.grid_columnconfigure(1, weight=1)  # entry expands

        CTkButton(
            self,
            text="-",
            width=height - self._PADDING * 2,
            height=height - self._PADDING * 2,
            command=self._subtract_button_callback,
        ).grid(row=0, column=0, padx=(3, 0), pady=3)

        self._entry = CTkEntry(self, width=width - (2 * height), height=height - self._PADDING * 2, border_width=0)
        self._entry.grid(row=0, column=1, columnspan=1, padx=3, pady=3, sticky="ew")

        CTkButton(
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
