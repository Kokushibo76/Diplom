from __future__ import annotations

from app.config import FilterConfig


_WORK_FORMAT_ALIASES = {
    "on_site": "on_site",
    "onsite": "on_site",
    "on-site": "on_site",
    "на месте работодателя": "on_site",
    "remote": "remote",
    "удалённо": "remote",
    "удаленно": "remote",
    "hybrid": "hybrid",
    "гибрид": "hybrid",
    "travel": "travel",
    "field_work": "travel",
    "fieldwork": "travel",
    "field-work": "travel",
    "разъездной": "travel",
    "разъездной характер работы": "travel",
    "fly_in_fly_out": "fly_in_fly_out",
    "fly-in-fly-out": "fly_in_fly_out",
    "flyinflyout": "fly_in_fly_out",
    "вахта": "fly_in_fly_out",
    "вахтовый метод": "fly_in_fly_out",
}

_EMPLOYMENT_ALIASES = {
    "full": "full",
    "полная занятость": "full",
    "постоянная работа": "full",
    "part": "part",
    "part_time": "part",
    "part-time": "part",
    "частичная занятость": "part",
    "подработка": "part",
    "project": "project",
    "проектная работа": "project",
    "volunteer": "volunteer",
    "волонтёрство": "volunteer",
    "волонтерство": "volunteer",
    "probation": "probation",
    "internship": "probation",
    "стажировка": "probation",
}


def _normalize_text(value: str) -> str:
    return " ".join(str(value).strip().casefold().split())


def _normalize_alias(value: str, aliases: dict[str, str]) -> str:
    normalized = _normalize_text(value)
    return aliases.get(normalized, normalized)


def _resume_values(resume: dict, key: str) -> set[str]:
    values: set[str] = set()
    for item in resume.get(key, []):
        if not isinstance(item, dict):
            continue
        item_id = item.get("id")
        item_name = item.get("name")
        if item_id:
            values.add(str(item_id).strip())
        if item_name:
            values.add(str(item_name).strip())
    return values


def _resume_employment_values(resume: dict) -> set[str]:
    """Собирает значения типа занятости из возможных полей HH."""
    values: set[str] = set()
    for key in (
        "employment",
        "employments",
        "employment_form",
        "schedule",
        "work_schedule_by_days",
        "work_schedule",
    ):
        values.update(_resume_values(resume, key))
        raw = resume.get(key)
        if isinstance(raw, dict):
            if raw.get("id"):
                values.add(str(raw["id"]).strip())
            if raw.get("name"):
                values.add(str(raw["name"]).strip())
        elif isinstance(raw, str) and raw.strip():
            values.add(raw.strip())
    return values


def candidate_passes(resume: dict, cfg: FilterConfig) -> bool:
    """Возвращает True, если резюме соответствует всем активным фильтрам."""
    resume_id = str(resume.get("id", "")).strip()
    resume_title = str(resume.get("title", "")).strip()
    print(f"[FILTER] Start: resume_id={resume_id!r}, title={resume_title!r}")

    resume_city = _normalize_text(resume.get("area", {}).get("name", ""))
    selected_cities = [_normalize_text(x) for x in cfg.cities if str(x).strip()]
    city_ok = (
        not selected_cities
        or any(city in resume_city for city in selected_cities)
    )

    resume_work_formats = {
        _normalize_alias(value, _WORK_FORMAT_ALIASES)
        for value in _resume_values(resume, "work_format")
    }
    selected_work_formats = [
        _normalize_alias(x, _WORK_FORMAT_ALIASES)
        for x in cfg.work_formats
        if str(x).strip()
    ]
    work_format_ok = (
        not selected_work_formats
        or not resume_work_formats
        or any(sel in resume_work_formats for sel in selected_work_formats)
    )

    resume_employment_types = {
        _normalize_alias(value, _EMPLOYMENT_ALIASES)
        for value in _resume_employment_values(resume)
    }
    selected_employment_types = [
        _normalize_alias(x, _EMPLOYMENT_ALIASES)
        for x in cfg.employment_types
        if str(x).strip()
    ]
    employment_ok = (
        not selected_employment_types
        or not resume_employment_types
        or any(sel in resume_employment_types for sel in selected_employment_types)
    )

    passed = city_ok and work_format_ok and employment_ok
    print(
        "[FILTER] Details: "
        f"resume_city={resume_city!r}, selected_cities={selected_cities!r}, city_ok={city_ok}; "
        f"resume_work_formats={sorted(resume_work_formats)!r}, selected_work_formats={selected_work_formats!r}, work_format_ok={work_format_ok}; "
        f"resume_employment_types={sorted(resume_employment_types)!r}, selected_employment_types={selected_employment_types!r}, employment_ok={employment_ok}; "
        f"passed={passed}"
    )
    return passed


def extract_candidate(resume: dict, vacancy_id: str, vacancy_name: str) -> dict:
    """Формирует словарь кандидата из сырых данных резюме."""
    full_name = " ".join(
        filter(
            None,
            [
                resume.get("last_name", ""),
                resume.get("first_name", ""),
                resume.get("middle_name", ""),
            ],
        )
    )
    return {
        "ФИО": full_name,
        "Должность": resume.get("title", ""),
        "Ссылка": resume.get("alternate_url"),
        "resume_id": resume.get("id"),
        "resume_data": resume,
        "vacancy_id": vacancy_id,
        "vacancy_name": vacancy_name,
    }
