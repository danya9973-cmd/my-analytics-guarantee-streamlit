"""경기신보 보증 심사 처리 대시보드 (Streamlit).  실행: streamlit run streamlit_app.py

site/data/snapshot_<cycle>.json 만 읽는다. 숫자를 다시 세지 않는다 — 판정 · 기여도 · 실험 숫자는 모두 스냅샷에서 옮긴다.
"""
import html
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dash.data import CYCLES, fmt, load
from dash.style import badge, card, inject_css

st.set_page_config(page_title="보증 심사 처리 대시보드", page_icon=":material/monitoring:", layout="wide")
inject_css()

# 재단 CI 시그니처(가로형) — HTML 대시보드와 같은 파일(site/assets/logo/). 파일이 없으면 넘어간다
LOGO = Path(__file__).parent / "site/assets/logo/gcgf-signature.png"
if LOGO.exists():
    st.logo(str(LOGO), size="large")

# ---------------- 사이드바 ----------------
with st.sidebar:
    cycle = st.radio("주기", list(CYCLES), format_func=CYCLES.get, horizontal=True)

snap = load(cycle)
if snap is None:
    st.error("스냅샷이 없습니다. pipeline/run.py → tools/verify_gcgf.py → tools/publish_site.py 를 먼저 돌리세요.")
    st.stop()

kpis = snap.get("kpis") or []
with st.sidebar:
    st.caption(f"기간: {snap['period']['label']}")
    st.caption(f"데이터 마감: {snap.get('data_cutoff')} · 생성: {snap.get('generated_at', '')[:16]}")

# ---------------- 헤더 + KPI 카드 ----------------
st.title(snap.get("title", "보증 심사 처리"))
st.caption(f"{snap['period']['label']} · 지난 주기 {snap['previous_period']['label']}")

if kpis:
    cols = st.columns(len(kpis))
    for col, k in zip(cols, kpis):
        d, v = k.get("display", {}), k.get("verdict", {})
        value = fmt(k["current"].get("value"), k["unit"]) if d.get("show", True) else d.get("text", "—")
        prev = fmt(k["previous"].get("value"), k["unit"])
        with col:
            card(k["name"], value, f"지난 주기 {prev} · {v.get('reason', '')}",
                 badge(v.get("code", ""), v.get("label", "")), gray=d.get("gray", False))

tab_change, tab_seg, tab_exp, tab_fc = st.tabs([
    ":material/insights: 변화 판정", ":material/account_tree: 기여도", ":material/science: 실험", ":material/trending_up: 전망",
])

# ---------------- 탭 1: 변화 판정 ----------------
with tab_change:
    if not kpis:
        st.info("이번 스냅샷에 지표가 없습니다.")
    else:
        names = {k["id"]: k["name"] for k in kpis}
        kid = st.selectbox("지표", list(names), format_func=names.get, key="chg_kpi")
        k = next(x for x in kpis if x["id"] == kid)
        v = k["verdict"]
        st.markdown(f"**{html.escape(k['name'])}** {badge(v['code'], v['label'])} — {html.escape(v.get('reason', ''))}",
                    unsafe_allow_html=True)

        trend = pd.DataFrame(k.get("trend") or k.get("history") or [])
        if not trend.empty:
            fig = go.Figure(go.Scatter(x=trend["period"], y=trend["value"], mode="lines+markers", name=k["name"]))
            chance = v.get("checks", {}).get("chance", {})
            if chance.get("method") == "xmr" and chance.get("lower") is not None:
                for y, name in [(chance["center"], "중심"), (chance["lower"], "관리 하한"), (chance["upper"], "관리 상한")]:
                    fig.add_hline(y=y, line_dash="dot", annotation_text=name)
            fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), yaxis_title=k["unit"])
            st.plotly_chart(fig, width="stretch")

        st.markdown("**근거**")
        for e in v.get("evidence", []):
            st.markdown(f"- {e}")

