"""Reusable branded loading indicators for Aurelora's long-running actions."""
from contextlib import contextmanager
from html import escape

import streamlit as st


def render_aurelora_loader(message, detail=None, target=None):
    """Render the shared Aurelora loader in the reference design."""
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
            0%, 100% {{ opacity: .72; transform: scale(.96); }}
            50% {{ opacity: 1; transform: scale(1.05); }}
        }}
        .aurelora-global-loader {{
            box-sizing: border-box;
            display: flex; align-items: center; gap: 17px;
            min-height: 103px;
            padding: 22px 26px; margin: 12px 0 20px;
            border: 1px solid rgba(73, 183, 177, .34);
            border-radius: 20px;
            background: linear-gradient(112deg, #0c1b35 0%, #171d3e 100%);
            box-shadow: 0 8px 28px rgba(0, 0, 0, .16);
        }}
        .aurelora-global-loader-ring {{
            width: 38px; height: 38px; flex: 0 0 38px;
            border-radius: 50%;
            background: conic-gradient(
                from -42deg,
                #70efd4 0deg,
                #8bdff0 42deg,
                #aa8cff 112deg,
                rgba(77, 181, 179, .22) 113deg,
                rgba(77, 181, 179, .22) 360deg
            );
            -webkit-mask: radial-gradient(
                farthest-side, transparent calc(100% - 3px), #000 calc(100% - 2.5px)
            );
            mask: radial-gradient(
                farthest-side, transparent calc(100% - 3px), #000 calc(100% - 2.5px)
            );
            animation: aurelora-global-loader-spin .95s linear infinite;
            filter: drop-shadow(0 0 6px rgba(91, 226, 202, .22));
        }}
        .aurelora-global-loader-copy {{ min-width: 0; }}
        .aurelora-global-loader-title {{
            color: #f4fbff; font-size: 16px; font-weight: 700;
            letter-spacing: .005em; line-height: 1.35;
        }}
        .aurelora-global-loader-subtitle {{
            color: #91bde9; font-size: 13px; line-height: 1.4;
            margin-top: 7px;
        }}
        .aurelora-global-loader-spark {{
            display: inline-block; margin-right: 7px;
            font-size: 19px; vertical-align: -1px;
            animation: aurelora-global-loader-pulse 1.5s ease-in-out infinite;
        }}
        @media (max-width: 520px) {{
            .aurelora-global-loader {{
                min-height: 92px; padding: 18px 16px; gap: 13px;
            }}
            .aurelora-global-loader-ring {{
                width: 34px; height: 34px; flex-basis: 34px;
            }}
            .aurelora-global-loader-title {{ font-size: 14px; }}
            .aurelora-global-loader-subtitle {{ font-size: 11px; }}
        }}
        @media (prefers-reduced-motion: reduce) {{
            .aurelora-global-loader-ring,
            .aurelora-global-loader-spark {{ animation: none; }}
        }}
        </style>
        <div class="aurelora-global-loader" role="status" aria-live="polite">
            <div class="aurelora-global-loader-ring" aria-hidden="true"></div>
            <div class="aurelora-global-loader-copy">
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
