# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import os
import sys
from collections import deque
from pathlib import Path

import customtkinter as ctk
import logic
from constants import Constants
from logic import state
from PIL import Image, ImageChops, ImageDraw
from ui import AskColor, messagebox
from utils.common import resource
from utils.config_loader import config, config_file_path
from utils.translator import _

from .addons import Addons


class BrushsheLogic(Addons):
    def __init__(self, ui):
        self.ui = ui

        self.undo_stack = deque(maxlen=config.getint("Brushshe", "undo_levels"))
        self.redo_stack = deque(maxlen=config.getint("Brushshe", "undo_levels"))
        self.autosave_var = ctk.BooleanVar(value=config.getboolean("Brushshe", "autosave"))
        self.use_title_menu = ctk.BooleanVar(value=config.getboolean("Brushshe", "use_title_menu"))
        self.hide_left_toolbar = ctk.BooleanVar(value=config.getboolean("Brushshe", "hide_left_toolbar"))

        self.is_reset_settings_after_exiting = ctk.BooleanVar(value=False)

        themes_folder = Path(resource("assets/themes"))
        self.color_themes = [
            str(path.relative_to(themes_folder).with_suffix("")) for path in themes_folder.rglob("*.json")
        ] + ctk.ThemeManager._built_in_themes

        for folder in [Constants.GALLERY_FOLDER, Constants.ADDONS_FOLDER]:
            if not folder.exists():
                folder.mkdir(parents=True)

    def after_gui_build(self):
        self.canvas_to_pict_xy = self.ui.canvas.to_pict_xy
        self.update_canvas = self.ui.canvas.update_canvas

        self.tool_ops = logic.ToolOperations(self.ui.canvas, self.ui.tool_config_docker)
        self.image_ops = logic.ImageOperations(
            self.ui.canvas, self.tool_ops.get_tool_main_color, self.record_action, self.update_size, self.change_color
        )
        self.file_ops = logic.FileOperations(
            self.ui, self.ui.canvas, self.image_ops.picture_postconfigure, self.update_size, self.record_action
        )
        self.paint_tools = logic.PaintTools(
            self.ui.canvas,
            self.tool_ops.set_tool,
            self.image_ops.draw_line,
            self.record_action,
        )
        self.shapes = logic.Shapes(
            self.ui.canvas,
            self.tool_ops.set_tool,
            self.image_ops.get_contrast_color,
            self.tool_ops.get_tool_main_color,
            self.record_action,
        )
        self.edit_tools = logic.EditTools(
            self.ui.canvas,
            self.tool_ops.set_tool,
            self.record_action,
            self.image_ops.crop_picture,
        )
        self.selection = logic.Selection(self.ui.canvas, self.tool_ops.set_tool)

        self.tool_ops.paint_tools = self.paint_tools
        self.tool_ops.edit_tools = self.edit_tools
        self.tool_ops.image_ops = self.image_ops

        tools_dict = {
            "brush": {"command": self.brush, "hotkey": "Ctrl+B"},
            "eraser": {"command": self.eraser, "hotkey": "Ctrl+E"},
            "fill": self.start_fill,
            "recoloring_brush": self.paint_tools.recoloring_brush,
            "spray": self.paint_tools.spray,
            "text": self.text_tool,
            "rectangle": lambda: self.shapes.create_shape("Rectangle"),
            "oval": lambda: self.shapes.create_shape("Oval"),
            "fill_rectangle": lambda: self.shapes.create_shape("Fill rectangle"),
            "fill_oval": lambda: self.shapes.create_shape("Fill oval"),
            "line": lambda: self.shapes.create_shape("Line"),
            "bezier": self.shapes.bezier,
            "cut": {"command": lambda: self.edit_tools.copy(deleted=True), "hotkey": "Ctrl+X"},
            "copy": {"command": self.edit_tools.copy, "hotkey": "Ctrl+C"},
            "insert": {"command": self.start_insert, "hotkey": "Ctrl+V"},
            "crop": self.edit_tools.crop,
            "rectangle_select": lambda: self.selection.select_by_shape(shape="rectangle"),
            "polygon_select": self.selection.select_by_polygon,
            "fuzzy_select": lambda: self.selection.select_by_color(fill_limit=True),
            "select_by_color": self.selection.select_by_color,
            "deselect_all": self.selection.deselect_all,
            "effects": self.effects,
        }

        self.panels = logic.Panels(self.ui.tools_frame, self.ui.palette_widget, tools_dict, self.change_color)

        self.panels.set_left_toolbar(False)
        if config.get("Brushshe", "palette") in Constants.STANDARD_PALETTES:
            self.panels.import_palette(resource(f"assets/palettes/{config.get('Brushshe', 'palette')}_palette.hex"))
        else:
            self.panels.import_palette(resource(config.get("Brushshe", "palette")))

        self.file_ops.new_picture(state.bg_color)
        self.brush()
        self.ui.update()  # Update interface before recalculate canvas.
        self.force_resize_canvas()
        self.update_canvas()
        self.selection.set_mask_type(config.getint("Brushshe", "mask"))

        if len(sys.argv) > 1:
            self.file_ops.open_image(sys.argv[1])

    def on_window_resize(self, event):
        # Update canvas after any resize window.
        if self.ui.canvas.zoom >= 1 and hasattr(self.ui, "canvas"):
            self.update_canvas()

    def force_resize_canvas(self):
        self.ui.canvas.force_resize_canvas()
        self.update_size()

    def update_size(self):
        self.ui.size_button.configure(text=f"{self.ui.canvas.image.width}x{self.ui.canvas.image.height}")

    def brush(self):
        self.paint_tools.brush()

    def eraser(self):
        self.paint_tools.brush(type="eraser")

    def start_fill(self):
        self.paint_tools.fill()

    def text_tool(self):
        self.paint_tools.text()

    def start_insert(self):
        self.edit_tools.insert()

    def when_closing(self):
        if (
            self.file_ops.saved_copy.mode != self.ui.canvas.image.mode
            or self.file_ops.saved_copy.size != self.ui.canvas.image.size
            or ImageChops.difference(self.file_ops.saved_copy, self.ui.canvas.image).getbbox()
        ):
            msg = messagebox.leave_brushshe(self.ui)
            if msg.get() == _("Save"):
                self.file_ops.save_current()
            if msg.get() != _("Yes"):
                return

        if self.is_reset_settings_after_exiting.get():
            os.remove(config_file_path)
        self.ui.destroy()

    def record_action(self):
        self.undo_stack.append(self.ui.canvas.image.copy())
        if self.autosave_var.get() and self.file_ops.current_file is not None:
            self.file_ops.save_current(autosave=True)

    def other_bg_color(self):
        askcolor = AskColor(title=_("Choose a different background color"), initial_color="#ffffff")
        obtained_bg_color = askcolor.get()
        if obtained_bg_color:
            self.file_ops.new_picture(obtained_bg_color)

    def undo(self):
        if len(self.undo_stack) > 1:
            tmp_image = self.undo_stack.pop()
            self.redo_stack.append(tmp_image)
            self.ui.canvas.image = self.undo_stack[-1].copy()
            state.draw = ImageDraw.Draw(self.ui.canvas.image)
            if self.ui.canvas.image.width != tmp_image.width or self.ui.canvas.image.height != tmp_image.height:
                self.ui.canvas.selected_mask_img = None
                self.force_resize_canvas()
            self.update_canvas()

    def redo(self):
        if len(self.redo_stack) > 0:
            tmp_image = self.redo_stack.pop().copy()
            is_resize = False
            if self.ui.canvas.image.width != tmp_image.width or self.ui.canvas.image.height != tmp_image.height:
                is_resize = True
            self.ui.canvas.image = tmp_image
            self.record_action()
            state.draw = ImageDraw.Draw(self.ui.canvas.image)
            if is_resize:
                self.ui.canvas.selected_mask_img = None
                self.force_resize_canvas()
            self.update_canvas()

    def change_color(self, new_color: str):
        state.brush_color = new_color
        self.ui.brush_palette.main_color = state.brush_color

    def main_color_choice(self):
        askcolor = AskColor(title=_("Color select"), initial_color=state.brush_color)
        obtained_color = askcolor.get()
        if obtained_color:
            self.change_color(obtained_color)

    def second_color_choice(self):
        askcolor = AskColor(title=_("Color select"), initial_color=state.second_brush_color)
        obtained_color = askcolor.get()
        if obtained_color:
            state.second_brush_color = obtained_color
            self.ui.brush_palette.second_color = obtained_color

    def flip_brush_colors(self):
        state.brush_color = self.ui.brush_palette.second_color
        state.second_brush_color = self.ui.brush_palette.main_color

        self.ui.brush_palette.main_color = state.brush_color
        self.ui.brush_palette.second_color = state.second_brush_color

    def set_current_sticker(self, sticker_image: Image.Image | None = None):
        self.tool_ops.set_current_sticker(sticker_image)

    def effects(self):
        self.tool_ops.set_tool("effects", _("Effects"), 10, 1, 20, "circle")
