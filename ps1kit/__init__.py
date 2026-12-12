"""Toolkit for scripted PS1-style videos: ``Kit`` builds and renders scenes in
Blender, ``synth`` writes the soundtrack."""

from . import synth  # noqa: F401  (pure numpy, works without Blender)

try:
    from .kit import Kit, color  # noqa: F401
except ImportError:  # outside Blender: only the synth is available
    Kit = None
    color = None
