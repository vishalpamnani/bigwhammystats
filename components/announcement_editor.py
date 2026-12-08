from pathlib import Path

from streamlit.components import v1


def announcement_editor(**kwargs):
    # Streamlit 1.49 resolves registration from the caller's importable module.
    # Register here on use so the active Streamlit runtime serves the frontend.
    editor = v1.declare_component("announcement_editor", path=Path(__file__).resolve().with_suffix(""))
    return editor(**kwargs)
