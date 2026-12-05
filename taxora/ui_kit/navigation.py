"""Headless single navigation model: screens, context visibility, shortcuts, history.

One model owns the navigation state. A screen is visible when the current
context is listed in its ``contexts`` or when it lists ``"any"``. History entries
that are not visible in the current context are skipped by back/forward.
"""
from __future__ import annotations

from dataclasses import dataclass, field

ANY_CONTEXT = "any"
BACK_SHORTCUT = "alt+left"
FORWARD_SHORTCUT = "alt+right"
_MODIFIER_ORDER = ("ctrl", "alt", "shift", "meta")


@dataclass(frozen=True)
class Screen:
    key: str
    title: str
    shortcut: str
    contexts: frozenset = field(default_factory=lambda: frozenset({ANY_CONTEXT}))


def normalise_shortcut(text: str) -> str:
    """Canonical form: lower case, modifiers in fixed order, then one key.

    ``"1+CTRL"`` and ``"Ctrl+1"`` both become ``"ctrl+1"``.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("shortcut must be a non-empty string")
    parts = [part.strip().lower() for part in text.split("+")]
    if any(part == "" for part in parts):
        raise ValueError(f"malformed shortcut: {text!r}")
    modifiers = [m for m in _MODIFIER_ORDER if m in parts]
    keys = [part for part in parts if part not in _MODIFIER_ORDER]
    if len(keys) != 1:
        raise ValueError(f"shortcut needs exactly one key: {text!r}")
    return "+".join(modifiers + keys)


class NavigationModel:
    def __init__(self, screens, start: str):
        self._screens: dict[str, Screen] = {}
        self._order: list[str] = []
        self._shortcuts: dict[str, str] = {}
        for screen in screens:
            if screen.key in self._screens:
                raise ValueError(f"duplicate screen key: {screen.key!r}")
            shortcut = normalise_shortcut(screen.shortcut)
            if shortcut in self._shortcuts:
                raise ValueError(f"duplicate shortcut: {shortcut!r}")
            self._screens[screen.key] = Screen(
                screen.key, screen.title, shortcut, frozenset(screen.contexts))
            self._order.append(screen.key)
            self._shortcuts[shortcut] = screen.key
        if start not in self._screens:
            raise ValueError(f"unknown start screen: {start!r}")
        self._current = start
        self._context = ANY_CONTEXT
        self._back: list[str] = []
        self._forward: list[str] = []

    # -- state -------------------------------------------------------------
    @property
    def current(self) -> str:
        return self._current

    @property
    def context(self) -> str:
        return self._context

    def set_context(self, context: str) -> None:
        if not isinstance(context, str) or not context.strip():
            raise ValueError("context must be a non-empty string")
        self._context = context

    def screen(self, key: str) -> Screen:
        return self._screens[key]

    def is_visible(self, key: str) -> bool:
        if key not in self._screens:
            return False
        contexts = self._screens[key].contexts
        return ANY_CONTEXT in contexts or self._context in contexts

    def visible_screens(self) -> list[Screen]:
        return [self._screens[k] for k in self._order if self.is_visible(k)]

    def shortcut_map(self) -> dict[str, str]:
        return {self._screens[k].shortcut: k for k in self._order if self.is_visible(k)}

    # -- navigation --------------------------------------------------------
    def can_go_back(self) -> bool:
        return any(self.is_visible(k) for k in self._back)

    def can_go_forward(self) -> bool:
        return any(self.is_visible(k) for k in self._forward)

    def navigate(self, key: str) -> bool:
        if key == self._current or not self.is_visible(key):
            return False
        self._back.append(self._current)
        self._forward.clear()
        self._current = key
        return True

    def back(self) -> bool:
        return self._step(self._back, self._forward)

    def forward(self) -> bool:
        return self._step(self._forward, self._back)

    def handle_shortcut(self, text: str) -> bool:
        """Run the navigation for a key chord. Returns True when the screen changed."""
        shortcut = normalise_shortcut(text)
        if shortcut == BACK_SHORTCUT:
            return self.back()
        if shortcut == FORWARD_SHORTCUT:
            return self.forward()
        key = self._shortcuts.get(shortcut)
        return self.navigate(key) if key is not None else False

    def _step(self, source: list[str], sink: list[str]) -> bool:
        for index in range(len(source) - 1, -1, -1):
            if self.is_visible(source[index]):
                target = source[index]
                del source[index:]
                sink.append(self._current)
                self._current = target
                return True
        return False
