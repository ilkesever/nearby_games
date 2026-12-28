"""Weekly store and usage report for the Nearby Games apps.

  report.py setup            once, with an Admin key: ask Apple to generate reports
  report.py fetch OUT.json   collect the last complete week (Sales and Reports key)
  report.py send IN.json COMMENT.txt [--preview OUT.html]

`fetch` also reads Google Analytics if GA_ACCESS_TOKEN is set (read-only scope).
Without it, or if Google fails, the report goes out with the store data alone.

The repo is public, so its Actions logs are too: never print metrics, addresses,
keys or API response bodies here.
"""
import csv
import datetime as dt
import gzip
import html
import io
import json
import os
import smtplib
import sys
import time
from email.message import EmailMessage

import jwt
import requests

API = "https://api.appstoreconnect.apple.com/v1"
APPS = {
    "Satranç": ("6760141389", "com.nearbygames.chess"),
    "Tavla": ("6761711382", "com.nearbygames.backgammon"),
    "Dama": ("6762150288", "com.nearbygames.checkers"),
}
# metric: (report name, value column, column to filter on, accepted values)
METRICS = {
    "impressions": ("App Store Discovery and Engagement Standard", "Counts", "Event", {"impression"}),
    "page_views": ("App Store Discovery and Engagement Standard", "Counts", "Event", {"page view"}),
    "first_downloads": ("App Downloads Standard", "Counts", "Download Type", {"first-time download"}),
    "redownloads": ("App Downloads Standard", "Counts", "Download Type", {"redownload"}),
    "installs": ("App Store Installation and Deletion Standard", "Counts", "Event", {"install"}),
    "deletions": ("App Store Installation and Deletion Standard", "Counts", "Event", {"delete"}),
    "sessions": ("App Sessions Standard", "Sessions", None, None),
    "session_seconds": ("App Sessions Standard", "Total Session Duration", None, None),
    "session_devices": ("App Sessions Standard", "Unique Devices", None, None),
    "crashes": ("App Crashes", "Crashes", None, None),
}
LABELS = {
    "first_downloads": "İlk indirme",
    "redownloads": "Yeniden indirme",
    "impressions": "Mağazada görüntülenme",
    "page_views": "Ürün sayfası ziyareti",
    "installs": "Yükleme *",
    "deletions": "Silme *",
    "sessions": "Oturum *",
    "session_devices": "Oturum açan cihaz (yaklaşık) *",
    "avg_session_minutes": "Ortalama oturum (dk) *",
    "crashes": "Çökme *",
}

GA_API = "https://analyticsdata.googleapis.com/v1beta/properties/527282935:batchRunReports"
STREAMS = {
    "13763691853": ("Satranç", "ios"), "13763459826": ("Satranç", "android"),
    "16636276862": ("Tavla", "ios"), "16636187351": ("Tavla", "android"),
    "16636198019": ("Dama", "ios"), "16636220036": ("Dama", "android"),
}
# The parameters of our own events; see Usage in packages/game_framework.
# name: (event or None for all, dimensions, metrics)
USAGE_QUERIES = {
    "people": (None, [], ["activeUsers", "newUsers", "sessions", "userEngagementDuration"]),
    "events": (None, ["eventName"], ["eventCount", "totalUsers"]),
    "started": ("game_start", ["mode"], ["eventCount", "totalUsers"]),
    "number": ("game_start", ["number"], ["eventCount"]),
    "ended": ("game_end", ["mode", "finished"], ["eventCount", "seconds"]),
    "searches": ("nearby_search", ["role", "connected"], ["eventCount", "seconds", "found"]),
    "failures": ("nearby_failed", ["step"], ["eventCount"]),
}
OWN_PARAMETERS = {"mode", "number", "finished", "seconds", "role", "connected", "found", "step"}
USAGE_LABELS = {
    "active_users": "Aktif oyuncu",
    "new_users": "Yeni oyuncu",
    "minutes_per_user": "Oyuncu başına süre (dk)",
    "local_games": "Aynı telefonda oyun",
    "nearby_games": "Yakındaki oyuncuyla oyun",
    "finished_percent": "Biten oyun (%)",
    "searches": "Rakip araması",
    "connected_percent": "Rakip bulan arama (%)",
    "connections_lost": "Kopan bağlantı",
}


