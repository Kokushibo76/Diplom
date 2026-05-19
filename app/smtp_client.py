from __future__ import annotations

import logging
import smtplib
import os
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path

logger = logging.getLogger(__name__)


class SmtpClient:

    def __init__(self, config):
        self.config = config.smtp
        self.logger = logger

    def send_zip_email(self, zip_path: Path) -> bool:
        if not self.config.enabled:
            self.logger.info("SMTP отправка отключена в настройках")
            return False

        if not zip_path.exists():
            self.logger.error(f"ZIP архив не найден: {zip_path}")
            return False

        try:
            msg = MIMEMultipart()
            msg['From'] = self.config.email_from
            msg['To'] = self.config.email_to
            msg['Subject'] = f"Новые резюме PDF {datetime.now().strftime('%d.%m.%Y %H:%M')} (все вакансии)"

            body = (
                "ЭГЭГЕЙ!!!! НОВЫЕ ОТКЛИКИ С ХХ РУ"
            )
            msg.attach(MIMEText(body, 'plain', 'utf-8'))

            with open(zip_path, "rb") as attachment:
                part = MIMEBase('application', 'zip')
                part.set_payload(attachment.read())
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename="{zip_path.name}"'
                )
                msg.attach(part)

            server = smtplib.SMTP(self.config.smtp_server, self.config.smtp_port)
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(self.config.email_from, self.config.email_pass)
            server.sendmail(self.config.email_from, self.config.email_to, msg.as_string())
            server.quit()

            self.logger.info(f"Email с ZIP архивом успешно отправлен на {self.config.email_to}")
            return True

        except smtplib.SMTPAuthenticationError as e:
            self.logger.error(f"Ошибка авторизации SMTP: {e}")
            return False
        except smtplib.SMTPRecipientsRefused as e:
            self.logger.error(f"Ошибка получателя: {e}")
            return False
        except smtplib.SMTPServerDisconnected as e:
            self.logger.error(f"SMTP сервер отключен: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Ошибка отправки email: {type(e).__name__}: {e}")
            return False

    def test_connection(self) -> bool:
        if not all([self.config.email_from, self.config.email_pass,
                   self.config.smtp_server, self.config.smtp_port]):
            self.logger.error("Заполните все поля SMTP настроек для теста")
            return False

        try:
            server = smtplib.SMTP(self.config.smtp_server, self.config.smtp_port)
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(self.config.email_from, self.config.email_pass)
            server.quit()

            self.logger.info("Тест подключения SMTP успешен")
            return True

        except smtplib.SMTPAuthenticationError as e:
            self.logger.error(f"Ошибка авторизации SMTP: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Ошибка теста SMTP: {type(e).__name__}: {e}")
            return False

    @staticmethod
    def _format_file_size(size_bytes: int) -> str:
        if size_bytes < 1024:
            return f"{size_bytes} байт"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} КБ"
        else:
            return f"{size_bytes / (1024 * 1024):.1f} МБ"
