# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from collections.abc import Callable
from typing import Any

from customtkinter import CTkButton, CTkFrame


class BrushPalette(CTkFrame):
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

        CTkButton(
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

        self._second_color_btn = CTkButton(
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

        self._main_color_btn = CTkButton(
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
