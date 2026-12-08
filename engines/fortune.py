"""오늘의 운세 — 네이버 검색 '띠별 운세' · '별자리 운세'.

네이버 검색 결과 페이지(search.naver.com)가 오늘 운세를 HTML 안에 바로 넣어
보내 줍니다(자바스크립트 없이도 보임). 그래서 '소띠 운세', '양자리 운세'
검색 페이지를 받아 아래 표시를 읽습니다.
  <span class="date _cs_fortune_time">오늘 2026.12.08.</span>
  <p class="text _cs_fortune_text">총평…</p>
  <dl class="_cs_fortune_list"><dt><em>85</em>년생</dt><dd>…</dd>…</dl>
페이지에는 오늘·내일·이주·이달 판이 차례로 들어 있고 첫 번째가 '오늘'입니다.

대상은 config/fortune.json 에서 바꿉니다.
같은 띠·별자리는 한 번만 조회하고, 실패해도 예외를 던지지 않습니다.
"""
import html
import json
import os
import re
import urllib.parse
import urllib.request

띠들 = ["쥐", "소", "호랑이", "토끼", "용", "뱀", "말", "양", "원숭이", "닭", "개", "돼지"]
별자리들 = ["물병자리", "물고기자리", "양자리", "황소자리", "쌍둥이자리", "게자리",
         "사자자리", "처녀자리", "천칭자리", "전갈자리", "사수자리", "염소자리"]
설정파일 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "config", "fortune.json")
_머리 = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        "Accept-Language": "ko-KR,ko;q=0.9"}


def 띠(태어난해: int) -> str:
    """1984=쥐, 1985=소 … (양력 해 기준)."""
    return 띠들[(int(태어난해) - 1984) % 12] + "띠"


def 설정_읽기(경로=설정파일) -> dict:
    try:
        with open(경로, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _글(조각: str) -> str:
    조각 = re.sub(r"<[^>]+>", " ", 조각)
    return re.sub(r"\s+", " ", html.unescape(조각)).strip()


def 페이지_읽기(본문: str) -> dict:
    """검색 페이지 HTML → {"날짜","총평","생년":{"85":"…"}}. 못 찾으면 {}."""
    m = re.search(r'_cs_fortune_text"[^>]*>(.*?)</p>', 본문, re.S)
    if not m:
        return {}
    총평 = re.sub(r"<strong>.*?</strong>", "", m.group(1), flags=re.S)  # 별자리 날짜범위
    결과 = {"총평": _글(총평), "생년": {}}
    앞 = 본문[:m.start()]
    d = re.findall(r'_cs_fortune_time"[^>]*>([^<]*)<', 앞)
    if d:
        숫자 = re.search(r"(\d{4})\.(\d{2})\.(\d{2})", d[-1])
        if 숫자:
            결과["날짜"] = "-".join(숫자.groups())
    뒤 = 본문[m.end():]
    l = re.search(r'_cs_fortune_list"[^>]*>(.*?)</dl>', 뒤, re.S)
    # 생년 목록은 바로 이어지는 것만(별자리엔 없음 — 다음 판 것을 잘못 잡지 않게)
    if l and l.start() < 400:
        for 해, 말 in re.findall(r"<em>(\d+)</em>\s*년생</dt>\s*<dd>(.*?)</dd>",
                               l.group(1), re.S):
            결과["생년"][해] = _글(말)
    return 결과


def 조회(검색어: str, 시간제한=10) -> dict:
    주소 = ("https://search.naver.com/search.naver?where=nexearch&query="
          + urllib.parse.quote(검색어))
    req = urllib.request.Request(주소, headers=_머리)
    with urllib.request.urlopen(req, timeout=시간제한) as r:
        본문 = r.read().decode("utf-8", "replace")
    결과 = 페이지_읽기(본문)
    if not 결과.get("총평"):
        raise ValueError("운세 글을 찾지 못함")
    return 결과


def 줄이기(글: str, 길이=80) -> str:
    """앞부분 위주로 — 문장 끝에서 자르고, 첫 문장부터 길면 말줄임."""
    글 = (글 or "").strip()
    if len(글) <= 길이:
        return 글
    문장들 = re.split(r"(?<=[.!?다요])\s+", 글)
    out = ""
    for s in 문장들:
        if len(out) + len(s) + 1 > 길이:
            break
        out = (out + " " + s).strip()
    return out or 글[:길이 - 1] + "…"


def 모으기(사람들=None, 오늘날짜=None, 조회함수=None) -> dict:
    """{"날짜", "사람들":[{이름,아이콘,해,띠,별자리,띠운세,생년운세,별운세,오류}]}.
    같은 띠·별자리는 한 번만 조회. 절대 예외를 던지지 않습니다."""
    if 사람들 is None:
        설정 = 설정_읽기()
        if not 설정.get("켜기", True):
            return {}
        사람들 = 설정.get("사람들") or []
    조회함수 = 조회함수 or 조회
    담 = {}

    def 가져오기(q):
        if q not in 담:
            try:
                담[q] = 조회함수(q)
            except Exception as e:
                담[q] = {"오류": f"{type(e).__name__}: {e}"}
        return 담[q]

    결과 = []
    for p in 사람들:
        try:
            해 = int(p["태어난해"])
            t = 띠(해)
            별 = p.get("별자리") or ""
            a = 가져오기(f"{t} 운세")
            b = 가져오기(f"{별} 운세") if 별 else {"오류": "별자리 없음"}
            결과.append({
                "이름": p.get("이름", "?"), "아이콘": p.get("아이콘", "👤"),
                "해": 해, "띠": t, "별자리": 별,
                "띠운세": a.get("총평"), "띠날짜": a.get("날짜"),
                "생년운세": (a.get("생년") or {}).get(f"{해 % 100:02d}"),
                "별운세": b.get("총평"), "별날짜": b.get("날짜"),
            })
        except Exception as e:
            결과.append({"이름": p.get("이름", "?"), "아이콘": p.get("아이콘", "👤"),
                       "오류": str(e)})
    return {"날짜": 오늘날짜, "사람들": 결과}