class ReportError(Exception):
    pass


def request(method, url, **kwargs):
    """HTTP with retries. Errors carry only the status, never the URL or body."""
    for attempt in range(4):
        try:
            res = requests.request(method, url, timeout=60, **kwargs)
        except requests.RequestException as e:
            status = type(e).__name__
        else:
            if res.status_code != 429 and res.status_code < 500:
                return res
            status = f"HTTP {res.status_code}"
        if attempt < 3:
            time.sleep(2 ** (attempt + 1))
    raise ReportError(f"request failed: {status}")


def asc(method, url, **kwargs):
    now = int(time.time())
    token = jwt.encode(
        {"iss": os.environ["ASC_ISSUER_ID"].strip(), "iat": now, "exp": now + 600,
         "aud": "appstoreconnect-v1"},
        os.environ["ASC_PRIVATE_KEY"], algorithm="ES256",
        headers={"kid": os.environ["ASC_KEY_ID"].strip()})
    if not url.startswith("https://"):
        url = API + url
    res = request(method, url, headers={"Authorization": f"Bearer {token}"}, **kwargs)
    if res.status_code >= 400:
        raise ReportError(f"App Store Connect returned HTTP {res.status_code}")
    return res.json()


def asc_list(path, **params):
    url, items = path, []
    while url:
        page = asc("GET", url, params=params)
        items += page["data"]
        url, params = page.get("links", {}).get("next"), {}
    return items


def report_requests(app_id):
    return asc_list(f"/apps/{app_id}/analyticsReportRequests", limit=50)


def setup():
    for name, (app_id, _) in APPS.items():
        active = {r["attributes"]["accessType"] for r in report_requests(app_id)
                  if not r["attributes"].get("stoppedDueToInactivity")}
        for access in ("ONGOING", "ONE_TIME_SNAPSHOT"):
            if access in active:
                print(f"{name}: {access} already exists")
                continue
            asc("POST", "/analyticsReportRequests", json={"data": {
                "type": "analyticsReportRequests",
                "attributes": {"accessType": access},
                "relationships": {"app": {"data": {"type": "apps", "id": app_id}}}}})
            print(f"{name}: {access} created")


def parse_segment(raw):
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    text = raw.decode("utf-8-sig")
    delimiter = "\t" if "\t" in text.split("\n", 1)[0] else ","
    return list(csv.DictReader(io.StringIO(text), delimiter=delimiter))


def rows_by_week(report_ids, weeks):
    """Newest instance wins for each week; Apple says never to merge instances."""
    instances = []
    for rid in report_ids:
        instances += asc_list(f"/analyticsReports/{rid}/instances",
                              **{"filter[granularity]": "WEEKLY", "limit": 200})
    instances.sort(key=lambda i: i["attributes"]["processingDate"], reverse=True)
    found = {}
    for inst in instances:
        if all(w in found for w in weeks):
            break
        fresh = {}
        for seg in asc_list(f"/analyticsReportInstances/{inst['id']}/segments"):
            res = request("GET", seg["attributes"]["url"])  # presigned, no auth
            if res.status_code != 200:
                raise ReportError(f"segment download returned HTTP {res.status_code}")
            for row in parse_segment(res.content):
                fresh.setdefault(row["Date"], []).append(row)
        for week, rows in fresh.items():
            found.setdefault(week, rows)
    return found


def summarize(rows_by_report, week):
    out = {}
    for metric, (report, column, filter_column, accepted) in METRICS.items():
        rows = rows_by_report.get(report, {}).get(week)
        out[metric] = None if rows is None else sum(
            int(float(r[column] or 0)) for r in rows
            if filter_column is None or r[filter_column].strip().lower() in accepted)
    seconds = out.pop("session_seconds")
    out["avg_session_minutes"] = (
        round(seconds / out["sessions"] / 60, 1) if seconds and out["sessions"] else None)
    return out


def ga_name(field):
    return f"customEvent:{field}" if field in OWN_PARAMETERS else field


