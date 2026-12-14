"""스냅샷 읽기. 화면은 이 파일이 돌려준 값만 쓰고 숫자를 다시 세지 않는다 (CLAUDE.md · SCHEMA.md)."""
import json
from pathlib import Path

import streamlit as st

# publish_site.py 가 검증을 통과한 스냅샷만 여기에 둔다
DATA_DIR = Path(__file__).resolve().parent.parent / "site" / "data"
CYCLES = {"weekly": "주간", "monthly": "월간"}


@st.cache_data
def load(cycle: str) -> dict | None:
    path = DATA_DIR / f"snapshot_{cycle}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def fmt(value, unit: str) -> str:
    """표시용 글자. 계산이 아니라 자릿수만 정한다."""
    if value is None:
        return "—"
    if unit == "%":
        return f"{value:.2f}%"
    if isinstance(value, float) and not value.is_integer():
        return f"{value:,.1f}{unit}"
    return f"{value:,.0f}{unit}"
