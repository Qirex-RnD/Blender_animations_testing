"""Toolkit for flat 2D motion-graphics videos (story format, bold type, shapes).

``Kit`` builds and renders scenes in Blender (Workbench engine); ``anim`` has
easing and timing helpers; ``art`` makes colours and numpy pictures.
Soundtracks use the same synthesiser as the PS1 videos (``ps1kit.synth``).
"""

from . import anim, art  # noqa: F401  (pure Python / numpy)
from .art import color  # noqa: F401

try:
    from .kit import Kit, Node, W, H  # noqa: F401
except ImportError:  # outside Blender
    Kit = Node = None
    W, H = 9.0, 16.0