def usage_rows(weeks):
    """{query: [(week, app, platform, {field: value})]}"""
    headers = {"Authorization": f"Bearer {os.environ['GA_ACCESS_TOKEN'].strip()}"}
    ranges = [{"name": f"week{i}", "startDate": w,
               "endDate": (dt.date.fromisoformat(w) + dt.timedelta(days=6)).isoformat()}
              for i, w in enumerate(weeks)]
    names, queries = list(USAGE_QUERIES), []
    for event, dims, metrics in USAGE_QUERIES.values():
        query = {"dateRanges": ranges, "limit": "100000",
                 "dimensions": [{"name": "streamId"}] + [{"name": ga_name(d)} for d in dims],
                 "metrics": [{"name": ga_name(m)} for m in metrics]}
        if event:
            query["dimensionFilter"] = {"filter": {
                "fieldName": "eventName", "stringFilter": {"value": event}}}
        queries.append(query)
    reports = []
    for i in range(0, len(queries), 5):  # Google takes five at a time
        res = request("POST", GA_API, headers=headers, json={"requests": queries[i:i + 5]})
        if res.status_code != 200:
            raise ReportError(f"Google Analytics returned HTTP {res.status_code}")
        reports += res.json()["reports"]
    out = {}
    for name, report in zip(names, reports, strict=True):
        _, dims, metrics = USAGE_QUERIES[name]
        out[name] = []
        for row in report.get("rows", []):
            # Google adds the date range as the last dimension.
            stream, *values, week = [v["value"] for v in row["dimensionValues"]]
            if stream not in STREAMS:
                continue
            fields = dict(zip(dims, values, strict=True))
            fields |= {m: float(v["value"]) for m, v in zip(metrics, row["metricValues"], strict=True)}
            out[name].append((weeks[int(week.removeprefix("week"))], *STREAMS[stream], fields))
    return out


def percent(part, whole):
    return round(100 * part / whole) if whole else None


def average(total, count, scale=1):
    return round(total / count / scale, 1) if count else None


def summarize_usage(rows, app, platform, week):
    """None if nothing at all arrived: not the same as a week without games."""
    def pick(query, field, **where):
        return sum(f[field] for w, a, p, f in rows[query] if (w, a, p) == (week, app, platform)
                   and all(f[k] == v for k, v in where.items()))

    def count(query, **where):
        return int(pick(query, "eventCount", **where))

    if not count("events"):
        return None
    active = int(pick("people", "activeUsers"))
    out = {
        "active_users": active,
        "new_users": int(pick("people", "newUsers")),
        "sessions": int(pick("people", "sessions")),
        "minutes_per_user": average(pick("people", "userEngagementDuration"), active, 60),
        # Each phone counts its games, so number 1, 2 and 5 show who keeps playing.
        "phones_reaching_game": {n: count("number", number=n) for n in ("1", "2", "5")},
        "searches": count("searches"),
        "connected_percent": percent(count("searches", connected="1"), count("searches")),
        "connections_lost": count("events", eventName="nearby_lost"),
        "bluetooth_unavailable": count("events", eventName="nearby_unavailable"),
        "failed_to_start_search": count("failures", step="start"),
        "failed_to_connect": count("failures", step="connect"),
        "rating_requested": count("events", eventName="rate_asked"),
        "rating_link_tapped": count("events", eventName="rate_link"),
        "instagram_invite_shown": count("events", eventName="invite_shown"),
        "instagram_invite_opened": count("events", eventName="invite_opened"),
        "instagram_link_tapped": count("events", eventName="follow_link"),
    }
    out["finished_percent"] = percent(count("ended", finished="1"), count("ended"))
    for mode in ("local", "nearby"):
        ended = count("ended", mode=mode)
        out[f"{mode}_games"] = count("started", mode=mode)
        out[f"{mode}_players"] = int(pick("started", "totalUsers", mode=mode))
        out[f"{mode}_finished_percent"] = percent(count("ended", mode=mode, finished="1"), ended)
        for name, finished in (("finished", "1"), ("abandoned", "0")):
            out[f"{mode}_{name}_minutes"] = average(
                pick("ended", "seconds", mode=mode, finished=finished),
                count("ended", mode=mode, finished=finished), 60)
    for role in ("host", "guest"):
        found = count("searches", role=role, connected="1")
        missed = count("searches", role=role, connected="0")
        out[f"{role}_searches"] = found + missed
        out[f"{role}_connected_percent"] = percent(found, found + missed)
        out[f"{role}_seconds_until_giving_up"] = average(
            pick("searches", "seconds", role=role, connected="0"), missed)
    out["guest_phones_found_per_search"] = average(
        pick("searches", "found", role="guest"), out["guest_searches"])
    return out


