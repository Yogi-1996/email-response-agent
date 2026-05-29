from email import policy
from email.parser import BytesParser
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path
from typing import List

from models.email import EmailObject, Attachment


class EmailParserService:

    @staticmethod
    def parse_txt(content: str) -> EmailObject:

        return EmailObject(
            sender="unknown@example.com",
            recipients=[],
            subject="TXT Email",
            body=content,
            timestamp=datetime.utcnow(),
            thread_id="TXT-THREAD",
            source_type=".txt",
            raw_content=content
        )

    @staticmethod
    def parse_eml(file_path: str) -> EmailObject:

        path = Path(file_path)

        with open(path, "rb") as fp:
            msg = BytesParser(policy=policy.default).parse(fp)

        sender = msg.get("from", "unknown@example.com")

        recipients = EmailParserService._extract_addresses(
            msg.get_all("to", [])
        )

        subject = msg.get("subject", "No Subject")

        timestamp = EmailParserService._parse_date(
            msg.get("date")
        )

        thread_id = (
            msg.get("Message-ID")
            or msg.get("Thread-Index")
            or "NO-THREAD"
        )

        body = EmailParserService._extract_body(msg)

        attachments = EmailParserService._extract_attachments(msg)

        return EmailObject(
            sender=sender,
            recipients=recipients,
            subject=subject,
            body=body,
            timestamp=timestamp,
            thread_id=thread_id,
            attachments=attachments,
            source_type=".eml",
            raw_content=msg.as_string()
        )

    @staticmethod
    def _extract_addresses(address_list) -> List[str]:

        results = []

        for item in address_list:

            if "," in item:
                results.extend(
                    [x.strip() for x in item.split(",")]
                )
            else:
                results.append(item.strip())

        return results

    @staticmethod
    def _parse_date(date_str):

        try:
            from email.utils import parsedate_to_datetime
            return parsedate_to_datetime(date_str)

        except Exception:
            return datetime.utcnow()

    @staticmethod
    def _extract_body(msg) -> str:

        text_content = ""
        html_content = ""

        if msg.is_multipart():

            for part in msg.walk():

                content_type = part.get_content_type()
                disposition = str(part.get("Content-Disposition"))

                if "attachment" in disposition:
                    continue

                try:
                    payload = part.get_payload(decode=True)

                    if not payload:
                        continue

                    charset = part.get_content_charset() or "utf-8"

                    decoded = payload.decode(
                        charset,
                        errors="ignore"
                    )

                    if content_type == "text/plain":
                        text_content += decoded

                    elif content_type == "text/html":
                        html_content += decoded

                except Exception:
                    continue

        else:

            payload = msg.get_payload(decode=True)

            if payload:

                charset = msg.get_content_charset() or "utf-8"

                decoded = payload.decode(
                    charset,
                    errors="ignore"
                )

                if msg.get_content_type() == "text/html":
                    html_content = decoded
                else:
                    text_content = decoded

        # Prefer plain text
        if text_content.strip():
            return text_content.strip()

        # Fallback to HTML cleaned text
        if html_content.strip():

            soup = BeautifulSoup(
                html_content,
                "html.parser"
            )

            return soup.get_text(
                separator="\n",
                strip=True
            )

        return ""

    @staticmethod
    def _extract_attachments(msg) -> List[Attachment]:

        attachments = []

        for part in msg.walk():

            disposition = str(
                part.get("Content-Disposition")
            )

            if "attachment" not in disposition:
                continue

            filename = part.get_filename()

            payload = part.get_payload(decode=True)

            size_kb = (
                len(payload) / 1024
                if payload
                else 0
            )

            attachments.append(
                Attachment(
                    file_name=filename or "unknown",
                    file_type=part.get_content_type(),
                    file_size_kb=round(size_kb, 2)
                )
            )

        return attachments