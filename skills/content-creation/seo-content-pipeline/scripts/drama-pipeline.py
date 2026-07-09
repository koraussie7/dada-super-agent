#!/usr/bin/env python3
"""
Drama Review Pipeline — generates SEO-optimized Korean drama review articles
for AdSense/AdPost monetization. Uses real 2026 June drama data.

Usage: python3 SKILL_DIR/scripts/drama-pipeline.py
Output: ~/blog-content/articles/ (one .txt per article, copy-paste ready)
"""
import os, re
from datetime import datetime

OUTPUT_DIR = os.path.expanduser("~/blog-content/articles")

# 2026년 6월 방영중 드라마 데이터
DRAMAS = [
    {
        "id": "chamgyoyuk", "title": "참교육", "platform": "넷플릭스",
        "genre": "학원 액션 사회고발", "cast": "김무열, 이정은, 이수경",
        "episodes": "8부작", "release": "2026.6.5~",
        "rating": "넷플릭스 글로벌 27개국 1위", "watch": "넷플릭스 독점",
        "desc": "네이버 웹툰 원작, 교사가 학교폭력과 교육계 부패를 파헤치는 통쾌한 사이다 드라마",
    },
    {
        "id": "newemployee", "title": "신입사원 강회장", "platform": "JTBC",
        "genre": "로맨틱 코미디 리마인드", "cast": "김범, 설인아, 김강민",
        "episodes": "16부작", "release": "2026.5.30~",
        "rating": "전국 시청률 3.7% (첫방)", "watch": "JTBC 토일 22:30",
        "desc": "대기업 회장이 사고 후 신입사원으로 다시 살게 되는 리마인드 라이프 로코",
    },
    {
        "id": "bravenewworld", "title": "멋진 신세계", "platform": "SBS",
        "genre": "SF 로맨스 드라마", "cast": "박보검, 전지현, 유재명",
        "episodes": "16부작", "release": "2026.5.15~",
        "rating": "SBS 금토극 역대급 화제", "watch": "SBS 금토 22:00",
        "desc": "근미래 기술 발전이 가져온 사회 변화와 인간 정체성에 대한 SF 드라마",
    },
    {
        "id": "kitchensoldier", "title": "취사병 전설이 되다", "platform": "MBC",
        "genre": "드라마 코미디 군대", "cast": "박지훈, 안보현, 채원",
        "episodes": "12부작", "release": "2026.5.8~",
        "rating": "TV-OTT 화제성 2위, SNS 1위", "watch": "MBC 금토 21:50",
        "desc": "군대 취사병으로 전설이 된 인물의 코믹하고 감동적인 실화",
    },
    {
        "id": "doctorsumboy", "title": "닥터 섬보이", "platform": "디즈니+",
        "genre": "메디컬 코미디 드라마", "cast": "이재욱, 김향기, 김유정",
        "episodes": "12부작", "release": "2026.4.24~",
        "rating": "디즈니+ 한국 오리지널 최고", "watch": "디즈니+ 독점",
        "desc": "시골 보건소에 발령난 천재 의사의 좌충우돌 메디컬 코미디",
    },
    {
        "id": "shinlawfirm", "title": "신이랑 법률사무소", "platform": "SBS",
        "genre": "법정 드라마 코미디", "cast": "유연석, 이하늬, 이동휘",
        "episodes": "16부작", "release": "2026.4.18~",
        "rating": "드라마 브랜드평판 1위", "watch": "SBS 금토 22:00",
        "desc": "4차원 변호사와 현실주의 검사의 화려한 법정 공방전",
    },
    {
        "id": "fiftypercent", "title": "오십프로", "platform": "MBC",
        "genre": "드라마 코미디 가족", "cast": "신하균, 오정세, 정려원",
        "episodes": "12부작", "release": "2026.5.9~",
        "rating": "MBC 주말극 시청률 1위", "watch": "MBC 토일 21:00",
        "desc": "인생의 50%를 살아온 중년들의 유쾌한 인생 리셋 스토리",
    },
    {
        "id": "kimbujang", "title": "김부장", "platform": "넷플릭스",
        "genre": "비즈니스 코미디 드라마", "cast": "이성민, 이유미, 정해인",
        "episodes": "12부작", "release": "2026.6.12~",
        "rating": "넷플릭스 한국 TOP10 진입", "watch": "넷플릭스 독점",
        "desc": "30년 차 부장이 스타트업에 합류하며 벌어지는 세대 차이 코미디",
    },
    {
        "id": "endlane", "title": "맨 끝줄 소년", "platform": "티빙",
        "genre": "스릴러 미스터리 드라마", "cast": "여진구, 조이현, 이준혁",
        "episodes": "10부작", "release": "2026.5.22~",
        "rating": "티빙 오리지널 역대 1위", "watch": "티빙 독점",
        "desc": "학교에서 맨 끝줄에 앉는 소년이 목격한 충격적인 진실",
    },
    {
        "id": "azurespring", "title": "아주르 스프링", "platform": "웨이브",
        "genre": "청춘 로맨스 드라마", "cast": "로운, 노윤서, 최우영",
        "episodes": "10부작", "release": "2026.6.5~",
        "rating": "2030 여성층 폭발적 반응", "watch": "웨이브 독점",
        "desc": "제주도 스프링 리조트 배경의 청춘 로맨스",
    },
]

def render_article(d):
    title = f"{d['title']} 줄거리, 출연진, 시청률, 몇부작? 총정리 ({d['release']})"
    body = f"""
<h2>{d['title']} 드라마 정보 총정리</h2>
<p>2026년 상반기 가장 뜨거운 화제를 모은 드라마 <b>{d['title']}</b>에 대해 자세히 알아보겠습니다.</p>

<h3>기본 정보</h3>
<p>방송사: {d['platform']}<br>
장르: {d['genre']}<br>
출연진: {d['cast']}<br>
회차: {d['episodes']}<br>
방송일: {d['release']}<br>
화제성: {d['rating']}</p>

<h3>줄거리</h3>
<p>{d['desc']}</p>

<h3>주요 출연진</h3>
<p>{d['title']}은(는) 연기력이 검증된 배우들의 조화가 돋보이는 작품입니다.</p>

<h3>시청률 및 화제성</h3>
<p>{d['rating']}이라는 성과를 기록 중입니다. SNS와 커뮤니티에서도 매회 실시간 토론이 이어지고 있습니다.</p>

<h3>시청 방법</h3>
<p>{d['watch']}에서 시청할 수 있습니다.</p>

<h3>총평</h3>
<p>{d['title']}은(는) 2026년 상반기를 대표하는 드라마 중 하나로 추천합니다.</p>
"""
    return title, body.strip()

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for d in DRAMAS:
        title, html = render_article(d)
        safe = re.sub(r'[^\w\s-]', '', title).strip().replace(' ', '_')[:60]
        content = f"""---
title: "{title}"
keyword: "{d['title']}"
category: 드라마
---\n
{html}
"""
        with open(os.path.join(OUTPUT_DIR, f"{safe}.txt"), "w", encoding="utf-8") as f:
            f.write(content)
        print(f"  ✅ {title[:40]}...")
    print(f"\n📝 {len(DRAMAS)}개 생성 완료 → {OUTPUT_DIR}/")

if __name__ == "__main__":
    main()
