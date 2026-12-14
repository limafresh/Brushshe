# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from collections.abc import Callable
from tkinter import Event

from constants import Constants
from core import draw_line
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps, ImageStat
from ui import BrCanvas

from . import state


class ImageOperations:
    def __init__(
        self,
        canvas: BrCanvas,
        get_tool_main_color: Callable,
        record_action: Callable,
        change_color: Callable,
    ):
        self._canvas = canvas
        self._get_tool_main_color = get_tool_main_color
        self._record_action = record_action
        self._change_color = change_color

    def draw_line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: str | None = None,
        thickness: float | None = None,
        shape: str | None = None,
    ):
        if color is None:
            color = self._get_tool_main_color()
        if thickness is None:
            thickness = state.tool_size
        if shape is None:
            shape = state.brush_shape

        if self._canvas.selected_mask_img is None:
            draw_line(state.draw, x1, y1, x2, y2, color, thickness, shape, state.current_tool)
        else:
            tmp_image = self._canvas.image.copy()
            tmp_draw = ImageDraw.Draw(tmp_image)
            draw_line(tmp_draw, x1, y1, x2, y2, color, thickness, shape, state.current_tool)
            self._canvas.image.paste(tmp_image, (0, 0), self._canvas.selected_mask_img)
            del tmp_image

    def crop_picture(self, x1: float, y1: float, x2: float, y2: float):
        new_width = x2 - x1
        new_height = y2 - y1

        if self._canvas.image.mode == "RGBA":
            new_image = Image.new("RGBA", (new_width, new_height), "#00000000")
            new_image.paste(self._canvas.image, (-x1, -y1), self._canvas.image)
        else:
            new_image = Image.new("RGB", (new_width, new_height), state.bg_color)
            new_image.paste(self._canvas.image, (-x1, -y1))

        self._canvas.image = new_image
        state.draw = ImageDraw.Draw(self._canvas.image)
        self._canvas.selected_mask_img = None
        self._canvas.force_resize()
        self._canvas.update_canvas()

        self._record_action()

    def scale_picture(self, new_width: int, new_height: int):
        scaled_image = self._canvas.image.resize((new_width, new_height), Image.NEAREST)
        self._canvas.image = scaled_image
        self.picture_postconfigure()

    def replace_picture(self, image: Image.Image):
        self._canvas.image = image
        self.picture_postconfigure()

    def rotate(self, degree: int):
        rotated_image = self._canvas.image.rotate(degree, expand=True)
        self._canvas.image = rotated_image
        self.picture_postconfigure()

    def rotate_right(self):
        self.rotate(-90)

    def rotate_left(self):
        self.rotate(90)

    def remove_white_background(self):
        transparent_bg_img = self._canvas.image.convert("RGBA")
        datas = transparent_bg_img.getdata()

        new_data = []
        for item in datas:
            if item[0] > 240 and item[1] > 240 and item[2] > 240:
                new_data.append((0, 0, 0, 0))  # Lines with zeroes compressed better.
            else:
                new_data.append(item)

        transparent_bg_img.putdata(new_data)
        self._canvas.image = transparent_bg_img
        self.picture_postconfigure()

    def picture_postconfigure(self):
        self._canvas.delete(self._canvas.TAG)

        state.draw = ImageDraw.Draw(self._canvas.image)

        self._canvas.xview_moveto(0)
        self._canvas.yview_moveto(0)
        self._canvas.force_resize()
        self._canvas.update_canvas()

        self._record_action()

    def eyedropper(self, event: Event):
        x, y = self._canvas.to_pict_xy(event.x, event.y)

        color = self._canvas.image.getpixel((x, y))
        if isinstance(color, tuple):
            color = color[:3]

        obtained_color = "#{:02x}{:02x}{:02x}".format(*color)

        self._change_color(obtained_color)

    def get_contrast_color(self) -> str:
        stat = ImageStat.Stat(self._canvas.image)
        r, g, b = stat.mean[:3]
        contrast_color = "#232323" if (r + g + b) / 3 > 127 else "#e8e8e8"

        return contrast_color

    def apply_frame(self, frame: Image.Image):
        resized_frame = frame.resize((self._canvas.image.width, self._canvas.image.height))
        self._canvas.image.paste(resized_frame, (0, 0), resized_frame)
        self._canvas.update_canvas()
        self._record_action()

    def apply_effect(self, effect_name: str):
        if effect_name not in Constants.EFFECT_VALUES:
            print("Invalid effect name")
            return

        if effect_name == "Blur":
            result = self._canvas.image.copy().filter(ImageFilter.GaussianBlur(radius=state.tool_size))
        elif effect_name == "Detail":
            result = ImageEnhance.Sharpness(self._canvas.image.copy()).enhance(state.tool_size)
        elif effect_name == "Contour":
            result = self._canvas.image.copy().filter(ImageFilter.CONTOUR)
        elif effect_name == "Grayscale":
            result = ImageOps.grayscale(self._canvas.image.copy())
        elif effect_name == "Mirror":
            result = ImageOps.mirror(self._canvas.image.copy())
        elif effect_name == "Metal":
            result = self._canvas.image.copy().filter(ImageFilter.EMBOSS)
        elif effect_name == "Inversion":
            result = ImageOps.invert(self._canvas.image.copy())
        elif effect_name == "Brightness":
            result = ImageEnhance.Brightness(self._canvas.image.copy()).enhance(state.tool_size / 10)
        elif effect_name == "Contrast":
            result = ImageEnhance.Contrast(self._canvas.image.copy()).enhance(state.tool_size / 10)

        if self._canvas.selected_mask_img is None:
            self._canvas.image = result
            state.draw = ImageDraw.Draw(self._canvas.image)
        else:
            self._canvas.image.paste(result, (0, 0), self._canvas.selected_mask_img)

        self._canvas.update_canvas()
        self._record_action()
