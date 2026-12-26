"""Weekly store report for the Nearby Games apps.

  report.py setup            once, with an Admin key: ask Apple to generate reports
  report.py fetch OUT.json   collect the last complete week (Sales and Reports key)
  report.py send IN.json COMMENT.txt [--preview OUT.html]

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
    "published": "Yayında! Yükleme verisi henüz bu rapora bağlanmadı.",
    "unknown": "Google Play durumu bu hafta kontrol edilemedi.",
}


def render(data, comment):
    esc = html.escape
    cell = 'style="padding:6px 10px;border-bottom:1px solid #ddd;text-align:{}"'
    left, right = cell.format("left"), cell.format("right")
    apps = data["apps"]
    head = "".join(f"<th {right}>{esc(n)}</th>" for n in apps)
    body = ""
    for key, label in LABELS.items():
        cells = ""
        for app in apps.values():
            now, before = (app["ios_by_week_newest_first"][i][key] for i in (0, 1))
            cells += (f"<td {right}>{number(now)}<br>"
                      f'<small style="color:#666">{change(now, before)}</small></td>')
        body += f"<tr><td {left}>{esc(label)}</td>{cells}</tr>"
    text = comment.strip() or "AI yorumu bu hafta oluşturulamadı; sayılar aşağıda."
    paragraphs = "".join(f"<p>{esc(p.strip())}</p>" for p in text.split("\n\n") if p.strip())
    android = "".join(f"<li>{esc(n)}: {esc(ANDROID[a['android']])}</li>" for n, a in apps.items())
    return f"""<!DOCTYPE html><html lang="tr"><meta charset="utf-8">
<body style="font-family:sans-serif;line-height:1.5;max-width:640px;margin:auto;padding:16px">
<h2>Nearby Games haftalık rapor</h2>
<p style="color:#666">{data['week_start']} – {data['week_end']}</p>
{paragraphs}
<h3>iOS</h3>
<table style="border-collapse:collapse;width:100%"><tr><th {left}></th>{head}</tr>{body}</table>
<p style="color:#666;font-size:13px">Küçük sayılar önceki haftaya göre farktır.
* Yalnızca veri paylaşımına izin veren kullanıcılar.
"Veri yok" sıfır demek değildir; Apple küçük sayıları gizleyebilir.</p>
<h3>Android</h3><ul>{android}</ul></body></html>"""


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
