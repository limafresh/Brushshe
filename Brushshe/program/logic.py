# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import importlib.util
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
from utils.config_loader import config, config_file_path
from utils.resource import resource
from utils.translator import _


class AddonAPI:
    def __init__(self, app):
        # Functions
        self.draw_line = app.image_ops.draw_line
        self.new_picture = app.file_ops.new_picture
        self.crop_picture = app.image_ops.crop_picture
        self.record_action = app.record_action
        self.get_contrast_color = app.image_ops.get_contrast_color
        self.get_tool_size = app.tool_ops.get_tool_size
        self.get_brush_shape = app.tool_ops.get_brush_shape
        self.snap_to_square = app.shapes.snap_to_square

        # Variables
        self.tool_config_docker = app.ui.tool_config_docker
        self.canvas = app.ui.canvas


class Logic:
    def __init__(self, ui):
        self.ui = ui

        self.undo_stack = deque(maxlen=config.getint("Brushshe", "undo_levels"))
        self.redo_stack = deque(maxlen=config.getint("Brushshe", "undo_levels"))
        self.autosave_var = ctk.BooleanVar(value=config.getboolean("Brushshe", "autosave"))
        self.use_title_menu = ctk.BooleanVar(value=config.getboolean("Brushshe", "use_title_menu"))

        self.is_reset_settings_after_exiting = ctk.BooleanVar(value=False)

        themes_folder = Path(resource("assets/themes"))
        self.color_themes = [
            str(path.relative_to(themes_folder).with_suffix("")) for path in themes_folder.rglob("*.json")
        ] + ctk.ThemeManager._built_in_themes

        for folder in [Constants.GALLERY_FOLDER, Constants.ADDONS_FOLDER]:
            if not folder.exists():
                folder.mkdir(parents=True)

        self.tool_ops = logic.ToolOperations(self.ui.canvas, self.ui.tool_config_docker)
        self.image_ops = logic.ImageOperations(
            self.ui.canvas, self.tool_ops.get_tool_main_color, self.record_action, self.change_color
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

        self.tool_ops.bind_providers(self.paint_tools, self.edit_tools, self.image_ops)
        self.ui.canvas.after_force_resize = self.update_size

        tools_dict = {
            "brush": {"command": self.paint_tools.brush, "hotkey": "Ctrl+B"},
            "eraser": {"command": self.paint_tools.eraser, "hotkey": "Ctrl+E"},
            "fill": self.paint_tools.fill,
            "recoloring_brush": self.paint_tools.recoloring_brush,
            "spray": self.paint_tools.spray,
            "text": self.paint_tools.text,
            "rectangle": self.shapes.rectangle,
            "oval": self.shapes.oval,
            "fill_rectangle": self.shapes.fill_rectangle,
            "fill_oval": self.shapes.fill_oval,
            "line": self.shapes.line,
            "bezier": self.shapes.bezier,
            "cut": {"command": self.edit_tools.cut, "hotkey": "Ctrl+X"},
            "copy": {"command": self.edit_tools.copy, "hotkey": "Ctrl+C"},
            "insert": {"command": self.edit_tools.insert, "hotkey": "Ctrl+V"},
            "crop": self.edit_tools.crop,
            "rectangle_select": self.selection.select_by_shape,
            "polygon_select": self.selection.select_by_polygon,
            "fuzzy_select": self.selection.fuzzy_select,
            "select_by_color": self.selection.select_by_color,
            "deselect_all": self.selection.deselect_all,
            "effects": self.tool_ops.effects,
        }

        self.panels = logic.Panels(self.ui.tools_frame, self.ui.palette_widget, tools_dict, self.change_color)
        self.panels.set_left_toolbar(False)

        if config.get("Brushshe", "palette") in Constants.STANDARD_PALETTES:
            self.panels.import_palette(resource(f"assets/palettes/{config.get('Brushshe', 'palette')}_palette.hex"))
        else:
            self.panels.import_palette(resource(config.get("Brushshe", "palette")))

    def after_gui_build(self):
        self.file_ops.new_picture(state.bg_color)
        self.paint_tools.brush()
        self.ui.update()  # Update interface before recalculate canvas.
        self.ui.canvas.force_resize()
        self.ui.canvas.update_canvas()
        self.selection.set_mask_type(config.getint("Brushshe", "mask"))

        if len(sys.argv) > 1:
            self.file_ops.open_image(sys.argv[1])

    def on_window_resize(self, event):
        # Update canvas after any resize window.
        if self.ui.canvas.zoom >= 1 and hasattr(self.ui, "canvas"):
            self.ui.canvas.update_canvas()

    def when_closing(self):
        if (
            self.file_ops.saved_copy.mode != self.ui.canvas.image.mode
            or self.file_ops.saved_copy.size != self.ui.canvas.image.size
            or ImageChops.difference(self.file_ops.saved_copy, self.ui.canvas.image).getbbox()
        ):
            msg = messagebox.Messagebox(
                title=_("You are leaving Brushshe"),
                message=_("There are unsaved changes. Exit?"),
                options=[_("Yes"), _("No"), _("Save")],
                icon="question",
            )
            if msg.get() == _("Save"):
                self.file_ops.save_current()
            if msg.get() != _("Yes"):
                return

        if self.is_reset_settings_after_exiting.get():
            os.remove(config_file_path)
        self.ui.destroy()

    def main_color_choice(self):
        askcolor = AskColor(title=_("Color select"), initial_color=state.brush_color)
        obtained_color = askcolor.get()
        if obtained_color:
            self.change_color(obtained_color)

    def change_color(self, new_color: str):
        state.brush_color = new_color
        self.ui.brush_palette.main_color = state.brush_color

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

    def record_action(self):
        self.undo_stack.append(self.ui.canvas.image.copy())
        if self.autosave_var.get() and self.file_ops.current_file is not None:
            self.file_ops.save_current(autosave=True)

    def undo(self):
        if len(self.undo_stack) > 1:
            tmp_image = self.undo_stack.pop()
            self.redo_stack.append(tmp_image)
            self.ui.canvas.image = self.undo_stack[-1].copy()
            state.draw = ImageDraw.Draw(self.ui.canvas.image)
            if self._check_different_size(tmp_image):
                self.ui.canvas.selected_mask_img = None
                self.ui.canvas.force_resize()
            self.ui.canvas.update_canvas()

    def redo(self):
        if len(self.redo_stack) > 0:
            tmp_image = self.redo_stack.pop().copy()
            self.ui.canvas.image = tmp_image
            self.record_action()
            state.draw = ImageDraw.Draw(self.ui.canvas.image)
            if self._check_different_size(tmp_image):
                self.ui.canvas.selected_mask_img = None
                self.ui.canvas.force_resize()
            self.ui.canvas.update_canvas()

    def _check_different_size(self, image: Image.Image) -> bool:
        return bool(self.ui.canvas.image.width != image.width or self.ui.canvas.image.height != image.height)

    def update_size(self):
        self.ui.size_button.configure(text=f"{self.ui.canvas.image.width}x{self.ui.canvas.image.height}")

    def run_addon(self, path: str):
        spec = importlib.util.spec_from_file_location("addon", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        if hasattr(module, "register"):
            try:
                if hasattr(module, "metadata") and module.metadata.get("tool"):
                    tool_args = module.metadata["tool"]
                else:
                    tool_args = ["Add-on", None, None, None, "arrow"]
                self.tool_ops.set_tool("addon", *tool_args)

                module.register(AddonAPI(self))
            except Exception as e:
                messagebox.Messagebox(
                    title=_("Oh, unfortunately, it happened"),
                    message=f"{_('Add-on error:')} {e}",
                    icon="error",
                )
        else:
            messagebox.Messagebox(
                title=_("Oh, unfortunately, it happened"),
                message=_("The add-on does not have the function") + ' "def register(brushshe):"',
                icon="error",
            )
