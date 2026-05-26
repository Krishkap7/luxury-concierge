from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict
    func: Callable[[dict, Any], Any]
    requires_review: bool = False

    def call(self, args: dict, ctx: Any = None):
        return self.func(args, ctx)

    def to_anthropic(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.parameters,
        }


_REGISTRY: dict[str, Tool] = {}


def tool(name: str, description: str, parameters: dict, requires_review: bool = False):
    """Register a callable as a tool. The function receives (args: dict, ctx)."""
    def wrapper(func: Callable[[dict, Any], Any]):
        _REGISTRY[name] = Tool(
            name=name,
            description=description,
            parameters=parameters,
            func=func,
            requires_review=requires_review,
        )
        return func
    return wrapper


def get(name: str) -> Tool:
    if name not in _REGISTRY:
        raise KeyError(f"tool not registered: {name}")
    return _REGISTRY[name]


def all_tools() -> list[Tool]:
    return list(_REGISTRY.values())
