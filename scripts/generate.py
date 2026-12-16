#!/usr/bin/env python3
"""祝日JSONを生成して holidays/ に書き出す（BellHabitが読む配信データ）。

- 日本(JP)：祝日法のルールで計算（振替休日・国民の休日・2019〜2021年の特例を含む）
- その他の国：Nager.Date 公開API（無料・キー不要）
- overrides/<国コード>.json で手動の追加・削除ができる（法改正や臨時の祝日用）

    python3 scripts/generate.py            # 今年-0 .. +3年
    python3 scripts/generate.py JP US      # 指定国のみ
"""
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.request

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "holidays")
OVR = os.path.join(ROOT, "overrides")
API = "https://date.nager.at/api/v3"
SCHEMA = 1


def get(url, retries=4):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                if r.status == 204:
                    return None
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code in (404, 204):
                return None
            time.sleep(2 * (i + 1))
        except Exception:
            time.sleep(2 * (i + 1))
    raise RuntimeError("fetch failed: " + url)


# ---------------------------------------------------------------- 日本の祝日
def nth_monday(y, m, n):
    d = dt.date(y, m, 1)
    d += dt.timedelta(days=(0 - d.weekday()) % 7)
    return d + dt.timedelta(days=7 * (n - 1))


def vernal(y):
    return math.floor(20.8431 + 0.242194 * (y - 1980) - math.floor((y - 1980) / 4))


def autumnal(y):
    return math.floor(23.2488 + 0.242194 * (y - 1980) - math.floor((y - 1980) / 4))


def japan(year):
    base = {}

    def add(d, ja, en):
        base[d] = (ja, en)

    add(dt.date(year, 1, 1), "元日", "New Year's Day")
    add(nth_monday(year, 1, 2), "成人の日", "Coming of Age Day")
    add(dt.date(year, 2, 11), "建国記念の日", "National Foundation Day")
    if year >= 2020:
        add(dt.date(year, 2, 23), "天皇誕生日", "The Emperor's Birthday")
    elif year <= 2018:
        add(dt.date(year, 12, 23), "天皇誕生日", "The Emperor's Birthday")
    add(dt.date(year, 3, vernal(year)), "春分の日", "Vernal Equinox Day")
    if year >= 2007:
        add(dt.date(year, 4, 29), "昭和の日", "Showa Day")
        add(dt.date(year, 5, 4), "みどりの日", "Greenery Day")
    else:
        add(dt.date(year, 4, 29), "みどりの日", "Greenery Day")
    add(dt.date(year, 5, 3), "憲法記念日", "Constitution Memorial Day")
    add(dt.date(year, 5, 5), "こどもの日", "Children's Day")
    if year == 2020:
        add(dt.date(2020, 7, 23), "海の日", "Marine Day")
    elif year == 2021:
        add(dt.date(2021, 7, 22), "海の日", "Marine Day")
    else:
        add(nth_monday(year, 7, 3) if year >= 2003 else dt.date(year, 7, 20), "海の日", "Marine Day")
    if year == 2020:
        add(dt.date(2020, 8, 10), "山の日", "Mountain Day")
    elif year == 2021:
        add(dt.date(2021, 8, 8), "山の日", "Mountain Day")
    elif year >= 2016:
        add(dt.date(year, 8, 11), "山の日", "Mountain Day")
    add(nth_monday(year, 9, 3) if year >= 2003 else dt.date(year, 9, 15), "敬老の日", "Respect for the Aged Day")
    add(dt.date(year, 9, autumnal(year)), "秋分の日", "Autumnal Equinox Day")
    if year == 2020:
        add(dt.date(2020, 7, 24), "スポーツの日", "Sports Day")
    elif year == 2021:
        add(dt.date(2021, 7, 23), "スポーツの日", "Sports Day")
    elif year >= 2020:
        add(nth_monday(year, 10, 2), "スポーツの日", "Sports Day")
    else:
        add(nth_monday(year, 10, 2), "体育の日", "Health and Sports Day")
    add(dt.date(year, 11, 3), "文化の日", "Culture Day")
    add(dt.date(year, 11, 23), "勤労感謝の日", "Labour Thanksgiving Day")
    if year == 2019:
        add(dt.date(2019, 5, 1), "即位の日", "Enthronement Day")
        add(dt.date(2019, 10, 22), "即位礼正殿の儀", "Enthronement Ceremony Day")
    res = dict(base)
    for d in list(base):  # 国民の休日
        mid = d + dt.timedelta(days=1)
        if d + dt.timedelta(days=2) in base and mid not in base and mid.year == year:
            res[mid] = ("国民の休日", "Citizens' Holiday")
    for d in sorted(base):  # 振替休日
        if d.weekday() == 6:
            n = d + dt.timedelta(days=1)
            while n in res:
                n += dt.timedelta(days=1)
            if n.year == year:
                res[n] = ("振替休日", "Substitute Holiday")
    return [{"date": d.isoformat(), "localName": v[0], "name": v[1]} for d, v in sorted(res.items())]


