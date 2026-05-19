from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta
from typing import Callable

logger = logging.getLogger(__name__)


class Scheduler:

    def __init__(
        self,
        scan_time: str,
        callback: Callable[[], None],
        repeat_interval_minutes: int = 0,
    ):
        self._scan_time = scan_time
        self._repeat_interval_minutes = max(0, int(repeat_interval_minutes or 0))
        self._callback = callback
        self._stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._thread: threading.Thread | None = None


    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._wake_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._wake_event.set()

    @property
    def stop_requested(self) -> bool:
        return self._stop_event.is_set()

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @property
    def scan_time(self) -> str:
        return self._scan_time

    @scan_time.setter
    def scan_time(self, value: str) -> None:
        self._scan_time = value
        self._wake_event.set()

    @property
    def repeat_interval_minutes(self) -> int:
        return self._repeat_interval_minutes

    @repeat_interval_minutes.setter
    def repeat_interval_minutes(self, value: int) -> None:
        self._repeat_interval_minutes = max(0, int(value or 0))
        self._wake_event.set()


    def _loop(self) -> None:
        first_run = True
        while not self._stop_event.is_set():
            try:
                if first_run:
                    logger.info("Первый запуск: немедленный сбор откликов")
                    self._callback()
                    first_run = False
                    logger.info("Первый цикл завершён. Ожидание %s...", self._scan_time)
                else:
                    logger.info("Плановый запуск (%s)", self._scan_time)
                    self._callback()

                self._wait_until_next_run()

            except Exception:
                logger.exception("Ошибка в цикле планировщика")
                if self._stop_event.wait(timeout=60):
                    break

        logger.info("Планировщик остановлен")

    def _wait_until_next_run(self) -> None:
        while not self._stop_event.is_set():
            now = datetime.now()
            next_run = self.calc_next_run_at(now)

            wait_seconds = (next_run - now).total_seconds()
            logger.info(
                "Следующий запуск: %s (через %.1f ч)",
                next_run.strftime("%d.%m %H:%M"),
                wait_seconds / 3600,
            )

            if not self._wake_event.wait(timeout=wait_seconds):
                return
            self._wake_event.clear()

    def calc_next_run_at(self, now: datetime | None = None) -> datetime:
        current = now or datetime.now()
        if self._repeat_interval_minutes > 0:
            return current + timedelta(minutes=self._repeat_interval_minutes)
        hour, minute = map(int, self._scan_time.split(":"))
        next_run = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if next_run <= current:
            next_run += timedelta(days=1)
        return next_run
