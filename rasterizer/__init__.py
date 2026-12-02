"""A CPU renderer. No OpenGL, WebGL, or graphics rendering libraries."""

from .renderer import RenderOptions, RenderResult, render
from .scenes import make_scene

__all__ = ["RenderOptions", "RenderResult", "render", "make_scene"]
