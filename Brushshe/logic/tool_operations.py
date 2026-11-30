# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import math

import customtkinter as ctk
from ui import BrCanvas, Tooltip
from utils.common import rgb_tuple_to_rgba_tuple

from . import state


class ToolOperations:
    def __init__(self, canvas: BrCanvas, tool_config_docker: ctk.CTkFrame):
        self.canvas = canvas
        self.tool_config_docker = tool_config_docker

        self.support_size = False
        self.percent = False

    def set_tool(
        self,
        tool: str,
        tool_name: str,
        tool_size: int | None,
        from_: int | None,
        to: int | None,
        cursor: str,
        percent: bool = False,
    ):
        state.current_tool = tool

        for event in self.canvas.bind():
            self.canvas.unbind(event)

        for child in self.tool_config_docker.winfo_children():
            child.destroy()

        self.tool_label = ctk.CTkLabel(self.tool_config_docker, text=None)
        self.tool_label.pack(side="left", padx=1)

        if tool_size is None and from_ is None and to is None:
            self.support_size = False
            self.tool_label.configure(text=tool_name)
        else:
            self.support_size = True
            self.tool_label.configure(text=tool_name + ":")

            state.tool_size = tool_size

            self.tool_size_slider = ctk.CTkSlider(
                self.tool_config_docker, command=self._change_tool_size, from_=from_, to=to
            )
            self.tool_size_slider.set(state.tool_size)
            self.tool_size_slider.pack(side="left", padx=1)

            self.tool_size_tooltip = Tooltip(self.tool_size_slider, message=state.tool_size)

            self.tool_size_label = ctk.CTkLabel(self.tool_config_docker, text=None)
            self.tool_size_label.pack(side="left", padx=5)

            self.percent = percent
            if self.percent:
                self.tool_size_label.configure(text=f"{state.tool_size} %")
            else:
                self.tool_size_label.configure(text=state.tool_size)

        self.canvas.configure(cursor=cursor)
        self.canvas.delete("tools")

    def change_tool_size_bind(self, event=None, delta: int = 1):
        max_sizes = {
            "brush": 50,
            "r-brush": 50,
            "eraser": 50,
            "shape": 50,
            "spray": 30,
            "sticker": 250,
            "text": 96,
            "insert": 500,
            "real size sticker": 500,
        }

        new_size = state.tool_size + delta
        new_size = max(new_size, 1)
        if max_sizes.get(state.current_tool):
            new_size = min(new_size, max_sizes[state.current_tool])

        self._change_tool_size(new_size)

    def _change_tool_size(self, value):
        if self.support_size:
            state.tool_size = int(value)

            self.tool_size_slider.set(state.tool_size)
            self.tool_size_tooltip.configure(message=state.tool_size)

            if self.percent:
                self.tool_size_label.configure(text=f"{state.tool_size} %")
            else:
                self.tool_size_label.configure(text=state.tool_size)
        else:
            print("The current tool does not support changing the size!")

    def get_tool_main_color(self) -> str | tuple[int, int, int, int]:
        if state.current_tool == "eraser":
            color = state.bg_color
            if self.canvas.image.mode == "RGBA":
                color = "#00000000"
        else:
            # For shape, etc.
            color = state.brush_color
            if self.canvas.image.mode == "RGBA":
                color = rgb_tuple_to_rgba_tuple(self._rgb_color_to_tuple(color), 255)

        return color

    def _rgb_color_to_tuple(self, color: str) -> tuple[int, int, int]:
        try:
            rgb = self.canvas.winfo_rgb(color)
            r = math.floor(rgb[0] / 256)
            g = math.floor(rgb[1] / 256)
            b = math.floor(rgb[2] / 256)
        except Exception:
            return (0, 0, 0)

        return (r, g, b)
