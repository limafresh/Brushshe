# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

metadata = {"description": "Adds a rainbow brush", "tool": ["Rainbow brush", 30, 1, 50, "pencil"]}

app = None

prev_x, prev_y = None, None

colors = ["red", "orange", "yellow", "green", "skyblue", "blue", "purple"]
color_index = 0


def draw_halo(x, y):
    app.canvas.delete(app.canvas.TAG)

    tool_size = app.get_tool_size()
    d1 = (tool_size - 1) // 2
    d2 = tool_size // 2

    app.canvas.create_oval(
        int((x - d1) * app.canvas.zoom - 1),
        int((y - d1) * app.canvas.zoom - 1),
        int((x + d2 + 1) * app.canvas.zoom),
        int((y + d2 + 1) * app.canvas.zoom),
        outline="white",
        width=1,
        tag=app.canvas.TAG,
    )
    app.canvas.create_oval(
        int((x - d1) * app.canvas.zoom),
        int((y - d1) * app.canvas.zoom),
        int((x + d2 + 1) * app.canvas.zoom - 1),
        int((y + d2 + 1) * app.canvas.zoom - 1),
        outline="black",
        width=1,
        tag=app.canvas.TAG,
    )


def paint(event):
    global prev_x, prev_y, color_index

    x, y = app.canvas.to_pict_xy(event.x, event.y)

    if prev_x is None or prev_y is None:
        prev_x, prev_y = x, y

    color = colors[color_index]
    app.draw_line(x, y, prev_x, prev_y, color)

    color_index = (color_index + 1) % len(colors)
    prev_x, prev_y = x, y
    app.canvas.update_canvas()
    draw_halo(x, y)


def move_paint(event):
    x, y = app.canvas.to_pict_xy(event.x, event.y)
    draw_halo(x, y)


def stop_paint(event):
    global prev_x, prev_y

    if prev_x is None:
        return

    app.canvas.delete(app.canvas.TAG)
    prev_x, prev_y = (None, None)
    app.record_action()


def register(brushshe):
    global app
    app = brushshe

    app.canvas.bind("<Button-1>", paint)
    app.canvas.bind("<B1-Motion>", paint)
    app.canvas.bind("<ButtonRelease-1>", stop_paint)
    app.canvas.bind("<Motion>", move_paint)
    app.canvas.bind("<Leave>", lambda e: app.canvas.delete(app.canvas.TAG))