# ---------------- 탭 2: 기여도 ----------------
with tab_seg:
    k = next((x for x in kpis if x["id"] == st.session_state.get("chg_kpi")), kpis[0] if kpis else None)
    segs = (k or {}).get("segments") or []
    if not segs:
        st.info("이 지표는 기여도 분석이 없습니다(값을 숨긴 주기이거나 나눠 볼 차원이 없음).")
    else:
        st.caption(f"지표: {k['name']} — 변화 판정 탭에서 고른 지표")
        dims = {s["dim"]: s for s in segs}
        dim = st.selectbox("나눠 볼 차원", list(dims))
        s = dims[dim]
        st.caption(f"전체 차이 {s.get('delta')} · 세그먼트 {s.get('n_segments')}개")
        df = pd.DataFrame(s.get("all") or s.get("top") or [])
        if not df.empty:
            top = df.reindex(df["contribution"].abs().sort_values(ascending=False).index).head(15)
            fig = go.Figure(go.Bar(x=top["contribution"], y=top["segment"], orientation="h"))
            fig.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10), yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig, width="stretch")
            st.dataframe(df, hide_index=True, width="stretch")

        dec = s.get("decomposition")
        if dec:  # 비율 · a/b 지표만 (SCHEMA.md 3.3)
            st.markdown("**믹스 효과 · 레이트 효과** — 구성이 바뀐 몫과 세그먼트 안 비율이 바뀐 몫")
            c = st.columns(4)
            c[0].metric("전체 차이", f"{dec['total_pp']:+.2f}%p")
            c[1].metric("믹스 효과", f"{dec['mix_pp']:+.2f}%p")
            c[2].metric("레이트 효과", f"{dec['rate_pp']:+.2f}%p")
            c[3].metric("믹스 비중", f"{dec['mix_share']:.0%}")
            if "믹스 효과" in (k.get("verdict", {}).get("flags") or []):
                st.warning("믹스 효과 비중이 기준 이상입니다 — 비율 변화가 구성 변화에서 나왔을 수 있습니다.")

        fus = s.get("followups") or []
        if fus:
            st.markdown("**다음 주기 확인 사항**")
            st.dataframe(pd.DataFrame([{
                "세그먼트": f["segment"], "연 주기": f["opened_label"], "연 주기 값": f["value_at_open"],
                "이번 값": f["value"], "확인 끝 범위": f"{f['close_when']['lower']} ~ {f['close_when']['upper']}",
                "상태": f["label"], "근거": f["why"],
            } for f in fus]), hide_index=True, width="stretch")

# ---------------- 탭 3: 실험 ----------------
with tab_exp:
    items = (snap.get("experiments") or {}).get("items") or []
    if not items:
        st.info("이번 스냅샷에 실험이 없습니다.")
    else:
        rows = [{"ID": e["id"], "이름": e["name"], "상태": e["status"], "판정": e.get("verdict_label"),
                 "판정 예정일": e.get("decision_date")} for e in items]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        eid = st.selectbox("실험 자세히", [e["id"] for e in items])
        e = next(x for x in items if x["id"] == eid)
        st.subheader(e.get("title") or e["name"])
        st.caption(e.get("hypothesis", ""))
        for w in e.get("why", []):
            st.markdown(f"- {w}")

        # 판정 절차 다섯 단계 — 단계 이름은 experiments.order
        order = {o["id"]: o["text"] for o in snap["experiments"].get("order", [])}
        STATE = {"pass": "✅ 통과", "fail": "❌ 걸림", "flag": "⚠️ 주의", "skip": "— 건너뜀", "na": "해당 없음"}
        if e.get("steps"):
            st.markdown("**판정 절차**")
            st.dataframe(pd.DataFrame([{
                "단계": order.get(x["id"], x["id"]), "결과": STATE.get(x["state"], x["state"]), "근거": x.get("note", ""),
            } for x in e["steps"]]), hide_index=True, width="stretch")

        t, m = e.get("test") or {}, e.get("measure") or {}
        if t:
            c = st.columns(4)
            c[0].metric("A (기존)", f"{t['rate_A']:.2%}", f"{m.get('A', {}).get('n', 0):,}{m.get('unit', '')}", delta_color="off")
            c[1].metric("B (새 안)", f"{t['rate_B']:.2%}", f"{m.get('B', {}).get('n', 0):,}{m.get('unit', '')}", delta_color="off")
            c[2].metric("차이", f"{t['diff_pp']:+.2f}%p", f"상대 {t['lift_pct']:+.1f}%", delta_color="off")
            lo, hi = t["ci95_pp"]
            c[3].metric("95% 구간", f"[{lo:.2f}, {hi:.2f}]%p", f"p = {t['p']:.4g}", delta_color="off")

        g = e.get("guardrail") or {}
        if g:
            if g.get("evaluated") is False:
                st.caption(f"가드레일 «{g.get('name')}»: {g.get('note', '측정하지 않음')}")
            elif g.get("rate_A") is not None:
                st.caption(f"가드레일 «{g['name']}» ({'낮을수록' if g.get('better') == 'lower' else '높을수록'} 좋음): "
                           f"A {g['rate_A']:.2%} · B {g['rate_B']:.2%} · p = {g.get('p', float('nan')):.4g}")

        left, right = st.columns(2)
        tl = e.get("timeline") or []
        if tl:
            with left:
                st.markdown("**시점별 누적 결과**")
                d = pd.DataFrame(tl)
                fig = go.Figure([go.Scatter(x=d["day"], y=d["rate_A"], name="A", mode="lines+markers"),
                                 go.Scatter(x=d["day"], y=d["rate_B"], name="B", mode="lines+markers")])
                fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="일", yaxis_tickformat=".0%")
                st.plotly_chart(fig, width="stretch")
        nv = (e.get("novelty") or {}).get("buckets") or []
        if nv:
            with right:
                st.markdown("**구간별 상대 효과 (노벨티 점검)**")
                d = pd.DataFrame(nv)
                fig = go.Figure(go.Bar(x=d["label"], y=d["lift"]))
                fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="%")
                st.plotly_chart(fig, width="stretch")

        sp = e.get("sample_plan")
        if sp:
            st.markdown("**필요 표본 · 기간**")
            st.markdown(
                f"- 기준 비율 {sp['base_rate']:.2%} · 최소 검출 효과 {sp['mde_relative_pct']}% · α {sp['alpha']} · 검정력 {sp['power']}\n"
                f"- 그룹당 {sp['need_per_group']:,}명 (합 {sp['need_total']:,}명) · 하루 유입 {sp['traffic_per_day']:,} → 필요 {sp['days_needed']}일 · 계획 {sp['planned_days']}일"
            )
            if not sp.get("detectable_in_plan", True):
                st.warning("검정력 부족 — 정한 기간으로는 최소 검출 효과를 검출할 수 없습니다.")
        if e.get("more"):
            st.info(f"보류 — 그룹당 {e['more'].get('perGroup')}명 · {e['more'].get('days')}일 더 필요합니다.")

    reg = (snap.get("registry") or {}).get("items") or []
    if reg:
        with st.expander(f"실험 레지스트리 ({len(reg)}건) — rules/experiments.yaml 그대로"):
            st.dataframe(pd.json_normalize(reg), hide_index=True, width="stretch")

