"""화면 꾸밈. 판정 색은 스냅샷의 display.color 를 쓰고, 여기에는 판정 배지 색만 둔다."""
import html

import streamlit as st

VERDICT_COLOR = {"real": "#D64545", "noise": "#757575", "hold": "#E0A100"}

CSS = """
<style>
.card {border:1px solid #D5DFEC; border-top:3px solid #043F8B; border-radius:8px; padding:14px 16px; background:#fff; height:100%;}
.card .t {font-size:13px; color:#5A6380;}
.card .v {font-size:26px; font-weight:700; margin:4px 0; color:#043F8B;}
.card .s {font-size:12px; color:#5A6380;}
.badge {display:inline-block; padding:2px 8px; border-radius:10px; color:#fff; font-size:12px;}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def badge(code: str, label: str) -> str:
    color = VERDICT_COLOR.get(code, "#757575")
    return f'<span class="badge" style="background:{color}">{html.escape(label)}</span>'


def card(title: str, value: str, sub: str, verdict_html: str = "", gray: bool = False):
    bg = "background:#F1F1F1;" if gray else ""
    st.markdown(
        f'<div class="card" style="{bg}"><div class="t">{html.escape(title)} {verdict_html}</div>'
        f'<div class="v">{html.escape(value)}</div><div class="s">{html.escape(sub)}</div></div>',
        unsafe_allow_html=True,
    )
