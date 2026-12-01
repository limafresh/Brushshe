# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import os
import sys
from collections import deque
from io import BytesIO
from pathlib import Path
from tkinter import filedialog
from urllib.request import urlopen
from uuid import uuid4

import customtkinter as ctk
import logic
from constants import Constants
from logic import state
from PIL import Image, ImageChops, ImageDraw, ImageTk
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

        self.current_file = None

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

        self.new_picture(state.bg_color)

        self.tool_ops = logic.ToolOperations(self.ui.canvas, self.ui.tool_config_docker)
        self.image_ops = logic.ImageOperations(
            self.ui.canvas, self.tool_ops.get_tool_main_color, self.record_action, self.update_size, self.change_color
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

        self.brush()
        self.ui.update()  # Update interface before recalculate canvas.
        self.force_resize_canvas()
        self.update_canvas()
        self.selection.set_mask_type(config.getint("Brushshe", "mask"))

        if len(sys.argv) > 1:
            self.open_image(sys.argv[1])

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
            self.saved_copy.mode != self.ui.canvas.image.mode
            or self.saved_copy.size != self.ui.canvas.image.size
            or ImageChops.difference(self.saved_copy, self.ui.canvas.image).getbbox()
        ):
            msg = messagebox.leave_brushshe(self.ui)
            if msg.get() == _("Save"):
                self.save_current()
            if msg.get() != _("Yes"):
                return

        if self.is_reset_settings_after_exiting.get():
            os.remove(config_file_path)
        self.ui.destroy()

    def record_action(self):
        self.undo_stack.append(self.ui.canvas.image.copy())
        if self.autosave_var.get() and self.current_file is not None:
            self.save_current(autosave=True)

    def open_from_file(self):
        file_path = filedialog.askopenfilename(title=_("Open from file"), filetypes=Constants.OPEN_IMG_FILETYPES)
        if file_path:
            self.open_image(file_path)

    def open_from_url(self):
        dialog = ctk.CTkInputDialog(text=_("Enter URL:"), title=_("Open from URL"))
        image_url = dialog.get_input()
        if image_url is not None:
            try:
                with urlopen(image_url) as response:
                    image_data = BytesIO(response.read())
                    self.open_image(image_data)
            except Exception as e:
                messagebox.open_file_error(e)

    def save_current(self, autosave: bool = False):
        if self.current_file is not None:
            try:
                self.ui.canvas.image.save(self.current_file)
                self.saved_copy = self.ui.canvas.image.copy()
                if not autosave:
                    messagebox.save_current()
            except Exception as e:
                messagebox.save_file_error(e)
        else:
            self.save_as()

    def save_as(self):
        file_path = filedialog.asksaveasfilename(
            title=_("Save to device"), filetypes=Constants.SAVE_IMG_FILETYPES, defaultextension=".png"
        )
        if file_path:
            try:
                self.ui.canvas.image.save(file_path)
                self.saved_copy = self.ui.canvas.image.copy()
                messagebox.save_as(Path(file_path).suffix)
                self.current_file = file_path
                self.ui.title(os.path.basename(self.current_file) + " - " + _("Brushshe"))
            except Exception as e:
                messagebox.save_file_error(e)

    def other_bg_color(self):
        askcolor = AskColor(title=_("Choose a different background color"), initial_color="#ffffff")
        obtained_bg_color = askcolor.get()
        if obtained_bg_color:
            self.new_picture(obtained_bg_color)

    def new_picture(self, color: str = "#FFFFFF", mode: str = "RGB"):
        self.ui.canvas.delete("tools")
        state.bg_color = color

        self.ui.canvas.image = Image.new(mode, (640, 480), color)
        self.saved_copy = self.ui.canvas.image.copy()
        state.draw = ImageDraw.Draw(self.ui.canvas.image)
        self.ui.canvas.xview_moveto(0)
        self.ui.canvas.yview_moveto(0)

        if self.ui.canvas.canvas_image is None:
            self.ui.canvas.img_tk = ImageTk.PhotoImage(self.ui.canvas.image)
            self.ui.canvas.canvas_image = self.ui.canvas.create_image(0, 0, anchor=ctk.NW, image=self.ui.canvas.img_tk)

        self.ui.canvas.selected_mask_img = None

        self.force_resize_canvas()
        self.update_canvas()

        self.record_action()
        self.ui.title(_("Unnamed") + " - " + _("Brushshe"))
        self.current_file = None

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

    def save_to_gallery(self):
        file_path = Constants.GALLERY_FOLDER / f"{uuid4()}.png"
        while file_path.exists():
            file_path = Constants.GALLERY_FOLDER / f"{uuid4()}.png"
        self.ui.canvas.image.save(file_path)
        self.saved_copy = self.ui.canvas.image.copy()

        self.current_file = str(file_path)
        self.ui.title(os.path.basename(self.current_file) + " - " + _("Brushshe"))

        messagebox.save_to_gallery()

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

    def open_image(self, openimage: Image.Image):
        try:
            state.bg_color = "white"
            self.ui.canvas.image = Image.open(openimage)
            self.saved_copy = self.ui.canvas.image.copy()
            self.image_ops.picture_postconfigure()

            self.ui.canvas.selected_mask_img = None

            if not isinstance(openimage, BytesIO):
                self.current_file = openimage
                self.ui.title(os.path.basename(self.current_file) + " - " + _("Brushshe"))
            else:
                self.ui.title(_("Unnamed") + " - " + _("Brushshe"))
                self.current_file = None
        except Exception as e:
            messagebox.open_file_error(e)

    def paste_image_from_clipboard(self):
        try:
            self.image_ops.paste_from_clipboard()
        except Exception as e:
            messagebox.paste_error(e)

    def set_current_sticker(self, sticker_image: Image.Image | None = None):
        self.tool_ops.set_current_sticker(sticker_image)

    def effects(self):
        self.tool_ops.set_tool("effects", _("Effects"), 10, 1, 20, "circle")
