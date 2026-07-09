#!/usr/bin/env python3
"""
SEO Content Pipeline — generates Korean AdSense-optimized articles
Usage: python3 this_script.py
Output: ~/blog-content/articles/ (one .txt per article)
"""
import json, os, sys
from datetime import datetime

# ── Hot Keywords (2026-06 기준, update weekly) ──
ARTICLES = [
    {
        "template": "drama_info",
        "title": "참교육 드라마 몇부작? 출연진, 시청률 정보 총정리",
        "data": {
            "drama_name": "참교육", "channel": "SBS", "day": "월화",
            "episodes": "16", "genre": "스릴러/드라마",
            "cast": "차은우, 김혜수",
            "plot": "학교 공간에서 벌어지는 은밀하고 잔혹한 진실을 파헤치는 이야기",
            "related1": "신입사원 강회장", "related2": "멋진 신세계"
        }
    },
    {
        "template": "drama_ratings",
        "title": "신입사원 강회장 시청률, 매회 최고 경신 중!",
        "data": {
            "drama_name": "신입사원 강회장", "channel": "MBC", "genre": "코미디/드라마"
        }
    },
    {
        "template": "trot_vote",
        "title": "미스트롯4 투표하기 방법, 문자투표 번호 총정리",
        "data": {
            "show": "미스트롯4",
            "ranking": "결승전 TOP5 확정, 생방송 문자투표 진행 중"
        }
    },
    {
        "template": "life_info",
        "title": "2026년 기초연금 신청방법, 수급자격, 금액 한눈에 정리",
        "data": {
            "topic": "기초연금", "max_amount": "334,810원",
            "age": "만 65세", "income_threshold": "소득하위 70%"
        }
    },
    {
        "template": "life_info",
        "title": "국민연금 조기수령 신청방법, 감액 기준, 유의사항 정리",
        "data": {
            "topic": "국민연금 조기수령", "max_amount": "약 30% 감액 (5년 조기)",
            "age": "최대 5년 먼저 수령", "income_threshold": "가입기간 10년 이상"
        }
    },
    {
        "template": "drama_info",
        "title": "멋진 신세계 드라마 시청률, 인기의 비결은?",
        "data": {
            "drama_name": "멋진 신세계", "channel": "SBS", "day": "금토",
            "episodes": "16", "genre": "SF/드라마",
            "cast": "박보검, 전지현",
            "plot": "근미래 기술 발전이 가져온 사회 변화와 인간 정체성에 대한 이야기",
            "related1": "신이랑 법률사무소", "related2": "오십프로"
        }
    },
]

# ── SEO Templates ──
TEMPLATES = {
    "drama_info": """# {title}

## {drama_name} 개요

2026년 방영 중인 {drama_name}은(는) {channel}에서 방영되는 {genre} 작품입니다.

### 기본 정보
- 방송사: {channel}
- 방송 요일: {day}
- 회차: {episodes}부작
- 출연진: {cast}
- 장르: {genre}

### 시놉시스
{plot}

### 함께 보면 좋은 드라마
- {related1}
- {related2}

※ 위 정보는 2026년 6월 기준입니다.
""",
    "drama_ratings": """# {title}

## {drama_name} 최신 시청률

{drama_name}이(가) {channel}에서 방영 중인 {genre} 장르로 화제를 모으고 있습니다.

매회 안정적인 시청률을 기록하며 동시간대 경쟁 프로그램과 선의의 경쟁을 펼치고 있습니다.

※ 시청률 데이터는 닐슨코리아 전국 가구 기준입니다.
""",
    "trot_vote": """# {title}

## 투표 방법

온라인 투표 (네이버TV 앱)와 문자투표로 참여 가능합니다.

### 순위 현황
{ranking}

### 투표 일정
생방송 중 실시간 투표가 진행됩니다.
""",
    "life_info": """# {title}

{topic}에 대한 2026년 기준 최신 정보를 정리해드립니다.

### 신청 자격
- {age}
- {income_threshold}

### 수령 금액
- 최대 {max_amount}

### 신청 방법
주민센터 방문 또는 복지로(online.bokjiro.go.kr) 온라인 신청

※ 정책 변경 시 업데이트될 수 있습니다.
""",
}

def main():
    out = os.path.expanduser("~/blog-content/articles")
    os.makedirs(out, exist_ok=True)
    count = 0
    for art in ARTICLES:
        template = TEMPLATES.get(art["template"], "")
        content = template
        for k, v in art["data"].items():
            content = content.replace("{" + k + "}", str(v))
        content = content.replace("{title}", art["title"])
        fname = art["title"].replace("?", "").replace("!", "").replace(" ", "_")[:60] + ".txt"
        with open(os.path.join(out, fname), "w", encoding="utf-8") as f:
            f.write(content)
        count += 1
        print(f"  ✅ {art['title']}")
    print(f"\n📝 {count} articles → {out}/")

if __name__ == "__main__":
    main()
