# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

metadata = {"description": "Adds a rainbow brush", "tool": ["Rainbow brush", 30, 1, 50, "pencil"]}

app = None

prev_x, prev_y = None, None

colors = ["red", "orange", "yellow", "green", "skyblue", "blue", "purple"]
color_index = 0


def paint(event):
    global prev_x, prev_y, color_index

    x, y = app.canvas.to_pict_xy(event.x, event.y)

    if prev_x is None or prev_y is None:
        prev_x, prev_y = x, y

    app.change_color(colors[color_index])
    app.draw_line(x, y, prev_x, prev_y)

    color_index = (color_index + 1) % len(colors)
    prev_x, prev_y = x, y
    app.canvas.update_canvas()


def stop_paint(event):
    global prev_x, prev_y

    if prev_x is None:
        return

    prev_x, prev_y = (None, None)
    app.record_action()


def register(brushshe):
    global app
    app = brushshe

    brushshe.canvas.bind("<Button-1>", paint)
    brushshe.canvas.bind("<B1-Motion>", paint)
    brushshe.canvas.bind("<ButtonRelease-1>", stop_paint)
