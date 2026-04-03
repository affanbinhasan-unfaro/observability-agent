import asyncio
import time
from typing import Any

from mock_app.chaos import get_chaos_state


class ScenarioManager:
    def __init__(self) -> None:
        self._current_scenario: str | None = None
        self._start_time: float = 0.0
        self._running = False

    def start_scenario(self, name: str) -> None:
        self._current_scenario = name
        self._start_time = time.monotonic()
        self._running = True

    def stop_scenario(self) -> None:
        self._current_scenario = None
        self._running = False
        get_chaos_state().overrides = {}

    def get_current_overrides(self) -> dict[str, Any]:
        return get_chaos_state().overrides.copy()

    def tick(self) -> None:
        if not self._running or self._current_scenario is None:
            return
        elapsed = time.monotonic() - self._start_time
        overrides: dict[str, Any] = {}

        if self._current_scenario == "database_pool_exhaustion":
            # Over 2 min error rate goes from normal to 80%, then resets
            if elapsed < 120:
                rate = 0.15 + (0.65 * elapsed / 120)
                overrides = {"error_rate": rate}
            else:
                self.stop_scenario()
                return

        elif self._current_scenario == "memory_leak":
            # Over 5 min, max_delay increases from 200ms to 8000ms
            if elapsed < 300:
                max_delay = int(200 + (7800 * elapsed / 300))
                overrides = {"slow_rate": 1.0, "max_delay_ms": max_delay}
            else:
                self.stop_scenario()
                return

        elif self._current_scenario == "cascading_failure":
            # 60% error rate for 30 seconds
            if elapsed < 30:
                overrides = {"error_rate": 0.60}
            else:
                self.stop_scenario()
                return

        elif self._current_scenario == "deployment_spike":
            if elapsed < 30:
                overrides = {"error_rate": 0.90}
            elif elapsed < 150:
                overrides = {"error_rate": 0.05}
            else:
                self.stop_scenario()
                return

        get_chaos_state().overrides = overrides

    @property
    def current_scenario(self) -> str | None:
        return self._current_scenario


scenario_manager = ScenarioManager()


async def scenario_tick_loop() -> None:
    while True:
        scenario_manager.tick()
        await asyncio.sleep(1)
