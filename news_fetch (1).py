"""
뉴스 던지기 - 뉴스 수집 스크립트 v2 (비상업 과제용)
실행: python news_fetch.py  → news.json 생성 (index.html과 같은 저장소에 올리기)

- 제목·짧은 요약·언론사·발행 시각·사진 주소·원문 링크만 저장합니다. 기사 전문은 저장하지 않습니다.
- 사진은 원본 주소를 그대로 연결만 합니다(복사·저장 안 함).
- 각 언론사 RSS 이용 조건을 확인하고, 공개 배포 전에 다시 검토하세요.
"""
import json, re, html, datetime, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEEDS = [
    # (언론사, 분류명, RSS 주소)
    ("연합뉴스", "전체 뉴스", "https://www.yna.co.kr/rss/news.xml"),
    ("연합뉴스", "경제", "https://www.yna.co.kr/rss/economy.xml"),
    ("연합뉴스", "국제", "https://www.yna.co.kr/rss/international.xml"),
    # 아래는 주소를 제가 직접 확인하지 못했습니다. 실행 시 응답이 없으면 [건너뜀]으로 표시됩니다.
    ("동아일보", "전체 뉴스", "https://rss.donga.com/total.xml"),
    ("경향신문", "전체 뉴스", "https://www.khan.co.kr/rss/rssdata/total_news.xml"),
]
MAX_PER_FEED = 12
SUMMARY_LEN = 140

def strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "news-throw-student-project/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read()

def find_image(item):
    for child in item:
        tag = child.tag.split("}")[-1]
        if tag in ("content", "thumbnail") and child.get("url"):
            return child.get("url")
        if tag == "enclosure" and "image" in (child.get("type") or "") and child.get("url"):
            return child.get("url")
    return ""

def fmt_time(s):
    try:
        return parsedate_to_datetime(s).astimezone().strftime("%m/%d %H:%M")
    except Exception:
        return (s or "")[:16]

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
                "summary": summary or "요약이 없는 기사입니다. 원문 링크에서 확인하세요.",
                "published": fmt_time(it.findtext("pubDate")),
                "image": find_image(it),
                "url": link,
            })
            count += 1
            if count >= MAX_PER_FEED:
                break
        print(f"[완료] {outlet} {category}: {count}건")

    data = {"updated": datetime.datetime.now().isoformat(timespec="minutes"), "items": items}
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"news.json 저장: 총 {len(items)}건")

if __name__ == "__main__":
    main()
