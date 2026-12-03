"""
==========================================================================
원화 강도 — 원화가 지금 얼마나 센지를 일별 숫자로
==========================================================================
[화면 구성]
 1. 원화 고유 강도(1개월)를 가장 크게, 그 아래 종합지수·판정 카드
 2. 종합지수와 원/달러 환율(축 반전)을 함께 그린 1년 차트
 3. 통화별 1개월 변화율과 종합지수 기여도
 4. 읽는 법

계산은 engines/krw_strength.py, 환율 수집은 engines/fx.py 를 씁니다.
==========================================================================
"""

import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import storage  # noqa: E402
import ui  # noqa: E402
from auth import require_login, 로그아웃_버튼  # noqa: E402
from engines import krw_strength as KS  # noqa: E402

require_login(page_title="원화 강도", page_icon="💪", layout="centered")
ui.모바일_스타일()
로그아웃_버튼()
ui.테마_안내()
storage.저장소_사이드바()

ui.페이지_메뉴(__file__)
st.title("💪 원화 강도")


@st.cache_data(ttl=3600, show_spinner=False)
def 자료_조회():
    return KS.자료_모으기()


with st.sidebar:
    st.header("⚙️ 조회 설정")
    if st.button("🔄 최신 데이터 새로고침", width="stretch", key="원화_새로고침"):
        자료_조회.clear()
        st.rerun()
    st.divider()
    가중 = " · ".join(f"{KS.통화정보[c][1]} {w:.0%}" for c, w in KS.교역가중치.items())
    st.caption(f"종합지수 가중치: {가중}")

try:
    with st.spinner("달러·위안·유로·엔·달러인덱스를 불러오는 중이에요..."):
        표, 출처 = 자료_조회()
    r = KS.요약(표)
except Exception as error:  # noqa: BLE001
    st.error("환율 데이터를 가져오지 못했어요. 인터넷 연결을 확인한 뒤 새로고침해 주세요.")
    st.code(str(error))
    st.stop()

기준일 = r["기준일"].strftime("%Y년 %m월 %d일")
강 = r["고유강도"]


def _부호뱃지(라벨, 값):
    종류 = "좋음" if 값 > 0.1 else ("나쁨" if 값 < -0.1 else "중립")
    return ui.뱃지(f"{라벨} {값:+.2f}%p", 종류)


# ==========================================================================
# 1. 핵심 숫자
# ==========================================================================
한달 = 강["1개월"]
ui.헤드라인(
    f"원화 고유 강도 · 1개월 ({기준일} 종가)",
    f"{한달['강도']:+.2f}%p",
    부제=(f"원화(달러 대비) {한달['원화변화']:+.2f}% + "
         f"달러인덱스 {한달['달러변화']:+.2f}%"),
    뱃지들=[_부호뱃지("1일", 강["1일"]["강도"]),
          _부호뱃지("3개월", 강["3개월"]["강도"])])

if 한달["원화변화"] > 0 and 한달["달러변화"] > 0:
    st.success("달러도 강한데 원화가 더 강합니다 — 원화 자체의 힘입니다.", icon="💪")
elif 한달["원화변화"] > 0 >= 한달["달러변화"]:
    st.info("원화가 올랐지만 달러 약세의 영향이 섞여 있습니다.", icon="ℹ️")
elif 한달["강도"] < 0:
    st.warning("달러 흐름을 감안해도 원화가 약합니다.", icon="⚠️")

ui.카드_줄([
    ("원화 종합지수 (1년 전 = 100)", f"{r['현재']:.2f}",
     f"전일 대비 {r['전일대비']:+.2f}", "초록" if r["전일대비"] >= 0 else "빨강"),
    ("판정 (최근 1년 백분위)", r["판정"],
     f"상위 {100 - r['백분위']:.0f}% · 백분위 {r['백분위']:.0f}",
     {"좋음": "초록", "나쁨": "빨강"}.get(r["판정종류"], "회색")),
], 열수=2)