def add_usage(data, weeks):
    data["usage_available"] = False
    if not os.environ.get("GA_ACCESS_TOKEN"):
        print("::warning::no access to Google Analytics; store data only")
        return
    try:
        rows = usage_rows(weeks)
        usage = {app: {platform: [{"week": w, "data": summarize_usage(rows, app, platform, w)}
                                  for w in weeks] for platform in ("ios", "android")}
                 for app in APPS}
    except (ReportError, KeyError, ValueError) as e:
        reason = e if isinstance(e, ReportError) else type(e).__name__
        print(f"::warning::usage data failed: {reason}")
        return
    for app, by_platform in usage.items():
        data["apps"][app]["usage_by_week_newest_first"] = by_platform
    data["usage_available"] = True
    print("Usage data read")


def target_week(today):
    """Monday of the newest week Apple has finished (published the Friday after)."""
    monday = today - dt.timedelta(days=today.weekday())
    return monday - dt.timedelta(weeks=1 if today.weekday() >= 5 else 2)


def play_status(package):
    try:
        code = request("GET", "https://play.google.com/store/apps/details",
                       params={"id": package}).status_code
    except ReportError:
        return "unknown"
    return {200: "published", 404: "not_published"}.get(code, "unknown")


def fetch(out_path):
    week = target_week(dt.datetime.now(dt.timezone.utc).date())
    weeks = [(week - dt.timedelta(weeks=n)).isoformat() for n in range(4)]
    wanted = {m[0] for m in METRICS.values()}
    data = {"week_start": weeks[0], "week_end": (week + dt.timedelta(days=6)).isoformat(),
            "apps": {}}
    for name, (app_id, package) in APPS.items():
        reqs = report_requests(app_id)
        if not any(r["attributes"]["accessType"] == "ONGOING"
                   and not r["attributes"].get("stoppedDueToInactivity") for r in reqs):
            raise ReportError("no active ONGOING report request; run setup with an Admin key")
        ids = {}
        for r in reqs:
            for rep in asc_list(f"/analyticsReportRequests/{r['id']}/reports", limit=200):
                if rep["attributes"]["name"] in wanted:
                    ids.setdefault(rep["attributes"]["name"], []).append(rep["id"])
        rows = {report: rows_by_week(rids, weeks) for report, rids in ids.items()}
        data["apps"][name] = {
            "ios_by_week_newest_first": [{"week": w, **summarize(rows, w)} for w in weeks],
            "android": play_status(package),
        }
        print(f"{name}: {len(ids)}/{len(wanted)} report types available")
    add_usage(data, weeks)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def number(value):
    if value is None:
        return "veri yok"
    text = f"{value:,}"
    return text.translate(str.maketrans(",.", ".,"))


def change(now, before):
    if now is None or before is None:
        return ""
    diff = round(now - before, 1)
    return "=" if diff == 0 else ("+" if diff > 0 else "−") + number(abs(diff))


ANDROID = {
    "not_published": "Henüz Google Play'de yayında değil.",
    "published": "Yayında! Mağaza verisi henüz bu rapora bağlanmadı.",
    "unknown": "Google Play durumu bu hafta kontrol edilemedi.",
}


CELL = 'style="padding:6px 10px;border-bottom:1px solid #ddd;text-align:{}"'
LEFT, RIGHT = CELL.format("left"), CELL.format("right")
NOTE = 'style="color:#666;font-size:13px"'


def table(columns, labels):
    """columns: {heading: (this week, the week before)}, each a dict or None"""
    head = "".join(f"<th {RIGHT}>{html.escape(name)}</th>" for name in columns)
    body = ""
    for key, label in labels.items():
        cells = ""
        for now, before in columns.values():
            now, before = (now or {}).get(key), (before or {}).get(key)
            cells += (f"<td {RIGHT}>{number(now)}<br>"
                      f'<small style="color:#666">{change(now, before)}</small></td>')
        body += f"<tr><td {LEFT}>{html.escape(label)}</td>{cells}</tr>"
    return (f'<table style="border-collapse:collapse;width:100%">'
            f"<tr><th {LEFT}></th>{head}</tr>{body}</table>")


