import asyncio
import threading

import pytest

from chatpair.services.response_scheduler import ResponsePollingScheduler


def test_scheduler_runs_repeated_ticks_and_stops_cleanly():
    async def scenario():
        calls = 0
        second_tick = threading.Event()

        def tick():
            nonlocal calls
            calls += 1
            if calls >= 2:
                second_tick.set()

        scheduler = ResponsePollingScheduler(tick, interval_seconds=0.01)
        await scheduler.start()
        try:
            assert await asyncio.wait_for(asyncio.to_thread(second_tick.wait), timeout=2.0)
        finally:
            await scheduler.stop()
        stopped_calls = calls

        assert stopped_calls >= 2
        assert calls == stopped_calls
        assert not scheduler.running

    asyncio.run(scenario())


def test_scheduler_continues_after_tick_error():
    async def scenario():
        calls = 0
        second_tick = threading.Event()

        def tick():
            nonlocal calls
            calls += 1
            if calls == 1:
                raise RuntimeError("simulated adapter failure")
            second_tick.set()

        scheduler = ResponsePollingScheduler(tick, interval_seconds=0.01)
        await scheduler.start()
        try:
            await asyncio.wait_for(asyncio.to_thread(second_tick.wait), timeout=2.0)
        finally:
            await scheduler.stop()

        assert calls >= 2
        assert not scheduler.running

    asyncio.run(scenario())


def test_scheduler_stop_waits_for_active_tick():
    async def scenario():
        entered = threading.Event()
        release = threading.Event()
        finished = threading.Event()

        def tick():
            entered.set()
            release.wait(timeout=2.0)
            finished.set()

        scheduler = ResponsePollingScheduler(tick, interval_seconds=1.0)
        await scheduler.start()
        assert await asyncio.wait_for(asyncio.to_thread(entered.wait), timeout=1.0)
        stopping = asyncio.create_task(scheduler.stop())
        await asyncio.sleep(0.01)
        assert not stopping.done()
        release.set()
        await asyncio.wait_for(stopping, timeout=1.0)
        assert finished.is_set()
        assert not scheduler.running

    asyncio.run(scenario())


@pytest.mark.parametrize("interval", [0, -1, True, "1"])
def test_scheduler_rejects_invalid_interval(interval):
    with pytest.raises(ValueError, match="interval_seconds must be positive"):
        ResponsePollingScheduler(lambda: None, interval_seconds=interval)