# ==========================================================================
# 2. 종합지수 · 원/달러 (1년)
# ==========================================================================
st.divider()
ui.섹션("최근 1년 흐름", "두 선이 **같이 오르면 원화 강세**입니다. "
                     "원/달러 축은 뒤집어 그렸습니다.")

시작 = 표.index.max() - pd.DateOffset(years=1)
지수 = r["지수"][r["지수"].index >= 시작]
달러 = 표.loc[표.index >= 시작, "USD"]

fig = go.Figure()
fig.add_trace(go.Scatter(x=지수.index, y=지수.values, name="원화 종합지수",
                         line=dict(color=ui.색["파랑"], width=2.4),
                         hovertemplate="%{y:.2f}<extra>종합지수</extra>"))
fig.add_trace(go.Scatter(x=달러.index, y=달러.values, name="원/달러 (축 반전)",
                         yaxis="y2", line=dict(color=ui.색["청록"], width=1.6,
                                               dash="dot"),
                         hovertemplate="%{y:,.1f}원<extra>원/달러</extra>"))
fig.add_hline(y=100, line_dash="dash", line_color=ui.색["회색"])
fig.update_layout(
    height=380, margin=dict(l=10, r=10, t=56, b=10), hovermode="x unified",
    yaxis=dict(title="종합지수"),
    yaxis2=dict(title="원/달러 (↑ 원화 강세 · 축 반전)", overlaying="y",
                side="right", autorange="reversed", showgrid=False),
    legend=dict(orientation="h", y=1.14, x=0, yanchor="bottom",
                font=dict(size=10)))
ui.차트(fig)


# ==========================================================================
# 3. 통화별 1개월
# ==========================================================================
st.divider()
ui.섹션("통화별 1개월", "어느 통화 대비 원화가 강해졌는지와, 그게 종합지수를 "
                    "얼마나 움직였는지입니다.")
기여 = r["기여"].sort_values("기여도", ascending=False)
st.dataframe(
    기여[["통화", "가중치", "원화가치변화", "기여도"]],
    hide_index=True, width="stretch",
    column_config={
        "가중치": st.column_config.NumberColumn("가중치", format="%.0f%%"),
        "원화가치변화": st.column_config.NumberColumn(
            "원화 가치 변화", format="%+.2f%%",
            help="그 통화 대비 원화 가치가 1개월 동안 변한 비율 (+ = 원화 강세)"),
        "기여도": st.column_config.NumberColumn(
            "지수 기여", format="%+.2f%%p",
            help="가중치 × 로그 변화. 모두 더하면 종합지수의 1개월 변화와 거의 같습니다"),
    })
st.caption(f"합계 {기여['기여도'].sum():+.2f}%p ≈ 종합지수 1개월 변화")


# ==========================================================================
# 4. 읽는 법
# ==========================================================================
st.divider()
with st.expander("📖 읽는 법", expanded=False):
    st.markdown(
        "- **원화 고유 강도** = 원/달러 환율 하락률 + 달러인덱스 상승률. "
        "달러가 강한데도 원화가 강하면 크게 ＋, 원화 강세가 달러 약세 덕분이면 "
        "0 근처입니다.\n"
        "- **원화 종합지수** = 위안·달러·유로·엔 대비 원화 가치를 교역 비중으로 "
        "가중한 기하평균. 1년 전 = 100, 100보다 높으면 1년 전보다 원화 강세입니다.\n"
        "- **판정** = 종합지수가 최근 1년 중 어디쯤인지(백분위). "
        "80 이상 강세 · 60 다소 강세 · 40 중립 · 20 다소 약세 · 그 아래 약세.\n\n"
        "참고용 지표이며 투자·환전 조언은 아닙니다.")

st.caption("데이터 출처: " + " · ".join(f"{k} {v}" for k, v in 출처.items())
           + " · 휴장일은 직전 값으로 채움 · 1시간 단위로 캐시됩니다.")
