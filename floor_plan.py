import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


def draw_floor_plan(layout):

    fig, ax = plt.subplots(
        figsize=(12, 8)
    )

    rooms = layout["rooms"]

    for room_name, room in rooms.items():

        rect = Rectangle(
            (
                room["x"],
                room["y"]
            ),
            room["width"],
            room["height"],
            fill=False,
            linewidth=2
        )

        ax.add_patch(rect)

        ax.text(
            room["x"] + room["width"] / 2,
            room["y"] + room["height"] / 2,
            room_name,
            ha="center",
            va="center"
        )

    ax.set_aspect("equal")

    ax.set_title(
        "AI Generated Floor Plan"
    )

    ax.autoscale()

    return fig