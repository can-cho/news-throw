"""
뉴스 던지기 - 뉴스 수집 스크립트 (비상업 과제용)
실행: python news_fetch.py
결과: 같은 폴더에 news.json 생성 → index.html과 함께 올리기

- 제목·요약(짧게)·언론사·원문 링크만 저장합니다. 기사 전문은 저장하지 않습니다.
- 연합뉴스 RSS는 비상업적·개인적 용도로만 허용됩니다. 공개 배포 전 약관을 다시 확인하세요.
"""
import json, re, html, datetime, urllib.request
import xml.etree.ElementTree as ET

FEEDS = [
    # (언론사, 분류명, RSS 주소)  ※ 주소는 실행 전 브라우저에서 열려 XML이 나오는지 확인하세요.
    ("연합뉴스", "전체 뉴스", "https://www.yna.co.kr/rss/news.xml"),
    ("연합뉴스", "경제", "https://www.yna.co.kr/rss/economy.xml"),
    ("연합뉴스", "국제", "https://www.yna.co.kr/rss/international.xml"),
]
MAX_PER_FEED = 15
SUMMARY_LEN = 120

def strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "news-throw-student-project/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read()

def main():
    items, seen = [], set()
    for outlet, category, url in FEEDS:
        try:
            root = ET.fromstring(fetch(url))
        except Exception as e:
            print(f"[건너뜀] {outlet} {category}: {e}")
            continue
        count = 0
        for it in root.iter("item"):
            title = strip_html(it.findtext("title"))
            link = (it.findtext("link") or "").strip()
            desc = strip_html(it.findtext("description"))
            if not title or not link or link in seen:
                continue
            seen.add(link)
            summary = desc[:SUMMARY_LEN] + ("…" if len(desc) > SUMMARY_LEN else "")
            items.append({
                "id": f"n{len(items)}",
                "outlet": outlet,
                "category": category,
                "title": title,
                "summary": summary or "(요약 없음 · 원문에서 확인)",
                "url": link,
            })
            count += 1
            if count >= MAX_PER_FEED:
                break
        print(f"[완료] {outlet} {category}: {count}건")

    data = {
        "updated": datetime.datetime.now().isoformat(timespec="minutes"),
        "items": items,
    }
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"news.json 저장: 총 {len(items)}건")

if __name__ == "__main__":
    main()
