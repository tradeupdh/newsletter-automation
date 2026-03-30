"""
Send a newsletter via Gmail API with inline infographic images.
Uses OAuth2 for authentication (credentials.json → token.json).

First-time setup:
    1. Go to https://console.cloud.google.com/
    2. Create a project (or select existing)
    3. Enable the Gmail API: APIs & Services → Library → search "Gmail API" → Enable
    4. Create OAuth credentials: APIs & Services → Credentials → Create Credentials → OAuth client ID
       - Application type: Desktop app
       - Download the JSON and save as credentials.json in the project root
    5. Run this script once — it will open a browser for OAuth consent
    6. After consenting, token.json is saved automatically for future use

Usage:
    python tools/send_gmail.py --html_file .tmp/newsletters/newsletter.html --to "user@example.com" --subject "Newsletter Subject"
    python tools/send_gmail.py --html_file .tmp/newsletters/newsletter.html --infographic .tmp/infographic.png --to "a@b.com,c@d.com" --subject "Subject"
    python tools/send_gmail.py --html_file .tmp/newsletters/newsletter.html --recipient_list .tmp/recipients.csv --subject "Subject"
"""

import argparse
import base64
import csv
import os
import re
import sys
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]
CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.json"


def get_gmail_service():
    """Authenticate and return a Gmail API service instance."""
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing expired token...")
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                print(
                    "ERROR: credentials.json not found.\n"
                    "Please download OAuth credentials from Google Cloud Console.\n"
                    "See the docstring at the top of this file for setup instructions."
                )
                sys.exit(1)

            print("Opening browser for OAuth consent...")
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())
            print(f"Token saved to {TOKEN_FILE}")

    return build("gmail", "v1", credentials=creds)


def prepare_html_with_cid(html_content: str, infographic_path: str = None) -> tuple:
    """
    Replace base64 data URIs in HTML with CID references for inline images.
    Returns (modified_html, list_of_image_tuples) where each tuple is (cid, image_data, mime_type).
    """
    images = []

    if infographic_path and os.path.exists(infographic_path):
        cid = "infographic_001"

        # Replace base64 data URI if present
        html_content = re.sub(
            r'src="data:image/png;base64,[^"]*"',
            f'src="cid:{cid}"',
            html_content,
        )

        # Also handle case where src is already a file path or just needs CID
        if f"cid:{cid}" not in html_content:
            # If there's an infographic img tag, update it
            html_content = re.sub(
                r'(alt="Infographic[^"]*"[^>]*src=")[^"]*(")',
                rf'\1cid:{cid}\2',
                html_content,
            )

        with open(infographic_path, "rb") as f:
            images.append((cid, f.read(), "image/png"))

    return html_content, images


def create_email(
    to: str,
    subject: str,
    html_content: str,
    images: list = None,
) -> dict:
    """Create a Gmail API-compatible email message."""
    if images:
        msg = MIMEMultipart("related")
        msg.attach(MIMEText(html_content, "html", "utf-8"))

        for cid, image_data, mime_type in images:
            maintype, subtype = mime_type.split("/")
            img_part = MIMEImage(image_data, _subtype=subtype)
            img_part.add_header("Content-ID", f"<{cid}>")
            img_part.add_header("Content-Disposition", "inline", filename=f"{cid}.png")
            msg.attach(img_part)
    else:
        msg = MIMEText(html_content, "html", "utf-8")

    msg["To"] = to
    msg["Subject"] = subject

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
    return {"raw": raw}


def get_recipients(to: str = None, recipient_list: str = None) -> list:
    """Get list of email addresses from direct input or CSV file."""
    recipients = []

    if to:
        recipients.extend([addr.strip() for addr in to.split(",") if addr.strip()])

    if recipient_list and os.path.exists(recipient_list):
        with open(recipient_list, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            for row in reader:
                if row and "@" in row[0]:
                    recipients.append(row[0].strip())

    return list(set(recipients))  # Deduplicate


def send_newsletter(
    html_file: str,
    subject: str,
    to: str = None,
    recipient_list: str = None,
    infographic_path: str = None,
):
    recipients = get_recipients(to, recipient_list)
    if not recipients:
        print("ERROR: No recipients specified. Use --to or --recipient_list.")
        sys.exit(1)

    with open(html_file, "r", encoding="utf-8") as f:
        html_content = f.read()

    html_content, images = prepare_html_with_cid(html_content, infographic_path)

    service = get_gmail_service()
    sent_count = 0

    for recipient in recipients:
        message = create_email(recipient, subject, html_content, images)
        try:
            service.users().messages().send(userId="me", body=message).execute()
            print(f"  Sent to: {recipient}")
            sent_count += 1
        except Exception as e:
            print(f"  FAILED for {recipient}: {e}")

    print(f"\nDone. {sent_count}/{len(recipients)} emails sent successfully.")


def main():
    parser = argparse.ArgumentParser(description="Send newsletter via Gmail API")
    parser.add_argument("--html_file", required=True, help="Path to rendered HTML newsletter")
    parser.add_argument("--subject", required=True, help="Email subject line")
    parser.add_argument("--to", default=None, help="Comma-separated recipient emails")
    parser.add_argument("--recipient_list", default=None, help="Path to CSV with email addresses")
    parser.add_argument("--infographic", default=None, help="Path to infographic PNG for inline embedding")
    args = parser.parse_args()

    if not os.path.exists(args.html_file):
        print(f"ERROR: HTML file not found: {args.html_file}")
        sys.exit(1)

    if not args.to and not args.recipient_list:
        print("ERROR: Specify at least one of --to or --recipient_list.")
        sys.exit(1)

    send_newsletter(
        args.html_file,
        args.subject,
        args.to,
        args.recipient_list,
        args.infographic,
    )


if __name__ == "__main__":
    main()
