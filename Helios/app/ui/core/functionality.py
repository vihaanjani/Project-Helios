#Functional Cores are Cores with Functionality Methods

from Helios.app.ui.core.core import Core


class FunctionalCore(Core):
    def __init__(self, name, outer_color, inner_color, accent_color, x, y, radius, parent=None):
        super().__init__(
            name=name,
            outer_color=outer_color,
            inner_color=inner_color,
            accent_color=accent_color,
            x=x,
            y=y,
            radius=radius,
            parent=parent,
        )
