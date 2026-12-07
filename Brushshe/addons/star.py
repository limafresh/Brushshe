# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import math

from customtkinter import CTkOptionMenu

metadata = {"description": "Adds a star drawing feature", "tool": ["Star", 2, 1, 50, "cross"]}

app = None
x1, y1 = None, None

star_type = "5-point"

SHIFT_MASK = 0x0001


def start_star(event):
    global x1, y1
    x1, y1 = event.x, event.y


def get_regular_star_points(x1, y1, x2, y2, rays, inner_ratio=0.4):
    left = min(x1, x2)
    top = min(y1, y2)

    width = abs(x2 - x1)
    height = abs(y2 - y1)

    cx = left + width / 2
    cy = top + height / 2

    outer_rx = width / 2
    outer_ry = height / 2

    inner_rx = outer_rx * inner_ratio
    inner_ry = outer_ry * inner_ratio

    points = []

    step = 360 / (rays * 2)

    for i in range(rays * 2):
        angle = math.radians(-90 + i * step)

        if i % 2 == 0:
            rx = outer_rx
            ry = outer_ry
        else:
            rx = inner_rx
            ry = inner_ry

        points.extend(
            (
                cx + rx * math.cos(angle),
                cy + ry * math.sin(angle),
            )
        )

    return points


def get_5_point_star(x1, y1, x2, y2):
    return get_regular_star_points(x1, y1, x2, y2, 5, 0.4)


def get_6_point_star(x1, y1, x2, y2):
    return get_regular_star_points(x1, y1, x2, y2, 6, 0.45)


def get_4_point_star(x1, y1, x2, y2):
    left = min(x1, x2)
    top = min(y1, y2)

    width = abs(x2 - x1)
    height = abs(y2 - y1)

    cx = left + width / 2
    cy = top + height / 2

    return [
        cx,
        top,
        cx + width * 0.15,
        cy - height * 0.15,
        left + width,
        cy,
        cx + width * 0.15,
        cy + height * 0.15,
        cx,
        top + height,
        cx - width * 0.15,
        cy + height * 0.15,
        left,
        cy,
        cx - width * 0.15,
        cy - height * 0.15,
    ]


def get_star_geometry(x1, y1, x2, y2):
    if star_type == "4-point":
        return get_4_point_star(x1, y1, x2, y2)

    if star_type == "6-point":
        return get_6_point_star(x1, y1, x2, y2)

    return get_5_point_star(x1, y1, x2, y2)


def draw_star(event):
    app.canvas.delete(app.canvas.TAG)

    _x1, _y1 = app.canvas.canvasx(x1), app.canvas.canvasy(y1)
    x2, y2 = app.canvas.canvasx(event.x), app.canvas.canvasy(event.y)

    if event.state & SHIFT_MASK:
        x2, y2 = app.snap_to_square(_x1, _y1, x2, y2)

    points = get_star_geometry(_x1, _y1, x2, y2)

    app.canvas.create_line(points + points[:2], fill=app.get_contrast_color(), smooth=False, tag=app.canvas.TAG)


def end_star(event):
    app.canvas.delete(app.canvas.TAG)

    _x1, _y1 = app.canvas.to_pict_xy(x1, y1)
    x2, y2 = app.canvas.to_pict_xy(event.x, event.y)

    if event.state & SHIFT_MASK:
        x2, y2 = app.snap_to_square(_x1, _y1, x2, y2)

    points = get_star_geometry(_x1, _y1, x2, y2)

    for i in range(0, len(points) - 2, 2):
        app.draw_line(
            int(points[i]),
            int(points[i + 1]),
            int(points[i + 2]),
            int(points[i + 3]),
        )

    app.draw_line(
        int(points[-2]),
        int(points[-1]),
        int(points[0]),
        int(points[1]),
    )

    app.canvas.update_canvas()
    app.record_action()


def change_star_type(value):
    global star_type
    star_type = value


def register(brushshe):
    global app
    app = brushshe

    optionmenu = CTkOptionMenu(
        app.tool_config_docker,
        values=["4-point", "5-point", "6-point"],
        command=change_star_type,
    )

    optionmenu.set("5-point")
    optionmenu.pack(side="left", padx=1)

    app.canvas.bind("<ButtonPress-1>", start_star)
    app.canvas.bind("<B1-Motion>", draw_star)
    app.canvas.bind("<ButtonRelease-1>", end_star)
