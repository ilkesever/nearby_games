"""Emails about the Instagram account, to the address the reports go to.

    mail.py failed "SUBJECT"
    mail.py week WEEK_FILE RENDERED_DIR
"""
import html
import json
import os
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path

SITE = f"{os.environ.get('GITHUB_SERVER_URL')}/{os.environ.get('GITHUB_REPOSITORY')}"


def failed(subject):
    mail = EmailMessage()
    mail["Subject"] = subject
    mail.set_content(f"Ayrıntılar: {SITE}/actions/runs/{os.environ.get('GITHUB_RUN_ID')}")
    return mail


def week(source, rendered):
    name, mail = Path(source).stem, EmailMessage()
    link = f"{SITE}/blob/social/content/{name}.json"
    note = ("Yeni haftanın Instagram içeriği hazır. Bir şey yapmana gerek yok, sırası gelince her gün kendisi yayınlanır. "
            "Beğenmediğin metni aşağıdaki dosyadan düzeltebilirsin. Dosyayı silersen ajan yeni bir hafta hazırlar.")
    mail["Subject"] = f"Yeni Instagram haftası hazır: {name}"
    mail.set_content(f"{note}\n{link}")
    body, files = [f"<p>{note}</p><p><a href='{link}'>{name}.json</a></p>"], []
    for day in json.loads((Path(rendered) / "posts.json").read_text()):
        shown = [i for i in day["images"] if not i["file"].endswith("_story.jpg")]
        files += [i["file"] for i in shown]
        images = "".join(f'<img src="cid:{i["file"]}" height="380" style="margin-right:8px" alt="{html.escape(i["alt"])}">' for i in shown)
        caption = html.escape(day["caption"]).replace("\n", "<br>")
        body.append(f"<h2>{day['day']}. gün</h2>{images}<p>{caption}</p>")
    mail.add_alternative("".join(body), subtype="html")
    for file in files:
        mail.get_payload()[1].add_related((Path(rendered) / file).read_bytes(), "image", "jpeg", cid=f"<{file}>")
    return mail


def main(command, *args):
    mail = {"failed": failed, "week": week}[command](*args)
    address = os.environ["GMAIL_ADDRESS"].strip()
    mail["From"] = mail["To"] = address
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as smtp:
            smtp.login(address, os.environ["GMAIL_APP_PASSWORD"].replace(" ", "").strip())
            smtp.send_message(mail)
    except smtplib.SMTPException as e:
        sys.exit(f"::error::email failed: {type(e).__name__}")


if __name__ == "__main__":
    main(*sys.argv[1:])
