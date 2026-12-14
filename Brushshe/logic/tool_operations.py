# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import math
from tkinter import Event

import customtkinter as ctk
from constants import Constants
from core.gradient_fill import DIRECTIONS
from PIL import Image
from ui import BrCanvas, Tooltip
from utils.common import resource, rgb_tuple_to_rgba_tuple
from utils.translator import _

from . import state
from .edit_tools import EditTools
from .image_operations import ImageOperations
from .paint_tools import PaintTools


class ToolOperations:
    def __init__(self, canvas: BrCanvas, tool_config_docker: ctk.CTkFrame):
        self._canvas = canvas
        self._tool_config_docker = tool_config_docker

        self._support_size: bool = False
        self._percent: bool = False

        self._paint_tools: PaintTools | None = None
        self._edit_tools: EditTools | None = None
        self._image_ops: ImageOperations | None = None

        self._gradient_fill_directions: dict[str, str] = {_(direction): direction for direction in DIRECTIONS}
        self._effects_dict: dict[str, str] = {_(effect): effect for effect in Constants.EFFECTS_VALUES}
        self._current_font: str = "Open Sans"

        self._is_gradient_fill = ctk.BooleanVar(value=False)
        self._is_insert_smoothing = ctk.BooleanVar(value=False)
        self._is_sticker_use_real_size = ctk.BooleanVar(value=False)

    def set_tool(
        self,
        tool: str,
        tool_name: str,
        tool_size: int | None,
        from_: int | None,
        to: int | None,
        cursor: str,
        percent: bool = False,
        change_brush_shape: bool = False,
    ):
        state.current_tool = tool

        for event in self._canvas.bind():
            if event not in self._canvas.keep_events:
                self._canvas.unbind(event)

        for child in self._tool_config_docker.winfo_children():
            child.destroy()

        self.tool_label = ctk.CTkLabel(self._tool_config_docker, text=None)
        self.tool_label.pack(side="left", padx=1)

        if tool_size is None and from_ is None and to is None:
            self._support_size = False
            self.tool_label.configure(text=tool_name)
        else:
            self._support_size = True
            self.tool_label.configure(text=tool_name + ":")

            state.tool_size = tool_size

            self.tool_size_slider = ctk.CTkSlider(
                self._tool_config_docker, command=self._change_tool_size, from_=from_, to=to
            )
            self.tool_size_slider.set(state.tool_size)
            self.tool_size_slider.pack(side="left", padx=1)

            self.tool_size_tooltip = Tooltip(self.tool_size_slider, message=state.tool_size)

            self.tool_size_label = ctk.CTkLabel(self._tool_config_docker, text=None)
            self.tool_size_label.pack(side="left", padx=5)

            self._percent = percent
            if self._percent:
                self.tool_size_label.configure(text=f"{state.tool_size} %")
            else:
                self.tool_size_label.configure(text=state.tool_size)

        if change_brush_shape:
            segmented_button = ctk.CTkSegmentedButton(
                self._tool_config_docker, values=["●", "■"], command=self._change_brush_shape
            )
            segmented_button.set({"circle": "●", "square": "■"}[state.brush_shape])
            segmented_button.pack(side="left", padx=5)

        self._add_widgets_for_individual_tools()

        self._canvas.configure(cursor=cursor)
        self._canvas.delete(self._canvas.TAG)

    def _change_brush_shape(self, value: str):
        state.brush_shape = {"●": "circle", "■": "square"}[value]

    def get_tool_size(self) -> int:
        return state.tool_size

    def get_brush_shape(self) -> str:
        return state.brush_shape

    def change_tool_size_bind(self, event: Event | None = None, delta: int = 1):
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
        if self._support_size:
            state.tool_size = int(value)

            self.tool_size_slider.set(state.tool_size)
            self.tool_size_tooltip.set(state.tool_size)

            if self._percent:
                self.tool_size_label.configure(text=f"{state.tool_size} %")
            else:
                self.tool_size_label.configure(text=state.tool_size)
        else:
            print("The current tool does not support changing the size!")

    def get_tool_main_color(self) -> str | tuple[int, int, int, int]:
        if state.current_tool == "eraser":
            color = state.bg_color
            if self._canvas.image.mode == "RGBA":
                color = "#00000000"
        else:
            # For shape, etc.
            color = state.brush_color
            if self._canvas.image.mode == "RGBA":
                color = rgb_tuple_to_rgba_tuple(self._rgb_color_to_tuple(color), 255)

        return color

    def _rgb_color_to_tuple(self, color: str) -> tuple[int, int, int]:
        try:
            rgb = self._canvas.winfo_rgb(color)
            r = math.floor(rgb[0] / 256)
            g = math.floor(rgb[1] / 256)
            b = math.floor(rgb[2] / 256)
        except Exception:
            return (0, 0, 0)

        return (r, g, b)

    def bind_providers(self, paint_tools: PaintTools, edit_tools: EditTools, image_ops: ImageOperations):
        self._paint_tools = paint_tools
        self._edit_tools = edit_tools
        self._image_ops = image_ops

    def _add_widgets_for_individual_tools(self):
        if self._paint_tools is None or self._edit_tools is None or self._image_ops is None:
            return

        if state.current_tool == "fill":
            ctk.CTkCheckBox(
                self._tool_config_docker,
                text=_("Gradient"),
                variable=self._is_gradient_fill,
                command=self._toggle_gradient_fill,
            ).pack(side="left", padx=5)

            ctk.CTkOptionMenu(
                self._tool_config_docker,
                values=list(self._gradient_fill_directions.keys()),
                command=self._change_gradient_fill_direction,
            ).pack(side="left", padx=1)
        elif state.current_tool == "text":
            text_entry = ctk.CTkEntry(self._tool_config_docker, placeholder_text=_("Enter text..."))
            text_entry.pack(side="left", padx=5)
            text_entry.bind("<KeyRelease>", self._update_text_content)

            font_optionmenu = ctk.CTkOptionMenu(
                self._tool_config_docker,
                values=Constants.FONTS,
                dynamic_resizing=False,
                command=self._font_optionmenu_callback,
            )
            font_optionmenu.set(self._current_font)
            font_optionmenu.pack(side="left", padx=1)
        elif state.current_tool == "insert":
            ctk.CTkCheckBox(
                self._tool_config_docker,
                text=_("Smoothing"),
                variable=self._is_insert_smoothing,
                command=self._toggle_insert_smoothing,
            ).pack(side="left", padx=5)
        elif state.current_tool in ["sticker", "real size sticker"]:
            ctk.CTkCheckBox(
                self._tool_config_docker,
                text=_("Use real size"),
                variable=self._is_sticker_use_real_size,
                command=self.set_current_sticker,
            ).pack(side="left", padx=5)
        elif state.current_tool == "effects":
            effects_optionmenu = ctk.CTkOptionMenu(self._tool_config_docker, values=list(self._effects_dict.keys()))
            effects_optionmenu.pack(side="left", padx=5)

            ctk.CTkButton(
                self._tool_config_docker,
                text="OK",
                width=35,
                command=lambda: self._image_ops.apply_effect(self._effects_dict[effects_optionmenu.get()]),
            ).pack(side="left", padx=1)

    def _toggle_gradient_fill(self):
        self._paint_tools.is_gradient_fill = self._is_gradient_fill.get()

    def _change_gradient_fill_direction(self, choice: str):
        self._paint_tools.gradient_fill_direction = self._gradient_fill_directions[choice]

    def _update_text_content(self, event: Event):
        self._paint_tools.text_content = event.widget.get()

    def _font_optionmenu_callback(self, value: str):
        self._current_font = value
        self._paint_tools.font_path = resource(Constants.FONTS_DICT.get(value))

    def _toggle_insert_smoothing(self):
        self._edit_tools.is_insert_smoothing = self._is_insert_smoothing.get()

    def set_current_sticker(self, sticker_image: Image.Image | None = None):
        if sticker_image:
            self.last_sticker_image = sticker_image

        if not self._is_sticker_use_real_size.get():
            self.set_tool("sticker", _("Stickers"), Constants.STICKER_SIZE, 10, 250, "cross")
        else:
            self.set_tool("real size sticker", _("Stickers"), 100, 1, 500, "cross", True)

        self._edit_tools.insert_simple(self.last_sticker_image)

    def effects(self):
        self.set_tool("effects", _("Effects"), 10, 1, 20, "circle")