def split_comment(text, apps):
    """Claude starts each app with its name on a line of its own; {None: general part}."""
    parts, current = {None: []}, None
    for line in text.strip().splitlines():
        name = line.strip().strip("#*: ")
        if name in apps:
            current = name
            parts.setdefault(name, [])
        else:
            parts[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in parts.items()}


def paragraphs(text):
    out = ""
    for part in text.split("\n\n"):
        part = html.escape(part.strip())
        if part.startswith("Öneri:"):
            out += ('<p style="background:#f6f1ea;border-radius:8px;padding:10px 14px">'
                    f"<b>Öneri:</b>{part.removeprefix('Öneri:')}</p>")
        elif part:
            out += f"<p>{part}</p>"
    return out


def usage_table(app):
    columns = {}
    for platform, title in (("ios", "iPhone"), ("android", "Android")):
        now, before = (w["data"] for w in app["usage_by_week_newest_first"][platform][:2])
        if now or before:
            columns[title] = (now, before)
    if not columns:
        return f"<p {NOTE}>Bu hafta kullanım verisi gelmedi.</p>"
    return table(columns, USAGE_LABELS)


def render(data, comment):
    apps = data["apps"]
    parts = split_comment(comment, apps)
    if not comment.strip():
        parts[None] = "AI yorumu bu hafta oluşturulamadı; sayılar aşağıda."
    sections = ""
    for name, app in apps.items():
        text = paragraphs(parts.get(name, ""))
        usage = usage_table(app) if data.get("usage_available") else ""
        if text or usage:
            sections += f"<h3>{html.escape(name)}</h3>{text}{usage}"
    if data.get("usage_available"):
        sections += (f"<p {NOTE}>Kullanım sayıları yalnızca kullanım verisine izin verenleri ve bu "
                     "özelliği içeren sürümleri kapsar. Senin denemelerin de içindedir.</p>")
    else:
        sections += f"<p {NOTE}>Kullanım verisi bu hafta okunamadı.</p>"
    store = table({n: a["ios_by_week_newest_first"][:2] for n, a in apps.items()}, LABELS)
    android = "".join(f"<li>{html.escape(n)}: {html.escape(ANDROID[a['android']])}</li>"
                      for n, a in apps.items())
    return f"""<!DOCTYPE html><html lang="tr"><meta charset="utf-8">
<body style="font-family:sans-serif;line-height:1.5;max-width:640px;margin:auto;padding:16px">
<h2>Nearby Games haftalık rapor</h2>
<p style="color:#666">{data['week_start']} – {data['week_end']}</p>
{paragraphs(parts[None])}
{sections}
<h3>App Store</h3>
{store}
<p {NOTE}>Küçük sayılar önceki haftaya göre farktır.
* Yalnızca veri paylaşımına izin veren kullanıcılar.
"Veri yok" sıfır demek değildir; Apple küçük sayıları gizleyebilir.</p>
<h3>Google Play</h3><ul>{android}</ul></body></html>"""


def send(data_path, comment_path, preview=None):
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    comment = ""
    if os.path.exists(comment_path):
        with open(comment_path, encoding="utf-8") as f:
            comment = f.read()
    page = render(data, comment)
    if preview:
        with open(preview, "w", encoding="utf-8") as f:
            f.write(page)
        return
    address = os.environ["GMAIL_ADDRESS"].strip()
    msg = EmailMessage()
    msg["Subject"] = f"Nearby Games haftalık rapor: {data['week_start']} – {data['week_end']}"
    msg["From"] = msg["To"] = address
    msg.set_content(comment.strip() or "Rapor HTML bölümünde.")
    msg.add_alternative(page, subtype="html")
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as smtp:
            smtp.login(address, os.environ["GMAIL_APP_PASSWORD"].replace(" ", "").strip())
            smtp.send_message(msg)
    except smtplib.SMTPException as e:
        raise ReportError(f"email failed: {type(e).__name__}") from None
    print("Report sent")


def main(args):
    if args == ["setup"]:
        setup()
    elif len(args) == 2 and args[0] == "fetch":
        fetch(args[1])
    elif len(args) == 3 and args[0] == "send":
        send(args[1], args[2])
    elif len(args) == 5 and args[0] == "send" and args[3] == "--preview":
        send(args[1], args[2], args[4])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except ReportError as e:
        sys.exit(f"error: {e}")
