"""
뉴스 던지기 - 뉴스 수집 스크립트 v4 (비상업 과제용)
실행: python news_fetch.py  -> news.json 생성 (index.html과 같은 저장소에 올리기)

- 제목, 짧은 요약(RSS 설명), 자세한 요약(기사 페이지의 og:description 메타 설명),
  사진 주소, 원문 링크, 발행 시각만 저장합니다. 기사 전문은 저장하지 않습니다.
- 여러 언론사 기사를 제목 단어 비교로 묶어 '같은 사건' group 번호를 붙입니다.
- 주소가 응답하지 않는 언론사는 [건너뜀]으로 표시하고 나머지로 계속합니다.
- 각 언론사 RSS 이용 조건을 확인한 뒤 공개 배포하세요.
"""
import json, re, html, datetime, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEEDS = [
    ("연합뉴스", "https://www.yna.co.kr/rss/news.xml"),
    ("경향신문", "https://www.khan.co.kr/rss/rssdata/total_news.xml"),
    ("동아일보", "https://rss.donga.com/total.xml"),
]
PER_FEED = 15
KST = datetime.timezone(datetime.timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (news-throw student project)"}


def fetch(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def clean(s, n):
    s = html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()
    s = re.sub(r"\s+", " ", s)
    return s if len(s) <= n else s[:n].rstrip() + "…"


def page_meta(url):
    """기사 페이지의 og:description(자세한 요약)과 og:image를 읽습니다. 본문은 읽지 않습니다."""
    try:
        raw = fetch(url, timeout=10).decode("utf-8", "ignore")[:200000]
    except Exception:
        return "", ""
    d = re.search(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)', raw)
    i = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', raw)
    return (html.unescape(d.group(1)) if d else ""), (html.unescape(i.group(1)) if i else "")


def rss_image(item):
    for el in item.iter():
        tag = el.tag.split("}")[-1]
        if tag in ("content", "thumbnail") and el.get("url"):
            return el.get("url")
        if tag == "enclosure" and "image" in (el.get("type") or "") and el.get("url"):
            return el.get("url")
    return ""


def words(title):
    return set(w for w in re.findall(r"[가-힣A-Za-z0-9]+", title) if len(w) >= 2)


def group_articles(arts):
    """제목 단어가 많이 겹치고 언론사가 다르면 같은 사건으로 묶습니다."""
    gid = 0
    for a in arts:
        a["group"] = 0
    for a in arts:
        if a["group"]:
            continue
        gid += 1
        a["group"] = gid
        wa = words(a["title"])
        for b in arts:
            if b["group"] or b["outlet"] == a["outlet"]:
                continue
            wb = words(b["title"])
            common = len(wa & wb)
            if wa and wb and (common >= 2 or common / len(wa | wb) >= 0.2):
                b["group"] = gid
    # 한 사건에 한 언론사만 있으면 묶음이 아니므로 0으로 되돌림
    count = {}
    for a in arts:
        count.setdefault(a["group"], set()).add(a["outlet"])
    for a in arts:
        if len(count[a["group"]]) < 2:
            a["group"] = 0
    return arts


def main():
    arts = []
    for outlet, url in FEEDS:
        try:
            root = ET.fromstring(fetch(url))
        except Exception as e:
            print(f"[건너뜀] {outlet}: {type(e).__name__} {e}")
            continue
        items = list(root.iter("item"))[:PER_FEED]
        print(f"[완료] {outlet}: {len(items)}건")
        for it in items:
            title = clean(it.findtext("title"), 200)
            link = (it.findtext("link") or "").strip()
            desc = clean(it.findtext("description"), 300)
            try:
                when = parsedate_to_datetime(it.findtext("pubDate") or "").astimezone(KST).strftime("%m/%d %H:%M")
            except Exception:
                when = ""
            long_desc, og_img = page_meta(link) if link else ("", "")
            arts.append({
                "outlet": outlet,
                "title": title,
                "url": link,
                "summary": clean(desc, 120),
                # 기사 페이지 설명이 RSS 설명보다 길 때만 쓰고, 아니면 RSS 설명(최대 300자)을 씀
                "summary_long": clean(long_desc, 400) if len(long_desc) > len(desc) + 20 else clean(desc, 300),
                "image": rss_image(it) or og_img,
                "published": when,
            })

    if not arts:
        print("[실패] 가져온 기사가 없어 news.json을 바꾸지 않았습니다.")
        raise SystemExit(1)

    arts = group_articles(arts)
    now = datetime.datetime.now(KST).strftime("%Y-%m-%d %H:%M")
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump({"updated": now, "articles": arts}, f, ensure_ascii=False, indent=1)
    print(f"[저장] news.json 기사 {len(arts)}건, 업데이트 {now}")


if __name__ == "__main__":
    main()