# ---------------------------------------------------------------- 生成
def apply_overrides(code, items):
    path = os.path.join(OVR, code + ".json")
    if not os.path.exists(path):
        return items
    o = json.load(open(path, encoding="utf-8"))
    remove = set(o.get("remove", []))
    items = [h for h in items if h["date"] not in remove]
    have = {h["date"] for h in items}
    for h in o.get("add", []):
        if h["date"] not in have:
            items.append({"date": h["date"], "localName": h.get("localName", h.get("name", "")),
                          "name": h.get("name", h.get("localName", ""))})
    return sorted(items, key=lambda h: h["date"])


def main():
    only = set(a.upper() for a in sys.argv[1:])
    this = dt.date.today().year
    years = list(range(this, this + 4))
    os.makedirs(OUT, exist_ok=True)
    countries = get(API + "/AvailableCountries")
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta = []
    for c in countries:
        code, name = c["countryCode"], c["name"]
        if only and code not in only:
            meta.append(None)
            continue
        if code == "JP":
            items = [h for y in years for h in japan(y)]
        else:
            items = []
            for y in years:
                data = get(f"{API}/PublicHolidays/{y}/{code}") or []
                for h in data:
                    if h.get("global", True):
                        items.append({"date": h["date"], "localName": h.get("localName", ""), "name": h.get("name", "")})
            time.sleep(0.15)
        seen, uniq = set(), []
        for h in sorted(items, key=lambda h: h["date"]):
            if h["date"] not in seen:
                seen.add(h["date"])
                uniq.append(h)
        uniq = apply_overrides(code, uniq)
        if not uniq:
            continue
        # 内容が変わらない時は generatedAt を更新しない（無駄なコミットを防ぐ）
        path = os.path.join(OUT, code + ".json")
        gen = now
        if os.path.exists(path):
            old = json.load(open(path, encoding="utf-8"))
            if old.get("holidays") == uniq and old.get("years") == years:
                gen = old.get("generatedAt", now)
        doc = {"schemaVersion": SCHEMA, "countryCode": code, "countryName": name, "generatedAt": gen,
               "years": years, "holidays": uniq}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
        print(code, len(uniq))
    # index は holidays/ にあるファイルから組み直す
    files = sorted(f for f in os.listdir(OUT) if f.endswith(".json") and f != "index.json")
    entries = []
    for f in files:
        d = json.load(open(os.path.join(OUT, f), encoding="utf-8"))
        entries.append({"code": d["countryCode"], "name": d["countryName"], "file": f, "count": len(d["holidays"])})
    prev = os.path.join(OUT, "index.json")
    gen = now
    if os.path.exists(prev):
        old = json.load(open(prev, encoding="utf-8"))
        if old.get("countries") == entries and old.get("years") == years:
            gen = old.get("generatedAt", now)
    with open(prev, "w", encoding="utf-8") as f:
        json.dump({"schemaVersion": SCHEMA, "generatedAt": gen, "years": years,
                   "countryCount": len(entries), "countries": entries}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
