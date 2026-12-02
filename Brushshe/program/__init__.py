# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import platform
import webbrowser
from unittest.mock import patch

import customtkinter as ctk
import windows
from logic import generate_inverted_icon
from PIL import Image, ImageTk
from ui import BrCanvas, BrushPalette, Tooltip, messagebox
from ui.CTkMenuBar import CTkMenuBar, CTkTitleMenu, CustomDropdownMenu
from utils.common import resource
from utils.translator import _

from .logic import BrushsheLogic
from .settings import Settings


class BrushsheGui(ctk.CTk):
    def __init__(self):
        super().__init__(className="Brushshe")
        self.logic = BrushsheLogic(self)

        self.geometry("790x680")
        self.title(_("Unnamed") + " - " + _("Brushshe"))

        self.iconpath = ImageTk.PhotoImage(file=resource("assets/icons/icon.png"))
        self.wm_iconbitmap()
        self.iconphoto(False, self.iconpath)

        self.protocol("WM_DELETE_WINDOW", self.logic.when_closing)

        self.build_menubar()
        self.build_top_bar()
        self.build_main_frame()
        self.build_bottom_bar()

        self.logic.after_gui_build()

        self.add_bindings()

    def build_menubar(self):
        menu = None
        if self.logic.use_title_menu.get() and platform.system() == "Windows":
            # hack
            # winfo_name() returns "brushshe", and CTkTitleMenu does not allow this
            with patch.object(self, "winfo_name", return_value="tk"):
                menu = CTkTitleMenu(self)
        else:
            menu = CTkMenuBar(self)

        # --- File menu ---
        file_menu = menu.add_cascade(_("File"))
        file_dropdown = CustomDropdownMenu(widget=file_menu)
        file_dropdown.add_option(option=_("New"), command=lambda: self.logic.file_ops.new_picture("white"))
        file_dropdown.add_option(option=_("New with other color"), command=self.logic.other_bg_color)
        file_dropdown.add_option(
            option=_("New transparent"), command=lambda: self.logic.file_ops.new_picture(color="#00000000", mode="RGBA")
        )
        file_dropdown.add_separator()
        file_dropdown.add_option(option=_("Open from file"), command=lambda: self.logic.file_ops.open_from_file())
        file_dropdown.add_option(option=_("Open from URL"), command=lambda: self.logic.file_ops.open_from_url())
        file_dropdown.add_separator()
        file_dropdown.add_option(
            option=_("Save changes to this picture"), command=lambda: self.logic.file_ops.save_current()
        )
        file_dropdown.add_option(option=_("Save as new picture"), command=lambda: self.logic.file_ops.save_as())
        file_dropdown.add_separator()
        file_dropdown.add_option(
            option=_("Import left toolbar config"), command=lambda: self.logic.panels.set_left_toolbar()
        )
        file_dropdown.add_option(option=_("Import palette"), command=lambda: self.logic.panels.import_palette())
        file_dropdown.add_option(option=_("Export palette"), command=lambda: self.logic.panels.export_palette())
        file_dropdown.add_separator()
        file_dropdown.add_option(option=_("Exit"), command=self.logic.when_closing)

        # --- Image menu ---
        image_menu = menu.add_cascade(_("Image"))
        image_dropdown = CustomDropdownMenu(widget=image_menu)
        image_dropdown.add_option(option=_("Rotate right"), command=lambda: self.logic.image_ops.rotate(-90))
        image_dropdown.add_option(option=_("Rotate left"), command=lambda: self.logic.image_ops.rotate(90))
        image_dropdown.add_separator()
        image_dropdown.add_option(option=_("Change size"), command=self.open_change_size_dialog)
        image_dropdown.add_separator()
        image_dropdown.add_option(
            option=_("Create screenshot"),
            command=lambda: windows.Screenshot(self, self.logic.image_ops.replace_picture),
        )
        image_dropdown.add_option(
            option=_("Paste image from clipboard"), command=lambda: self.logic.file_ops.paste_image_from_clipboard()
        )

        # --- View menu ---
        view_menu = menu.add_cascade(_("View"))
        view_dropdown = CustomDropdownMenu(widget=view_menu)
        view_dropdown.add_option(option=_("Zoom In"), command=lambda: self.canvas.zoom_in())
        view_dropdown.add_option(option=_("Zoom Out"), command=lambda: self.canvas.zoom_out())
        view_dropdown.add_separator()
        view_dropdown.add_option(option=_("Reset"), command=lambda: self.canvas.reset_zoom())
        view_dropdown.add_separator()
        view_dropdown.add_option(option=_("Toggle grid"), command=lambda: self.canvas.toggle_grid())

        # --- Tools menu ---
        tools_menu = menu.add_cascade(_("Tools"))
        tools_dropdown = CustomDropdownMenu(widget=tools_menu)

        draw_submenu = tools_dropdown.add_submenu(_("Draw tools"))
        draw_submenu.add_option(option=_("Brush"), command=lambda: self.logic.paint_tools.brush())
        draw_submenu.add_option(option=_("Eraser"), command=lambda: self.logic.paint_tools.brush(type="eraser"))
        draw_submenu.add_option(option=_("Fill"), command=lambda: self.logic.paint_tools.fill())
        draw_submenu.add_option(option=_("Recoloring Brush"), command=lambda: self.logic.paint_tools.recoloring_brush())
        draw_submenu.add_option(option=_("Spray"), command=lambda: self.logic.paint_tools.spray())
        draw_submenu.add_option(option=_("Text"), command=lambda: self.logic.paint_tools.text())

        shapes_submenu = tools_dropdown.add_submenu(_("Shapes"))
        shapes_submenu.add_option(option=_("Rectangle"), command=lambda: self.logic.shapes.create_shape("Rectangle"))
        shapes_submenu.add_option(option=_("Oval"), command=lambda: self.logic.shapes.create_shape("Oval"))
        shapes_submenu.add_option(
            option=_("Fill rectangle"), command=lambda: self.logic.shapes.create_shape("Fill rectangle")
        )
        shapes_submenu.add_option(option=_("Fill oval"), command=lambda: self.logic.shapes.create_shape("Fill oval"))
        shapes_submenu.add_option(option=_("Line"), command=lambda: self.logic.shapes.create_shape("Line"))
        shapes_submenu.add_option(option=_("Bezier"), command=lambda: self.logic.shapes.bezier())

        edit_submenu = tools_dropdown.add_submenu(_("Edit tools"))
        edit_submenu.add_option(option=_("Cut"), command=lambda: self.logic.edit_tools.copy(deleted=True))
        edit_submenu.add_option(option=_("Copy"), command=lambda: self.logic.edit_tools.copy())
        edit_submenu.add_option(option=_("Insert"), command=lambda: self.logic.edit_tools.insert())
        edit_submenu.add_option(option=_("Crop"), command=lambda: self.logic.edit_tools.crop())

        select_submenu = tools_dropdown.add_submenu(_("Select"))
        select_submenu.add_option(
            option=_("Rectangle select"), command=lambda: self.logic.selection.select_by_shape(shape="rectangle")
        )
        select_submenu.add_option(option=_("Polygon select"), command=lambda: self.logic.selection.select_by_polygon())
        select_submenu.add_option(option=_("Fuzzy select"), command=lambda: self.logic.select_by_color(fill_limit=True))
        select_submenu.add_option(option=_("Select by color"), command=lambda: self.logic.selection.select_by_color())
        select_submenu.add_separator()
        select_submenu.add_option(option=_("Deselect all"), command=lambda: self.logic.selection.deselect_all())
        select_submenu.add_option(option=_("Select all"), command=lambda: self.logic.selection.select_all())

        tools_dropdown.add_option(option=_("Effects"), command=lambda: self.logic.tool_ops.effects())
        tools_dropdown.add_separator()
        tools_icon_size = (20, 20)
        smile_icon = ctk.CTkImage(Image.open(resource("assets/icons/smile.png")), size=tools_icon_size)
        tools_dropdown.add_option(
            option=_("Stickers"),
            image=smile_icon,
            command=lambda: windows.Stickers(self.iconpath, self.logic.tool_ops.set_current_sticker),
        )
        frame_icon = ctk.CTkImage(Image.open(resource("assets/icons/frame.png")), size=tools_icon_size)
        tools_dropdown.add_option(
            option=_("Frames"),
            image=frame_icon,
            command=lambda: windows.Frames(self.iconpath, self.logic.image_ops.apply_frame),
        )
        tools_dropdown.add_separator()
        tools_dropdown.add_option(
            option=_("Remove white background"), command=lambda: self.logic.image_ops.remove_white_background
        )

        # --- My gallery menu ---
        menu.add_cascade(
            _("My Gallery"), command=lambda: windows.Gallery(self.iconpath, self.logic.file_ops.open_image)
        )

        # --- Add-ons menu ---
        addons_menu = menu.add_cascade(_("Add-ons"))
        addons_dropdown = CustomDropdownMenu(widget=addons_menu)
        addons_dropdown.add_option(option=_("Open and run add-on from file"), command=self.logic.open_addon)
        addons_dropdown.add_option(
            option=_("Add-on Manager"), command=lambda: windows.AddonManager(self.iconpath, self.logic.run_addon)
        )

        # --- More menu ---
        more_menu = menu.add_cascade(_("More"))
        more_dropdown = CustomDropdownMenu(widget=more_menu)
        more_dropdown.add_option(
            option=_("Settings"), command=lambda: Settings(self, self.iconpath, self.logic, self.tools_frame)
        )
        more_dropdown.add_option(
            option=_("Wiki"), command=lambda: webbrowser.open(r"https://github.com/limafresh/Brushshe/wiki")
        )
        # Icon taken from CTkMessagebox by Akascape
        info_icon = ctk.CTkImage(Image.open(resource("assets/icons/info.png")), size=tools_icon_size)
        more_dropdown.add_option(option=_("About program"), image=info_icon, command=messagebox.about_brushshe)

    def build_top_bar(self):
        top_bar = ctk.CTkFrame(self, corner_radius=0)
        top_bar.pack(side="top", fill="x")

        undo_icon = ctk.CTkImage(
            light_image=Image.open(resource("assets/icons/undo.png")),
            dark_image=generate_inverted_icon("assets/icons/undo.png"),
            size=(22, 22),
        )
        undo_button = ctk.CTkButton(
            top_bar,
            text=None,
            width=30,
            image=undo_icon,
            fg_color="transparent",
            hover=False,
            command=self.logic.undo,
        )
        undo_button.pack(side="left", padx=1)
        Tooltip(undo_button, message=_("Undo") + " (Ctrl+Z)")

        redo_icon = ctk.CTkImage(
            light_image=Image.open(resource("assets/icons/redo.png")),
            dark_image=generate_inverted_icon("assets/icons/redo.png"),
            size=(22, 22),
        )
        redo_button = ctk.CTkButton(
            top_bar,
            text=None,
            width=30,
            image=redo_icon,
            fg_color="transparent",
            hover=False,
            command=self.logic.redo,
        )
        redo_button.pack(side="left", padx=1)
        Tooltip(redo_button, message=_("Redo") + " (Ctrl+Y)")

        self.tool_config_docker = ctk.CTkFrame(top_bar)
        self.tool_config_docker.pack(side="left", padx=4)
        self.tool_config_docker.configure(height=30, fg_color="transparent")

        save_to_gallery_button = ctk.CTkButton(
            top_bar, text=_("Save to gallery"), command=lambda: self.logic.file_ops.save_to_gallery()
        )
        save_to_gallery_button.pack(side="right", padx=1, pady=2)
        Tooltip(save_to_gallery_button, message=_("Save to gallery") + " (Ctrl+S)")

    def build_main_frame(self):
        main_frame = ctk.CTkFrame(self)
        main_frame.pack_propagate(False)
        main_frame.pack(fill="both", expand=True)

        self.tools_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        if not self.logic.hide_left_toolbar.get():
            self.tools_frame.pack(side="left", fill="y")

        canvas_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        canvas_frame.pack_propagate(False)
        canvas_frame.pack(side="left", fill="both", expand=True)

        canvas_frame_main = ctk.CTkFrame(canvas_frame, fg_color="transparent")
        canvas_frame_main.pack_propagate(False)
        canvas_frame_main.pack(side="left", fill="both", expand=True)

        canvas_frame_right = ctk.CTkFrame(main_frame, fg_color="transparent", width=16)
        canvas_frame_right.pack(side="right", fill="y")

        canvas_frame_rd = ctk.CTkFrame(canvas_frame_right, fg_color="transparent", width=16, height=16)
        canvas_frame_rd.pack(side="bottom")

        v_scrollbar = ctk.CTkScrollbar(canvas_frame_right, orientation="vertical")
        v_scrollbar.pack(side="right", fill="y")

        h_scrollbar = ctk.CTkScrollbar(canvas_frame_main, orientation="horizontal")
        h_scrollbar.pack(side="bottom", fill="x")

        self.canvas = BrCanvas(
            canvas_frame_main,
            yscrollcommand=v_scrollbar.set,
            xscrollcommand=h_scrollbar.set,
        )
        self.canvas.pack(side="top", anchor="center", expand=True)
        self.canvas.configure(highlightcolor=self.canvas.cget("highlightbackground"))

        v_scrollbar.configure(command=self.canvas.v_scrollbar_command)
        h_scrollbar.configure(command=self.canvas.h_scrollbar_command)

    def build_bottom_bar(self):
        bottom_bar = ctk.CTkFrame(self, corner_radius=0)
        bottom_bar.pack(side="bottom", fill="x")

        self.brush_palette = BrushPalette(
            bottom_bar,
            click_main_btn=self.logic.main_color_choice,
            click_second_btn=self.logic.second_color_choice,
            click_flip_btn=self.logic.flip_brush_colors,
        )
        self.brush_palette.pack(side="left", padx=2)

        self.palette_widget = ctk.CTkFrame(
            bottom_bar,
        )
        self.palette_widget.pack(side="left", fill="x", padx=2, pady=2)

        self.size_button = ctk.CTkButton(bottom_bar, text="640x480", command=self.open_change_size_dialog)
        self.size_button.pack(side="right", padx=1)

    def add_bindings(self):
        self.canvas.bind("<Button-3>", self.logic.image_ops.eyedropper)

        self.canvas.bind("<Button-2>", self.canvas.begin_moving_canvas)
        self.canvas.bind("<B2-Motion>", self.canvas.continue_moving_canvas)

        self.bind("<Control-z>", lambda e: self.logic.undo())
        self.bind("<Control-y>", lambda e: self.logic.redo())
        self.bind("<Control-s>", lambda e: self.logic.save_to_gallery())

        self.bind("<Control-x>", lambda e: self.logic.copy_tool(deleted=True))
        self.bind("<Control-c>", lambda e: self.logic.copy_tool())
        self.bind("<Control-v>", lambda e: self.logic.start_insert())
        self.bind("<Delete>", lambda e: self.logic.selection.delete_selected())

        self.bind("<Control-f>", lambda e: self.logic.flip_brush_colors())
        self.bind("<Control-b>", lambda e: self.logic.brush())
        self.bind("<Control-e>", lambda e: self.logic.eraser())

        self.bind("<Key-equal>", lambda e: self.canvas.zoom_in(e))
        self.bind("<Key-minus>", lambda e: self.canvas.zoom_out(e))

        self.bind("<Key-bracketleft>", lambda e: self.logic.tool_ops.change_tool_size_bind(e, -1))
        self.bind("<Key-bracketright>", lambda e: self.logic.tool_ops.change_tool_size_bind(e, 1))
        self.bind("<Key-braceleft>", lambda e: self.logic.tool_ops.change_tool_size_bind(e, -10))
        self.bind("<Key-braceright>", lambda e: self.logic.tool_ops.change_tool_size_bind(e, 10))

        # Scroll on mouse
        # Windows
        self.canvas.bind("<MouseWheel>", self.canvas.scroll_on_canvasy)
        self.canvas.bind("<Shift-MouseWheel>", self.canvas.scroll_on_canvasx)
        # Linux
        self.canvas.bind("<Button-4>", self.canvas.scroll_on_canvasy)
        self.canvas.bind("<Button-5>", self.canvas.scroll_on_canvasy)
        self.canvas.bind("<Shift-Button-4>", self.canvas.scroll_on_canvasx)
        self.canvas.bind("<Shift-Button-5>", self.canvas.scroll_on_canvasx)

        # Resize window (and canvas)
        self.bind("<Configure>", self.logic.on_window_resize, add="+")

    def open_change_size_dialog(self):
        windows.ChangeSizeDialog(
            self,
            self.iconpath,
            self.canvas.image,
            self.logic.image_ops.crop_picture,
            self.logic.image_ops.scale_picture,
        )
