from __future__ import annotations

import logging
from pathlib import Path
from time import perf_counter
from typing import Callable

import requests

logger = logging.getLogger(__name__)

_BASE = "https://api.hh.ru"


class HHApiError(Exception):
    def __init__(self, status: int, text: str):
        self.status = status
        self.body = text
        super().__init__(f"HH API {status}: {text[:200]}")


class TokenExpiredError(HHApiError):
    pass


class HHClient:
    def __init__(
        self,
        token: str,
        employer_id: str,
        app_name: str = "HR_Parcer",
        debug_mode: bool = False,
    ):
        self.token = token
        self.employer_id = employer_id
        self._user_agent = f"{(app_name or 'HR_Parcer').strip()}/2.0"
        self._debug_mode = debug_mode


    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.token}",
            "HH-User-Agent": self._user_agent,
        }

    def _request(self, method: str, path_or_url: str, debug_log: bool = True, **kwargs) -> requests.Response:
        url = path_or_url if path_or_url.startswith("http") else f"{_BASE}{path_or_url}"
        started = perf_counter()
        response = requests.request(method, url, **kwargs)
        elapsed_ms = (perf_counter() - started) * 1000

        if self._debug_mode and debug_log:
            params = kwargs.get("params")
            data = kwargs.get("data")
            suffix_parts: list[str] = []
            if params:
                suffix_parts.append(f"params={params}")
            if data is not None:
                data_len = len(data) if isinstance(data, (str, bytes)) else "?"
                suffix_parts.append(f"data_len={data_len}")
            suffix = f" ({', '.join(suffix_parts)})" if suffix_parts else ""
            logger.info(
                "[HH DEBUG] %s %s -> %s in %.1f ms (body=%d bytes)%s",
                method.upper(),
                url,
                response.status_code,
                elapsed_ms,
                len(response.content or b""),
                suffix,
            )
            if response.status_code >= 400:
                body = response.text.replace("\n", " ")[:300]
                logger.info("[HH DEBUG] response: %s", body)

        return response

    def _get(self, path: str, params: dict | None = None) -> dict:
        r = self._request("GET", path, headers=self._headers(), params=params)
        if r.status_code == 403:
            self._raise_403(r.text)
        if r.status_code != 200:
            raise HHApiError(r.status_code, r.text)
        return r.json()

    @staticmethod
    def _raise_403(body: str) -> None:
        token_error_types = {
            "token_expired", "token_revoked", "invalid_token",
            "bad_authorization",
        }
        token_oauth_errors = {
            "bad-auth-type", "bad_token",
        }
        try:
            import json as _json
            data = _json.loads(body)
            errors = data.get("errors", [])
            oauth_error = data.get("oauth_error", "")
            if any(e.get("type") in token_error_types for e in errors):
                raise TokenExpiredError(403, body)
            if oauth_error in token_oauth_errors:
                raise TokenExpiredError(403, body)
        except (ValueError, AttributeError):
            pass
        raise HHApiError(403, body)


    def get_vacancies(self) -> list[dict]:
        vacancies: list[dict] = []
        page = 0
        while True:
            data = self._get("/vacancies", {
                "employer_id": self.employer_id,
                "page": page,
                "per_page": 100,
                "archived": False,
            })
            items = data.get("items", [])
            if not items:
                break
            vacancies.extend(items)
            if page >= data.get("pages", 0) - 1:
                break
            page += 1
        return vacancies

    def get_responses(self, vacancy_id: str) -> tuple[list[dict], list[str], int]:
        all_items: list[dict] = []
        all_ids: list[str] = []
        found_total = 0
        page = 0
        while True:
            data = self._get("/negotiations/response", {
                "vacancy_id": vacancy_id,
                "per_page": 50,
                "page": page,
            })
            found_total = max(found_total, int(data.get("found", 0) or 0))
            items = data.get("items", [])
            if not items:
                break
            all_items.extend(items)
            all_ids.extend(item["id"] for item in items if item.get("id"))
            if page >= data.get("pages", 1) - 1:
                break
            page += 1
        return all_items, all_ids, found_total

    def view_responses(self, items: list[dict]) -> None:
        for item in items:
            if not item.get("has_updates"):
                continue
            url = item.get("url")
            if not url:
                continue
            try:
                r = self._request("GET", url, headers=self._headers(), debug_log=False)
                if r.status_code == 403:
                    self._raise_403(r.text)
            except (TokenExpiredError, HHApiError):
                raise
            except Exception:
                pass

    def mark_read(self, response_ids: list[str]) -> None:
        if not response_ids:
            return
        headers = {**self._headers(), "Content-Type": "application/x-www-form-urlencoded"}
        for i in range(0, len(response_ids), 50):
            chunk = response_ids[i:i + 50]
            self._mark_read_chunk(chunk, headers)

    def mark_read_one(self, response_id: str) -> bool:
        if not response_id:
            return False
        headers = {**self._headers(), "Content-Type": "application/x-www-form-urlencoded"}
        r = self._request(
            "POST",
            "/negotiations/read",
            headers=headers,
            data=f"topic_id={response_id}",
            debug_log=False,
        )
        if r.status_code == 204:
            return True
        if r.status_code == 403 and "wrong_state" in r.text:
            if self._debug_mode:
                logger.info("[HH DEBUG] PUT /negotiations/read topic_id=%s -> skipped (wrong_state)", response_id)
            return False
        if r.status_code == 400 and "is_too_long" in r.text:
            logger.debug("mark_read_one: skipping %s (is_too_long)", response_id)
            return False
        if self._debug_mode:
            logger.info(
                "[HH DEBUG] POST /negotiations/read topic_id=%s -> %s (body=%s)",
                response_id,
                r.status_code,
                r.text.replace("\n", " ")[:300],
            )
        if r.status_code == 403:
            self._raise_403(r.text)
        logger.warning("mark_read_one: %s - %s", r.status_code, r.text[:150])
        return False

    def _mark_read_chunk(self, ids: list[str], headers: dict, _silent: bool = False) -> None:
        data = "&".join(f"topic_id={rid}" for rid in ids)
        r = self._request("POST", "/negotiations/read", headers=headers, data=data, debug_log=not _silent)
        if r.status_code == 204:
            return
        if r.status_code == 403 and "wrong_state" not in r.text:
            self._raise_403(r.text)

        should_split = (
            (r.status_code == 403 and "wrong_state" in r.text) or
            (r.status_code == 400 and "is_too_long" in r.text)
        )
        if should_split:
            if len(ids) == 1:
                logger.debug("mark_read: skipping %s (%s)", ids[0], r.status_code)
                return
            for rid in ids:
                self._mark_read_chunk([rid], headers, _silent=True)
        else:
            logger.warning("mark_read: %s - %s", r.status_code, r.text[:150])

    def download_pdf(
        self,
        resume: dict,
        dest_dir: Path,
        filename: str,
        stop_check: Callable[[], bool] | None = None,
    ) -> Path | None:
        pdf_url = resume.get("actions", {}).get("download", {}).get("pdf", {}).get("url")
        if not pdf_url:
            if self._debug_mode:
                logger.info(
                    "[HH DEBUG] PDF download URL missing for resume=%s",
                    resume.get("id", ""),
                )
            return None

        dest_dir.mkdir(parents=True, exist_ok=True)
        filepath = dest_dir / filename

        r = self._request("GET", pdf_url, headers=self._headers(), stream=True)
        if r.status_code != 200:
            raise HHApiError(r.status_code, r.text)

        with filepath.open("wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if stop_check and stop_check():
                    filepath.unlink(missing_ok=True)
                    return None
                f.write(chunk)
        return filepath


    @staticmethod
    def exchange_code(
        code: str,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        debug_mode: bool = False,
    ) -> dict:
        started = perf_counter()
        r = requests.post("https://hh.ru/oauth/token", data={
            "grant_type": "authorization_code",
            "client_id": client_id,
            "client_secret": client_secret,
            "code": code,
            "redirect_uri": redirect_uri,
        })
        if debug_mode:
            elapsed_ms = (perf_counter() - started) * 1000
            logger.info(
                "[HH DEBUG] POST https://hh.ru/oauth/token -> %s in %.1f ms (body=%d bytes, grant_type=authorization_code)",
                r.status_code,
                elapsed_ms,
                len(r.content or b""),
            )
            if r.status_code >= 400:
                logger.info("[HH DEBUG] response: %s", r.text.replace("\n", " ")[:300])
        if r.status_code != 200:
            raise HHApiError(r.status_code, r.text)
        return r.json()

    @staticmethod
    def refresh_access_token(
        refresh_token: str,
        client_id: str,
        client_secret: str,
        debug_mode: bool = False,
    ) -> dict:
        started = perf_counter()
        r = requests.post("https://hh.ru/oauth/token", data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": client_id,
            "client_secret": client_secret,
        })
        if debug_mode:
            elapsed_ms = (perf_counter() - started) * 1000
            logger.info(
                "[HH DEBUG] POST https://hh.ru/oauth/token -> %s in %.1f ms (body=%d bytes, grant_type=refresh_token)",
                r.status_code,
                elapsed_ms,
                len(r.content or b""),
            )
            if r.status_code >= 400:
                logger.info("[HH DEBUG] response: %s", r.text.replace("\n", " ")[:300])
        if r.status_code != 200:
            raise HHApiError(r.status_code, r.text)
        return r.json()
