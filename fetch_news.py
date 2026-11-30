import json, re, html, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

MAX_ITEMS = 60
SUMMARY_LEN = 160  # শুধু ছোট সারাংশ, কপিরাইট নিরাপদ রাখতে
BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
MONTHS = ["জানুয়ারি","ফেব্রুয়ারি","মার্চ","এপ্রিল","মে","জুন","জুলাই","আগস্ট","সেপ্টেম্বর","অক্টোবর","নভেম্বর","ডিসেম্বর"]

def clean(t):
    t = re.sub(r"<[^>]+>", " ", html.unescape(t or ""))
    return re.sub(r"\s+", " ", t).strip()

def parse_date(t):
    try:
        d = parsedate_to_datetime(t)
    except Exception:
        try:
            d = datetime.fromisoformat((t or "").replace("Z", "+00:00"))
        except Exception:
            d = datetime.now(timezone.utc)
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d

def label(d):
    return f"{d.day}".translate(BN) + " " + MONTHS[d.month - 1]

def read_feed(feed):
    req = urllib.request.Request(feed["url"], headers={"User-Agent": "Mozilla/5.0 NewsBot"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
    out = []
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        g = {c.tag.split("}")[-1]: c for c in it}
        title = clean(g["title"].text) if "title" in g else ""
        link = ""
        if "link" in g:
            link = g["link"].text or g["link"].attrib.get("href", "")
        body = ""
        for k in ("description", "summary", "content"):
            if k in g:
                body = clean(g[k].text)[:SUMMARY_LEN]
                break
        dt = parse_date((g.get("pubDate") or g.get("published") or g.get("updated") or ET.Element("x")).text)
        if title and link:
            out.append({"t": title, "c": feed["category"], "b": body, "l": link.strip(),
                        "d": feed["name"] + " · " + label(dt), "_ts": dt.timestamp()})
    return out

def main():
    news = []
    for f in json.load(open("feeds.json", encoding="utf-8")):
        try:
            news += read_feed(f)
        except Exception as e:
            print("ব্যর্থ:", f["name"], e)
    seen, uniq = set(), []
    for n in sorted(news, key=lambda x: -x["_ts"]):
        if n["l"] not in seen:
            seen.add(n["l"]); uniq.append(n)
    uniq = uniq[:MAX_ITEMS]
    for n in uniq:
        n.pop("_ts")
    if uniq:  # সব ফিড ব্যর্থ হলে পুরোনো খবর মুছবে না
        json.dump(uniq, open("news.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(uniq), "টি খবর সংরক্ষিত")

main()
