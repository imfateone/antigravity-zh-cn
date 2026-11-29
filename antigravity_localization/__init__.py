"""Assemble the offline Electron preload from packaged JavaScript modules."""

from pathlib import Path

_RENDERER_DIR = Path(__file__).with_name("renderer")


def renderer_source(filename):
    return (_RENDERER_DIR / filename).read_text(encoding="utf-8")


def build_preload():
    # The marker is also used by the update center to detect an installed patch.
    return (
        "// Antigravity Chinese Localization Engine\n(() => {\n"
        + "\n".join(
            renderer_source(name)
            for name in (
                "catalog.js",
                "formatters.js",
                "antigravity_dom.js",
                "mount_walk.js",
                "portal_registry.js",
                "engine.js",
            )
        )
        + "\n})();\n"
    )
