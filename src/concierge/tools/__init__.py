"""Tool registry — importing this module registers all built-in tools."""
from . import web, members, vendors, proposals  # noqa: F401 side-effect: register tools
from .registry import Tool, get, all_tools, tool  # noqa: F401

__all__ = ["Tool", "get", "all_tools", "tool"]
