from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class FilterConfig:
    cities: list[str] = field(default_factory=lambda: ["Москва"])
    work_formats: list[str] = field(default_factory=lambda: ["На месте работодателя"])
    employment_types: list[str] = field(default_factory=lambda: ["Полная занятость"])
    download_viewed_vacancies: bool = False


@dataclass
class SmtpConfig:
    enabled: bool = False
    email_from: str = ""
    email_pass: str = ""
    email_to: str = ""
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587


@dataclass
class DBConfig:
    host: str = "localhost"
    port: int = 5432
    database: str = "hr_department"
    user: str = "postgres"
    password: str = "1"


@dataclass
class Config:
    employer_id: str = ""
    hh_token: str = ""
    refresh_token: str = ""
    client_id: str = ""
    client_secret: str = ""
    redirect_uri: str = ""
    app_name: str = "HR_Parcer"
    output_dir: str = str(Path.home() / "Desktop" / "Resume")
    scan_time: str = "11:52"
    repeat_interval_minutes: int = 0
    debug_mode: bool = False
    filters: FilterConfig = field(default_factory=FilterConfig)
    smtp: SmtpConfig = field(default_factory=SmtpConfig)
    db: DBConfig = field(default_factory=DBConfig)


    def to_dict(self) -> dict:
        d = asdict(self)
        d["filters"] = asdict(self.filters)
        d["smtp"] = asdict(self.smtp)
        d["db"] = asdict(self.db)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Config":
        d = dict(d)
        filters_raw = d.pop("filters", {})
        cities = filters_raw.get("cities")
        if cities is None:
            old_city = filters_raw.get("city", "")
            cities = [old_city] if old_city else []
        work_formats = filters_raw.get("work_formats")
        if work_formats is None:
            old_work_format = filters_raw.get("work_format", "")
            work_formats = [old_work_format] if old_work_format else []
        employment_types = filters_raw.get("employment_types")
        if employment_types is None:
            old_employment = filters_raw.get("employment", "")
            employment_types = [old_employment] if old_employment else []
        download_viewed_vacancies = filters_raw.get("download_viewed_vacancies")
        if download_viewed_vacancies is None:
            download_viewed_vacancies = filters_raw.get("download_viewed", False)
        if isinstance(cities, str):
            cities = [cities] if cities else []
        if isinstance(work_formats, str):
            work_formats = [work_formats] if work_formats else []
        if isinstance(employment_types, str):
            employment_types = [employment_types] if employment_types else []
        work_format_aliases = {
            "Разъездной характер работы": "Разъездной",
            "Вахтовый метод": "Вахта",
        }
        employment_aliases = {
            "Постоянная работа": "Полная занятость",
            "Частичная": "Частичная занятость",
            "Подработка": "Частичная занятость",
        }
        normalized_work_formats = [
            work_format_aliases.get(str(x).strip(), str(x).strip())
            for x in work_formats
            if str(x).strip()
        ]
        normalized_employment_types = [
            employment_aliases.get(str(x).strip(), str(x).strip())
            for x in employment_types
            if str(x).strip()
        ]
        migrated_employment_types = []
        for emp in normalized_employment_types:
            if emp == "Вахта":
                if "Вахта" not in normalized_work_formats:
                    normalized_work_formats.append("Вахта")
                continue
            migrated_employment_types.append(emp)

        filters = FilterConfig(
            cities=[str(x) for x in cities if str(x).strip()],
            work_formats=normalized_work_formats,
            employment_types=migrated_employment_types,
            download_viewed_vacancies=bool(download_viewed_vacancies),
        )

        smtp_raw = d.pop("smtp", {})
        smtp_config = SmtpConfig(
            enabled=bool(smtp_raw.get("enabled", False)),
            email_from=str(smtp_raw.get("email_from", "")),
            email_pass=str(smtp_raw.get("email_pass", "")),
            email_to=str(smtp_raw.get("email_to", "")),
            smtp_server=str(smtp_raw.get("smtp_server", "smtp.gmail.com")),
            smtp_port=int(smtp_raw.get("smtp_port", 587)),
        )

        db_raw = d.pop("db", {})
        db_config = DBConfig(
            host=str(db_raw.get("host", "localhost")),
            port=int(db_raw.get("port", 5432)),
            database=str(db_raw.get("database", "hr_department")),
            user=str(db_raw.get("user", "postgres")),
            password=str(db_raw.get("password", "")),
        )

        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        return cls(**known, filters=filters, smtp=smtp_config, db=db_config)


    @classmethod
    def load(cls, path: Path) -> "Config":
        if not path.exists():
            return cls()
        with path.open(encoding="utf-8-sig") as f:
            return cls.from_dict(json.load(f))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
