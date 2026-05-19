from __future__ import annotations

import logging
import os
import shutil
import smtplib
import zipfile
from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from app.config import Config

logger = logging.getLogger(__name__)


class Notifier:
    def __init__(self, cfg: Config, resume_dir: Path):
        self.cfg = cfg
        self.resume_dir = resume_dir
        self.zip_path = resume_dir / "resumes.zip"

    def build_and_send(self, pdf_paths: list[Path]) -> None:
        if not pdf_paths:
            return
        self._create_zip(pdf_paths)
        self._send_email()
        self._cleanup_subdirs()

    def _create_zip(self, pdf_paths: list[Path]) -> None:
        if self.zip_path.exists():
            self.zip_path.unlink()
        with zipfile.ZipFile(self.zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in pdf_paths:
                if p.exists():
                    zf.write(p, p.relative_to(self.resume_dir))
        logger.info("Archive created: %s (%d files)", self.zip_path, len(pdf_paths))

    def _send_email(self) -> None:
        if not self.zip_path.exists():
            raise FileNotFoundError(f"ZIP not found: {self.zip_path}")

        msg = MIMEMultipart()
        msg["From"] = self.cfg.email_from
        msg["To"] = self.cfg.email_to
        msg["Subject"] = (
            f"New PDF resumes {datetime.now().strftime('%d.%m.%Y %H:%M')} (all vacancies)"
        )
        msg.attach(MIMEText("", "plain", "utf-8"))

        with self.zip_path.open("rb") as f:
            part = MIMEBase("application", "zip")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            f'attachment; filename="{self.zip_path.name}"',
        )
        msg.attach(part)

        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(self.cfg.email_from, self.cfg.email_pass)
            server.sendmail(self.cfg.email_from, self.cfg.email_to, msg.as_string())

        logger.info("Email sent to %s", self.cfg.email_to)

    def _cleanup_subdirs(self) -> None:
        for item in self.resume_dir.iterdir():
            if item.is_dir():
                shutil.rmtree(item)
        logger.info("Resume folders removed")
