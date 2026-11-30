# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from collections.abc import Callable

from core.bhbrush import bh_draw_line
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageGrab, ImageOps, ImageStat
from ui import BrCanvas
from utils.translator import _

from . import state


class ImageOperations:
    def __init__(
        self,
        canvas: BrCanvas,
        get_tool_main_color: Callable,
        record_action: Callable,
        update_size: Callable,
        change_color: Callable,
    ):
        self.canvas = canvas
        self.get_tool_main_color = get_tool_main_color
        self.record_action = record_action
        self.update_size = update_size
        self.change_color = change_color

    def draw_line(self, x1, y1, x2, y2):
        color = self.get_tool_main_color()

        if self.canvas.selected_mask_img is None:
            bh_draw_line(state.draw, x1, y1, x2, y2, color, state.tool_size, state.brush_shape, state.current_tool)
        else:
            tmp_image = self.canvas.image.copy()
            tmp_draw = ImageDraw.Draw(tmp_image)
            bh_draw_line(tmp_draw, x1, y1, x2, y2, color, state.tool_size, state.brush_shape, state.current_tool)
            self.canvas.image.paste(tmp_image, (0, 0), self.canvas.selected_mask_img)
            del tmp_image

    def crop_picture(self, x1, y1, x2, y2):
        new_width = x2 - x1
        new_height = y2 - y1

        if self.canvas.image.mode == "RGBA":
            new_image = Image.new("RGBA", (new_width, new_height), "#00000000")
            new_image.paste(self.canvas.image, (-x1, -y1), self.canvas.image)
        else:
            new_image = Image.new("RGB", (new_width, new_height), state.bg_color)
            new_image.paste(self.canvas.image, (-x1, -y1))

        self.canvas.image = new_image
        state.draw = ImageDraw.Draw(self.canvas.image)
        self.canvas.selected_mask_img = None
        self._force_resize_canvas()
        self.canvas.update_canvas()

        self.record_action()

    def scale_picture(self, new_width: int, new_height: int):
        scaled_image = self.canvas.image.resize((new_width, new_height), Image.NEAREST)
        self.canvas.image = scaled_image
        self.picture_postconfigure()

    def replace_picture(self, image: Image.Image):
        self.canvas.image = image
        self.picture_postconfigure()

    def rotate(self, degree: int):
        rotated_image = self.canvas.image.rotate(degree, expand=True)
        self.canvas.image = rotated_image
        self.picture_postconfigure()

    def remove_white_background(self):
        transparent_bg_img = self.canvas.image.convert("RGBA")
        datas = transparent_bg_img.getdata()

        new_data = []
        for item in datas:
            if item[0] > 240 and item[1] > 240 and item[2] > 240:
                new_data.append((0, 0, 0, 0))  # Lines with zeroes compressed better.
            else:
                new_data.append(item)

        transparent_bg_img.putdata(new_data)
        self.canvas.image = transparent_bg_img
        self.picture_postconfigure()

    def paste_from_clipboard(self):
        pasted_img = ImageGrab.grabclipboard()
        state.bg_color = "white"
        self.canvas.image = pasted_img
        self.picture_postconfigure()

    def picture_postconfigure(self):
        self.canvas.delete("tools")

        state.draw = ImageDraw.Draw(self.canvas.image)

        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self._force_resize_canvas()
        self.canvas.update_canvas()

        self.record_action()

    def eyedropper(self, event):
        x, y = self.canvas.to_pict_xy(event.x, event.y)

        color = self.canvas.image.getpixel((x, y))
        if isinstance(color, tuple):
            color = color[:3]

        obtained_color = "#{:02x}{:02x}{:02x}".format(*color)

        self.change_color(obtained_color)

    def get_contrast_color(self) -> str:
        stat = ImageStat.Stat(self.canvas.image)
        r, g, b = stat.mean[:3]
        contrast_color = "#232323" if (r + g + b) / 3 > 127 else "#e8e8e8"

        return contrast_color

    def apply_frame(self, frame: Image.Image):
        resized_frame = frame.resize((self.canvas.image.width, self.canvas.image.height))
        self.canvas.image.paste(resized_frame, (0, 0), resized_frame)
        self.canvas.update_canvas()
        self.record_action()

    def apply_effect(self, effect_name: str):
        if effect_name == _("Blur"):
            result = self.canvas.image.copy().filter(ImageFilter.GaussianBlur(radius=state.tool_size))
        elif effect_name == _("Detail"):
            result = ImageEnhance.Sharpness(self.canvas.image.copy()).enhance(state.tool_size)
        elif effect_name == _("Contour"):
            result = self.canvas.image.copy().filter(ImageFilter.CONTOUR)
        elif effect_name == _("Grayscale"):
            result = ImageOps.grayscale(self.canvas.image.copy())
        elif effect_name == _("Mirror"):
            result = ImageOps.mirror(self.canvas.image.copy())
        elif effect_name == _("Metal"):
            result = self.canvas.image.copy().filter(ImageFilter.EMBOSS)
        elif effect_name == _("Inversion"):
            result = ImageOps.invert(self.canvas.image.copy())
        elif effect_name == _("Brightness"):
            result = ImageEnhance.Brightness(self.canvas.image.copy()).enhance(state.tool_size / 10)
        elif effect_name == _("Contrast"):
            result = ImageEnhance.Contrast(self.canvas.image.copy()).enhance(state.tool_size / 10)
        else:
            return

        if self.canvas.selected_mask_img is None:
            self.canvas.image = result
            state.draw = ImageDraw.Draw(self.canvas.image)
        else:
            self.canvas.image.paste(result, (0, 0), self.canvas.selected_mask_img)

        self.canvas.update_canvas()
        self.record_action()

    def _force_resize_canvas(self):
        self.canvas.force_resize_canvas()
        self.update_size()
