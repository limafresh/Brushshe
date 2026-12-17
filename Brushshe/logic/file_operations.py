# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import os
from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from tkinter import filedialog
from urllib.request import urlopen
from uuid import uuid4

import customtkinter as ctk
from constants import Constants
from PIL import Image, ImageDraw, ImageGrab, ImageTk
from ui import AskColor, messagebox
from utils.translator import _

from . import state


class FileOperations:
    def __init__(
        self,
        window,
        canvas: ctk.CTkCanvas,
        picture_postconfigure: Callable,
        update_size: Callable,
        record_action: Callable,
    ):
        self._window = window
        self._canvas = canvas
        self._picture_postconfigure = picture_postconfigure
        self._update_size = update_size
        self._record_action = record_action

        self.current_file: str | None = None
        self.saved_copy: Image.Image | None

    def new_picture(self, color: str = "#FFFFFF", mode: str = "RGB", size: tuple[int, int] = (640, 480)):
        self._canvas.delete(self._canvas.TAG)

        state.bg_color = color
        self._canvas.image = Image.new(mode, size, color)
        self.saved_copy = self._canvas.image.copy()
        state.draw = ImageDraw.Draw(self._canvas.image)
        self._canvas.xview_moveto(0)
        self._canvas.yview_moveto(0)

        if self._canvas.canvas_image is None:
            self._canvas.img_tk = ImageTk.PhotoImage(self._canvas.image)
            self._canvas.canvas_image = self._canvas.create_image(0, 0, anchor=ctk.NW, image=self._canvas.img_tk)

        self._canvas.selected_mask_img = None

        self._canvas.force_resize()
        self._update_size()
        self._canvas.update_canvas()
        self._record_action()
        self._window.title(_("Unnamed") + " - " + _("Brushshe"))
        self.current_file = None

    def new_transparent_picture(self):
        self.new_picture(color="#00000000", mode="RGBA")

    def new_picture_with_color(self):
        askcolor = AskColor(title=_("Choose a different background color"), initial_color="#ffffff")
        obtained_color = askcolor.get()
        if obtained_color:
            self.new_picture(obtained_color)

    def open_image(self, image_path: str | BytesIO):
        try:
            state.bg_color = "white"
            self._canvas.image = Image.open(image_path)
            self.saved_copy = self._canvas.image.copy()
            self._picture_postconfigure()

            self._canvas.selected_mask_img = None

            if not isinstance(image_path, BytesIO):
                self.current_file = image_path
                self._window.title(os.path.basename(self.current_file) + " - " + _("Brushshe"))
            else:
                self._window.title(_("Unnamed") + " - " + _("Brushshe"))
                self.current_file = None
        except Exception as e:
            messagebox.open_file_error(e)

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
                self._canvas.image.save(self.current_file)
                self.saved_copy = self._canvas.image.copy()
                if not autosave:
                    messagebox.Messagebox(
                        title=_("Saved"),
                        message=_("Changes to your existing picture have been saved successfully!"),
                        icon="success",
                    )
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
                self._canvas.image.save(file_path)
                self.saved_copy = self._canvas.image.copy()
                messagebox.Messagebox(
                    title=_("Saved"),
                    message=_("The picture has been successfully saved to your device in format")
                    + f" {Path(file_path).suffix}!",
                    icon="success",
                )
                self.current_file = file_path
                self._window.title(os.path.basename(self.current_file) + " - " + _("Brushshe"))
            except Exception as e:
                messagebox.save_file_error(e)

    def save_to_gallery(self):
        file_path = Constants.GALLERY_FOLDER / f"{uuid4()}.png"
        while file_path.exists():
            file_path = Constants.GALLERY_FOLDER / f"{uuid4()}.png"

        self._canvas.image.save(file_path)
        self.saved_copy = self._canvas.image.copy()
        self.current_file = str(file_path)
        self._window.title(os.path.basename(self.current_file) + " - " + _("Brushshe"))

        messagebox.Messagebox(
            title=_("Saved"),
            message=_('The picture has been successfully saved to the gallery ("My Gallery" in the menu at the top)!'),
            icon="success",
        )

    def paste_image_from_clipboard(self):
        try:
            pasted_img = ImageGrab.grabclipboard()
            if not isinstance(pasted_img, Image.Image):
                raise TypeError("Pasted object is not a PIL.Image.Image")
            state.bg_color = "white"
            self._canvas.image = pasted_img
            self._picture_postconfigure()
        except Exception as e:
            messagebox.Messagebox(
                title=_("Oh, unfortunately, it happened"),
                message=f"{_('Error - cannot paste image:')} {e}",
                icon="error",
            )