# ---------------- 탭 4: 전망 ----------------
with tab_fc:
    fc = snap.get("forecast")
    if not fc:
        st.info("이 주기에는 전망이 없습니다(주간 스냅샷에만 있음).")
    else:
        unit = fc.get("unit", "")

        def answer_block(a):
            if not a:
                return
            st.subheader(a.get("title", ""))
            for line in a.get("lines", []):
                st.markdown(f"- **{line.get('label', '')}** {line.get('text', '')}")

        sub = st.tabs(["월말 전망", "왜 모자라나", "일정", "이번 주 대응", "주간 리뷰", "메울 방안"])

        with sub[0]:  # SCHEMA.md 10 · 10.1
            answer_block(fc.get("answer"))
            fig = go.Figure()
            td = pd.DataFrame(fc["to_date"]["days"])
            fig.add_scatter(x=td["date"], y=td["cumulative"], name="실적 누적", mode="lines+markers")
            if fc.get("target"):
                pc = pd.DataFrame(fc["target"]["pace"])
                fig.add_scatter(x=pc["date"], y=pc["cumulative"], name="목표 페이스", line=dict(dash="dot"))
            for sc in [fc.get("baseline")] + (fc.get("scenarios") or []):
                if sc and sc.get("path"):
                    p = pd.DataFrame(sc["path"])
                    fig.add_scatter(x=p["date"], y=p["cumulative"], name=sc["label"].split("(")[0], line=dict(dash="dash"))
            fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), yaxis_title=unit)
            st.plotly_chart(fig, width="stretch")
            rows = [{"전망": sc["label"], "월말": sc.get("month_end"), "목표 대비 %": sc.get("vs_target_pct"),
                     "목표와 차이": sc.get("gap_to_target"), "채운 방식": sc.get("why")}
                    for sc in [fc.get("baseline")] + (fc.get("scenarios") or []) if sc]
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            rd = fc.get("required_daily")
            if rd:
                st.caption(f"{rd['label']}: {rd['value']:,.1f}{unit} — {rd['why']}")

        with sub[1]:  # SCHEMA.md 10.2
            why = fc.get("why")
            if not why:
                st.info("이 스냅샷에는 «왜 모자라나» 절이 없습니다.")
            else:
                answer_block(why.get("answer"))
                steps = (why.get("waterfall") or {}).get("steps") or []
                if steps:
                    fig = go.Figure(go.Waterfall(
                        x=[x["label"] for x in steps], y=[x["value"] for x in steps],
                        measure=["absolute"] + ["relative"] * (len(steps) - 2) + ["total"]))
                    fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10))
                    st.plotly_chart(fig, width="stretch")
                    st.caption((why.get("waterfall") or {}).get("note", ""))
                for sp_ in why.get("splits") or []:
                    with st.expander(f"{sp_['label']}별"):
                        st.dataframe(pd.DataFrame(sp_["rows"]), hide_index=True, width="stretch")

        with sub[2]:  # SCHEMA.md 11.1
            cal = fc.get("calendar")
            if not cal:
                st.info("일정 절이 없습니다.")
            else:
                answer_block(cal.get("answer"))
                if cal.get("not_added"):
                    st.markdown("**전망에 더하지 않은 일정**")
                    st.dataframe(pd.DataFrame([{"일정": n["label"], "이유": n["why"]} for n in cal["not_added"]]),
                                 hide_index=True, width="stretch")

        with sub[3]:  # SCHEMA.md 12
            iss, plan = fc.get("issues"), fc.get("plan")
            if iss:
                st.markdown(f"**{iss.get('title', '빠지는 칸')}**")
                st.dataframe(pd.DataFrame([{"순위": c["rank"], "칸": c["label"], "지금까지": c["to_date"], "12월 영향": c["amount"]}
                                           for c in iss.get("candidates", [])[: iss.get("top") or 10]]),
                             hide_index=True, width="stretch")
            if plan:
                st.subheader(plan.get("title", "이번 주 대응"))
                for line in plan.get("lines") or []:
                    st.markdown(f"- **{line.get('label', '')}** {line.get('text', '')}")
                st.dataframe(pd.DataFrame([{
                    "ID": r["id"], "대응": r["response"]["what"], "담당": r["response"].get("owner"),
                    "기간": f"{r['response']['start']} ~ {r['response']['end']}", "가정": r["assumption"]["text"],
                    "더할 건수": r["amount"],
                } for r in plan.get("responses", [])]), hide_index=True, width="stretch")

        with sub[4]:  # SCHEMA.md 13
            rv = fc.get("review")
            if not rv:
                st.info("이번 주기에는 주간 리뷰가 없습니다.")
            else:
                st.subheader(rv.get("title", "주간 리뷰"))
                st.caption(f"{rv['week']['label']} · 기준 넘음 {rv.get('met_n')}/{rv.get('n')}")
                for line in rv.get("lines") or []:
                    st.markdown(f"- **{line.get('label', '')}** {line.get('text', '')}")
                st.dataframe(pd.DataFrame([{
                    "ID": i["id"], "대응": i["label"], "담당": i.get("owner"), "기준 넘음": "예" if i.get("met") else "아니오",
                    "위치": i.get("where"), "설명": i.get("text"),
                } for i in rv.get("items", [])]), hide_index=True, width="stretch")
                rows = (rv.get("forecast") or {}).get("rows") or []
                if rows:
                    st.markdown("**12월 전망 — 지난주 대 이번 주**")
                    st.dataframe(pd.DataFrame([{"전망": r["label"], "지난주": r["prev"], "이번 주": r["cur"],
                                                "변화": r["delta"], "목표까지": r["gap"]} for r in rows]),
                                 hide_index=True, width="stretch")

        with sub[5]:  # SCHEMA.md 14
            lv = fc.get("levers")
            if not lv:
                st.info("메울 방안 절이 없습니다.")
            else:
                st.caption(f"목표까지 {lv['gap']:,.0f}{unit} · 남은 {lv['days']['n']}{lv['days']['unit']} · 방안끼리는 더하지 않습니다")
                st.dataframe(pd.DataFrame([{
                    "순위": c["rank"], "갈래": c["lever_label"], "방안": c["label"], "더 승인할 건수": c.get("amount"),
                    "차이 대비 %": c.get("pct_of_gap"), "근거": c.get("evidence_label"),
                    "이미 해 봄": "예" if c.get("tried") else "", "셈": c.get("formula"),
                } for c in lv.get("candidates", [])]), hide_index=True, width="stretch")
                for sk in lv.get("skipped") or []:
                    st.caption(f"쓰지 않은 실험 {sk['id']} {sk['name']}: {sk['why']}")

        for lim in fc.get("limits") or []:
            st.caption(f"· {lim}")

st.divider()
for lim in snap.get("limits") or []:
    st.caption(f"· {lim.get('text', '')}")
