# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.


from logic import state


class AddonAPI:
    def __init__(self, app):
        # Functions
        self.draw_line = app.image_ops.draw_line
        self.undo = app.undo
        self.redo = app.redo
        self.new_picture = app.file_ops.new_picture
        self.rotate = app.image_ops.rotate
        self.other_bg_color = app.file_ops.new_picture_with_color
        self.change_color = app.change_color
        self.crop_picture = app.image_ops.crop_picture
        self.open_from_file = app.file_ops.open_from_file
        self.flip_brush_colors = app.flip_brush_colors
        self.remove_white_background = app.image_ops.remove_white_background
        self.set_addon_tool_size = lambda size: setattr(state, "tool_size", size)
        self.record_action = app.record_action
        self.get_contrast_color = app.image_ops.get_contrast_color
        self.get_tool_size = app.tool_ops.get_tool_size
        self.snap_to_square = app.shapes.snap_to_square

        # Variables
        self.tool_config_docker = app.ui.tool_config_docker
        self.canvas = app.ui.canvas
