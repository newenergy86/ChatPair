"""Single-process periodic runner for bounded response polling."""

import asyncio
import logging
from collections.abc import Callable

logger = logging.getLogger(__name__)


class ResponsePollingScheduler:
    """Run one synchronous polling tick at a time and stop after the active tick."""

    def __init__(
        self,
        tick: Callable[[], None],
        *,
        interval_seconds: float = 1.0,
    ) -> None:
        if isinstance(interval_seconds, bool) or not isinstance(interval_seconds, (int, float)) or interval_seconds <= 0:
            raise ValueError("interval_seconds must be positive")
        self._tick = tick
        self._interval_seconds = float(interval_seconds)
        self._stop_event = asyncio.Event()
        self._task: asyncio.Task | None = None

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    async def start(self) -> None:
        if self.running:
            return
        self._stop_event.clear()
        self._task = asyncio.create_task(self._run(), name="chatpair-response-poller")

    async def stop(self) -> None:
        if self._task is None:
            return
        self._stop_event.set()
        await self._task
        self._task = None

    async def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                await asyncio.to_thread(self._tick)
            except Exception:
                logger.exception("Response polling scheduler tick failed")
            if self._stop_event.is_set():
                break
            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self._interval_seconds,
                )
            except TimeoutError:
                continue
