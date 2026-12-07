"""
==========================================================================
공포지수 — CNN 공포·탐욕 지수 · VIX
==========================================================================
아침 브리핑의 '😨 공포지수' 한 줄에 씁니다. 둘 다 실패해도 예외를 던지지
않고 {"오류": 이유} 를 돌려줍니다 — 브리핑은 그 항목만 '조회 실패' 로
적고 그대로 보냅니다.

[CNN 공포·탐욕]  https://edition.cnn.com/markets/fear-and-greed
  CNN 웹페이지가 쓰는 자료 주소(공식 API 아님)에서 받습니다. 주소나 모양이
  바뀌면 실패할 수 있습니다. 점수 0~100, 단계 5개.
[VIX]  야후 ^VIX 일봉. 기준일 전에 끝난 미국 장의 종가와 그 전 종가.

[이 파일은 streamlit 을 쓰지 않습니다]
==========================================================================
"""

import json
import urllib.request
from datetime import datetime, timedelta

CNN_주소 = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"

# CNN 이 주는 단계 이름 → 메시지에 보일 이름
단계이름 = {
    "extreme fear": "극단적 공포 (Extreme Fear)",
    "fear": "공포 (Fear)",
    "neutral": "중립 (Neutral)",
    "greed": "탐욕 (Greed)",
    "extreme greed": "극단적 탐욕 (Extreme Greed)",
}


def _단계(점수: float) -> str:
    """CNN 과 같은 구간 (0-25 / 25-45 / 45-55 / 55-75 / 75-100)."""
    for 끝, 이름 in ((25, "extreme fear"), (45, "fear"), (55, "neutral"), (75, "greed")):
        if 점수 < 끝:
            return 이름
    return "extreme greed"


def CNN_공포탐욕(시간제한: int = 15) -> dict:
    """{"점수", "단계", "전일", "변동", "시각"} 또는 {"오류"}."""
    try:
        요청 = urllib.request.Request(CNN_주소, headers={
            # 브라우저처럼 보내지 않으면 418 로 거절합니다
            "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"),
            "Accept": "application/json",
            "Referer": "https://edition.cnn.com/",
            "Origin": "https://edition.cnn.com"})
        with urllib.request.urlopen(요청, timeout=시간제한) as resp:
            js = json.loads(resp.read().decode("utf-8"))
        칸 = js.get("fear_and_greed") or {}
        점수 = float(칸["score"])
        전일 = 칸.get("previous_close")
        단계 = str(칸.get("rating") or _단계(점수)).strip().lower()
        return {"점수": 점수, "단계": 단계이름.get(단계, 단계),
                "전일": float(전일) if 전일 is not None else None,
                "변동": (점수 - float(전일)) if 전일 is not None else None,
                "시각": 칸.get("timestamp")}
    except Exception as e:                                   # noqa: BLE001
        return {"오류": f"{type(e).__name__}: {e}"[:120]}


def VIX(기준전: str, 조회=None) -> dict:
    """{"값", "전값", "변동", "날짜"} 또는 {"오류"}.

    기준전 — "2026-12-08" (한국 날짜). 미국 현지 날짜가 이보다 앞선 봉만 씁니다.
    조회   — 야후 차트를 부르는 함수 (점검용으로 바꿔 끼움).
    """
    try:
        if 조회 is None:
            from engines import portfolio as PF
            조회 = PF._야후_조회
        d = 조회("^VIX", 기간="1mo")
        시차 = int((d.get("meta") or {}).get("gmtoffset") or 0)
        종가 = ((d.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
        짝 = []
        for t, v in zip(d.get("timestamp") or [], 종가):
            if v is None:
                continue
            날 = (datetime(1970, 1, 1) + timedelta(seconds=t + 시차)).date().isoformat()
            if 날 < 기준전:
                짝.append((날, float(v)))
        if len(짝) < 2:
            raise ValueError("VIX 종가가 모자랍니다")
        (전날, 전값), (날, 값) = 짝[-2], 짝[-1]
        return {"값": 값, "전값": 전값, "변동": 값 - 전값, "날짜": 날}
    except Exception as e:                                   # noqa: BLE001
        return {"오류": f"{type(e).__name__}: {e}"[:120]}
