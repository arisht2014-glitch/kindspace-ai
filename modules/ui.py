"""Reusable branded loading indicators for Aurelora's long-running actions."""
from contextlib import contextmanager
from html import escape

import streamlit as st


def render_aurelora_loader(message, detail=None, target=None):
    """Render the standard animated Aurelora loader and return its Streamlit placeholder."""
    placeholder = target if target is not None else st.empty()
    safe_message = escape(str(message or "Aurelora is working…"))
    safe_detail = escape(str(detail or "Preparing your request"))
    placeholder.markdown(
        f"""
        <style>
        @keyframes aurelora-global-loader-spin {{
            to {{ transform: rotate(360deg); }}
        }}
        @keyframes aurelora-global-loader-pulse {{
            0%, 100% {{ opacity: .62; transform: scale(.94); }}
            50% {{ opacity: 1; transform: scale(1.04); }}
        }}
        .aurelora-global-loader {{
            display: flex; align-items: center; gap: 14px;
            padding: 18px 20px; margin: 12px 0 20px;
            border: 1px solid rgba(117, 230, 210, .24);
            border-radius: 16px;
            background: linear-gradient(110deg, rgba(13, 38, 59, .96), rgba(24, 27, 63, .94));
            box-shadow: 0 8px 28px rgba(0, 0, 0, .16);
        }}
        .aurelora-global-loader-ring {{
            width: 30px; height: 30px; flex: 0 0 30px;
            border-radius: 50%;
            border: 3px solid rgba(119, 235, 214, .18);
            border-top-color: #7df3d8;
            border-right-color: #a89cff;
            animation: aurelora-global-loader-spin .85s linear infinite;
            box-shadow: 0 0 16px rgba(91, 226, 202, .18);
        }}
        .aurelora-global-loader-title {{
            color: #f4fbff; font-size: 16px; font-weight: 650;
            letter-spacing: .01em; line-height: 1.35;
        }}
        .aurelora-global-loader-subtitle {{
            color: #a9bfd1; font-size: 12px; margin-top: 4px;
        }}
        .aurelora-global-loader-spark {{
            display: inline-block; margin-right: 6px;
            animation: aurelora-global-loader-pulse 1.5s ease-in-out infinite;
        }}
        @media (prefers-reduced-motion: reduce) {{
            .aurelora-global-loader-ring,
            .aurelora-global-loader-spark {{ animation: none; }}
        }}
        </style>
        <div class="aurelora-global-loader" role="status" aria-live="polite">
            <div class="aurelora-global-loader-ring"></div>
            <div>
                <div class="aurelora-global-loader-title">
                    <span class="aurelora-global-loader-spark">✦</span>{safe_message}
                </div>
                <div class="aurelora-global-loader-subtitle">{safe_detail}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    return placeholder


@contextmanager
def aurelora_loader(message, detail=None):
    """Show the branded loader for a bounded operation, then remove it."""
    placeholder = render_aurelora_loader(message, detail)
    try:
        yield placeholder
    finally:
        placeholder.empty()
