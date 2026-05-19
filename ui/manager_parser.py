import threading
import logging
from datetime import datetime
from time import perf_counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from app.scheduler import Scheduler
from app.hh_client import HHClient, HHApiError, TokenExpiredError
from app.filters import candidate_passes, extract_candidate
from ui.manager_helpers import ConfigManager


class ParserManager:

    def __init__(self, root, config, db_client, archive_manager, parser_tab=None, config_path=None):
        self.root = root
        self.config = config
        self.db_client = db_client
        self.archive_manager = archive_manager
        self.parser_tab = parser_tab
        self.config_path = config_path


        self.scheduler = Scheduler(
            scan_time=config.scan_time,
            callback=self.run_cycle,
            repeat_interval_minutes=config.repeat_interval_minutes,
        )
        self._next_run_at = None
        self._wait_countdown_seq = 0
        self._after_ids: list = []

    def start(self) -> None:
        """Start the parser scheduler."""
        self.scheduler.start()
        if self.parser_tab:
            self.parser_tab.set_running(True)
        self._ui_set_wait_countdown("расчет...")
        self._log("Парсер запущен")

    def stop(self) -> None:
        """Stop the parser scheduler."""
        self.scheduler.stop()
        self._next_run_at = None
        self._ui_set_wait_countdown("--:--:--")
        if self.parser_tab:
            self.parser_tab.set_running(False)
        self._log("Парсер остановлен")

    def run_cycle(self) -> None:
        """Run a complete parsing cycle."""
        cycle_started = perf_counter()
        self._ui_reset_progress()
        self._ui_set_phase("Получение вакансий")
        self._log("Начало цикла сбора откликов...")
        client = HHClient(
            self.config.hh_token,
            self.config.employer_id,
            self.config.app_name,
            debug_mode=self.config.debug_mode,
        )

        try:
            vacancies = client.get_vacancies()
        except TokenExpiredError:
            if self._try_refresh(client):
                vacancies = client.get_vacancies()
            else:
                self._log("Токен истёк. Обновите токен во вкладке «Генерация токена».", "ERROR")
                self._start_wait_countdown()
                return
        except HHApiError as e:
            self._log(f"Ошибка API при получении вакансий: {e}", "ERROR")
            self._ui_set_phase("Ошибка при получении вакансий")
            self._start_wait_countdown()
            return

        self._log(f"Найдено активных вакансий: {len(vacancies)}")
        self._ui_set_vacancy_progress(0, len(vacancies))
        self._ui_set_phase("Обработка вакансий и откликов")

        cycle_resume_paths: dict[str, Path] = {}
        new_pdfs: list[Path] = []
        cycle_lock = threading.Lock()
        pdfs_lock = threading.Lock()
        stat_lock = threading.Lock()
        stats = {
            "vacancies_done": 0,
            "responses_expected": 0,
            "responses_total": 0,
            "responses_processed": 0,
            "targets_total": 0,
            "targets_done": 0,
            "downloaded": 0,
            "output_files": 0,
            "duplicates": 0,
            "filtered": 0,
            "download_errors": 0,
            "db_saved": 0,
        }

        def update_resume_progress() -> None:
            with stat_lock:
                done = stats["responses_processed"]
                total = stats["responses_expected"]
                output_files = stats["output_files"]
            self._ui_set_resume_progress(done, total, output_files)

        def process_vacancy(vacancy: dict) -> None:
            if self.scheduler.stop_requested:
                return
            v_id, v_name = vacancy["id"], vacancy["name"]
            self._log(f"Вакансия: {v_name}")

            v_client = HHClient(
                self.config.hh_token,
                self.config.employer_id,
                self.config.app_name,
                debug_mode=self.config.debug_mode,
            )
            try:
                items, response_ids, found_total = v_client.get_responses(v_id)
                with stat_lock:
                    stats["responses_expected"] += found_total
                    stats["responses_total"] += len(items)
                update_resume_progress()
            except TokenExpiredError:
                if self._try_refresh(v_client):
                    items, response_ids, found_total = v_client.get_responses(v_id)
                    with stat_lock:
                        stats["responses_expected"] += found_total
                        stats["responses_total"] += len(items)
                    update_resume_progress()
                else:
                    self._log("Токен истёк — прерываю обработку вакансий", "ERROR")
                    return
            except HHApiError as e:
                self._log(f"  Ошибка откликов [{v_name}]: {e}", "ERROR")
                return

            def is_unread(item: dict) -> bool:
                return item.get("has_updates") is True

            response_ids = [
                str(item.get("id"))
                for item in items
                if item.get("id") and is_unread(item)
            ]

            unread_items = [item for item in items if is_unread(item)]
            process_viewed = bool(self.config.filters.download_viewed_vacancies)
            selected_items = items if process_viewed else unread_items

            try:
                v_client.view_responses(items)
                v_client.mark_read(response_ids)
            except TokenExpiredError:
                if self._try_refresh(v_client):
                    v_client.view_responses(items)
                    v_client.mark_read(response_ids)
                else:
                    self._log("Токен истёк — прерываю обработку вакансий", "ERROR")
                    return
            except HHApiError as e:
                self._log(f"  Ошибка отметки read [{v_name}]: {e}", "WARNING")

            def process_item(item: dict) -> None:
                if self.scheduler.stop_requested:
                    return

                with stat_lock:
                    stats["responses_processed"] += 1

                resume = item.get("resume", {})
                if not candidate_passes(resume, self.config.filters):
                    with stat_lock:
                        stats["filtered"] += 1
                    if stats["responses_processed"] % 10 == 0:
                        update_resume_progress()
                    return

                try:
                    saved = self.db_client.add_candidate_from_resume(item, resume)
                    if saved:
                        with stat_lock:
                            stats["db_saved"] += 1
                    else:
                        self._log(f"  Не удалось сохранить кандидата в БД (возможно, уже существует)", "WARNING")
                except Exception as e:
                    self._log(f"  Ошибка сохранения кандидата в БД: {e}", "WARNING")

                candidate = extract_candidate(resume, v_id, v_name)
                resume_id = str(candidate.get("resume_id") or "")

                with stat_lock:
                    stats["targets_total"] += 1

                with cycle_lock:
                    is_duplicate_resume = (
                        bool(resume_id)
                        and (resume_id in cycle_resume_paths)
                    )
                    if is_duplicate_resume:
                        source_pdf = cycle_resume_paths.get(resume_id)
                    else:
                        source_pdf = None

                if is_duplicate_resume:
                    copied_path = self.archive_manager.copy_pdf_for_vacancy(candidate, source_pdf)
                    if copied_path:
                        with pdfs_lock:
                            new_pdfs.append(copied_path)
                        with stat_lock:
                            stats["output_files"] += 1
                            stats["duplicates"] += 1
                            stats["targets_done"] += 1
                    update_resume_progress()
                    return

                pdf_path = self._download_pdf(v_client, candidate)
                if pdf_path:
                    with cycle_lock:
                        if resume_id:
                            cycle_resume_paths[resume_id] = pdf_path
                    with pdfs_lock:
                        new_pdfs.append(pdf_path)
                    with stat_lock:
                        stats["downloaded"] += 1
                        stats["output_files"] += 1
                        stats["targets_done"] += 1
                        downloaded_now = stats["downloaded"]
                        total_now = stats["targets_total"]
                    if downloaded_now % 10 == 0:
                        self._log(f"Прогресс скачивания: {downloaded_now}/{total_now}")
                else:
                    with stat_lock:
                        stats["download_errors"] += 1
                        stats["targets_done"] += 1
                update_resume_progress()

            with ThreadPoolExecutor(max_workers=8) as item_pool:
                item_futures = [item_pool.submit(process_item, item) for item in selected_items]
                for future in as_completed(item_futures):
                    if self.scheduler.stop_requested:
                        break
                    try:
                        future.result()
                    except TokenExpiredError:
                        self._log(f"  Токен истёк при обработке отклика [{v_name}]", "WARNING")
                    except HHApiError as e:
                        self._log(f"  Ошибка API при обработке отклика [{v_name}]: {e}", "WARNING")
                    except Exception as e:
                        self._log(f"  Ошибка обработки отклика [{v_name}]: {e}", "WARNING")

            with stat_lock:
                stats["vacancies_done"] += 1
                vacancies_done = stats["vacancies_done"]
            self._ui_set_vacancy_progress(vacancies_done, len(vacancies))

        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = {pool.submit(process_vacancy, v): v for v in vacancies}
            for future in as_completed(futures):
                if self.scheduler.stop_requested:
                    break
                try:
                    future.result()
                except Exception as e:
                    v_name = futures[future].get("name", "?")
                    self._log(f"Ошибка в потоке [{v_name}]: {e}", "ERROR")

        if new_pdfs:
            self.archive_manager.archive_and_cleanup(new_pdfs)

        self._ui_set_phase("Финализация цикла")
        if new_pdfs:
            self._log(f"Новых резюме: {len(new_pdfs)}")
        else:
            self._log("Новых подходящих кандидатов нет")

        elapsed = perf_counter() - cycle_started
        with stat_lock:
            summary = (
                f"Цикл завершён за {elapsed:.1f} с · "
                f"вакансий: {len(vacancies)}, откликов: {stats['responses_total']}, "
                f"к обработке: {stats['targets_total']}, файлов в архив: {stats['output_files']}, "
                f"сохранено в БД: {stats['db_saved']}, "
                f"отфильтровано: {stats['filtered']}, ошибок скачивания: {stats['download_errors']}"
            )
        self._ui_set_phase("Цикл завершён")
        self._log(summary)
        self._start_wait_countdown()

    def _try_refresh(self, client: HHClient) -> bool:
        """Try to refresh the HH API token."""
        try:
            new_token = client.refresh_token()
            if new_token:
                self.config.hh_token = new_token

                ConfigManager.persist_config(self.config, config_path=self.config_path)
                if hasattr(self, 'token_tab'):
                    self.token_tab.update_token_display(new_token)
                self._log("Токен обновлён автоматически")
                return True
        except Exception as e:
            self._log(f"Не удалось обновить токен: {e}", "ERROR")
        return False

    def _download_pdf(self, client: HHClient, candidate: dict) -> Path | None:
        """Download PDF resume for a candidate."""
        from ui.manager_archive import ArchiveManager
        resume_dir = Path(self.config.output_dir).expanduser()

        resume = candidate["resume_data"]
        safe_name = ArchiveManager._safe(candidate["ФИО"][:50])
        filename = f"{safe_name}_{candidate['resume_id']}.pdf"
        dest = resume_dir / ArchiveManager._safe(candidate["vacancy_name"])
        try:
            path = client.download_pdf(
                resume, dest, filename,
                stop_check=lambda: self.scheduler.stop_requested,
            )
            return path
        except HHApiError as e:
            self._log(f"  Ошибка скачивания {candidate['ФИО']}: {e}", "ERROR")
            return None

    def _ui_reset_progress(self) -> None:
        """Reset UI progress indicators."""
        def _update():
            if self.parser_tab and hasattr(self.parser_tab, "winfo_exists") and self.parser_tab.winfo_exists():
                self.parser_tab.reset_progress()
        self.root.after_idle(_update)

    def _ui_set_phase(self, text: str) -> None:
        """Set the current phase text in UI."""
        def _update() -> None:
            if self.parser_tab and hasattr(self.parser_tab, "winfo_exists") and self.parser_tab.winfo_exists():
                self.parser_tab.set_phase(text)
        self.root.after_idle(_update)

    def _ui_set_vacancy_progress(self, done: int, total: int) -> None:
        """Set vacancy progress in UI."""
        def _update() -> None:
            if self.parser_tab and hasattr(self.parser_tab, "winfo_exists") and self.parser_tab.winfo_exists():
                self.parser_tab.set_vacancy_progress(done, total)
        self.root.after_idle(_update)

    def _ui_set_resume_progress(self, done: int, total: int, downloaded: int) -> None:
        """Set resume progress in UI."""
        def _update() -> None:
            if self.parser_tab and hasattr(self.parser_tab, "winfo_exists") and self.parser_tab.winfo_exists():
                self.parser_tab.set_resume_progress(done, total, downloaded)
        self.root.after_idle(_update)

    def _ui_set_wait_countdown(self, text: str) -> None:
        """Set wait countdown text in UI."""
        def _update() -> None:
            if self.parser_tab and hasattr(self.parser_tab, "winfo_exists") and self.parser_tab.winfo_exists():
                self.parser_tab.set_wait_countdown(text)
        self.root.after_idle(_update)

    def _start_wait_countdown(self) -> None:
        """Start the wait countdown timer."""
        self._wait_countdown_seq += 1
        if not self.scheduler.running:
            self._next_run_at = None
            self._ui_set_wait_countdown("--:--:--")
            return
        self._next_run_at = self._calc_next_run_at()
        self._tick_wait_countdown(self._wait_countdown_seq)

    def _tick_wait_countdown(self, seq: int) -> None:
        """Tick the wait countdown timer."""
        if seq != self._wait_countdown_seq or not self._next_run_at:
            return

        try:
            if not hasattr(self, "root") or not self.root.winfo_exists():
                return
        except:
            return

        remaining = (self._next_run_at - datetime.now()).total_seconds()
        if remaining <= 0:
            self._ui_set_wait_countdown("запуск...")
            return

        hours = int(remaining // 3600)
        minutes = int((remaining % 3600) // 60)
        seconds = int(remaining % 60)
        text = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        self._ui_set_wait_countdown(text)

        after_id = self.root.after(1000, lambda: self._tick_wait_countdown(seq))
        self._after_ids.append(after_id)

    def _calc_next_run_at(self):
        """Calculate the next run time."""
        return self.scheduler.calc_next_run_at()

    def _log(self, message: str, level: str = "INFO") -> None:
        """Log a message and update UI."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{timestamp}] {message}"
        logger = logging.getLogger(__name__)
        getattr(logger, level.lower(), logger.info)(message)

        def _update():
            if self.parser_tab and hasattr(self.parser_tab, "winfo_exists") and self.parser_tab.winfo_exists():
                self.parser_tab.append_log(line)

        self.root.after_idle(_update)

    def cleanup_after_ids(self):
        """Clean up all pending after tasks."""
        for after_id in self._after_ids:
            try:
                self.root.after_cancel(after_id)
            except Exception:
                pass
        self._after_ids.clear()

    def set_parser_tab(self, parser_tab):
        """Set the parser tab reference."""
        self.parser_tab = parser_tab

    def set_token_tab(self, token_tab):
        """Set the token tab reference for token updates."""
        self.token_tab = token_tab
