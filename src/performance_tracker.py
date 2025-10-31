import threading
import time
import psutil
from collections import deque
from typing import Dict, List, Any, Optional
from .logger import get_logger

logger = get_logger(__name__)


class PerformanceTracker:
    """
    Tracks and correlates system resource usage with code execution.
    """

    def __init__(self, sampling_interval: float = 0.5):
        self.sampling_interval = sampling_interval
        self.is_active: bool = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._execution_context: Dict[str, Any] = {}
        self._timeline: deque = deque(maxlen=10000)
        self.process = psutil.Process()
        logger.info(f"PerformanceTracker initialized with sampling interval: {sampling_interval}s")

    def start_tracking(self) -> None:
        """Start the performance monitoring thread."""
        if self.is_active:
            logger.warning("Performance tracking is already active.")
            return

        logger.info("Starting performance tracking.")
        self.is_active = True
        self._stop_event.clear()
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()

    def stop_tracking(self) -> None:
        """Stop the performance monitoring thread."""
        if not self.is_active:
            logger.warning("Performance tracking is not active.")
            return

        logger.info("Stopping performance tracking.")
        self.is_active = False
        self._stop_event.set()
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=2 * self.sampling_interval)
            if self._monitor_thread.is_alive():
                logger.warning("Performance tracking thread did not stop in time.")

    def update_context(self, **kwargs) -> None:
        """Update the current execution context (e.g., active function, line number)."""
        self._execution_context.update(kwargs)

    def _monitor_loop(self) -> None:
        """The main loop for the monitoring thread."""
        while not self._stop_event.is_set():
            start_time = time.perf_counter()
            try:
                timestamp = time.time()
                cpu_percent = self.process.cpu_percent(interval=None)
                memory_info = self.process.memory_info()
                io_counters = self.process.io_counters()

                data_point = {
                    "timestamp": timestamp,
                    "cpu_percent": cpu_percent,
                    "memory_rss": memory_info.rss,
                    "memory_vms": memory_info.vms,
                    "io_read_bytes": io_counters.read_bytes,
                    "io_write_bytes": io_counters.write_bytes,
                    "context": self._execution_context.copy(),
                }
                self._timeline.append(data_point)

                sleep_time = self.sampling_interval - (time.perf_counter() - start_time)
                if sleep_time > 0:
                    self._stop_event.wait(sleep_time)
            except Exception as e:
                logger.error(f"Error in performance monitor loop: {e}")
                self._stop_event.wait(self.sampling_interval)

    def get_data(self) -> List[Dict[str, Any]]:
        """Return the collected performance data as a list."""
        return list(self._timeline)

    def clear_data(self) -> None:
        """Clear the stored performance data and context."""
        self._timeline.clear()
        self._execution_context.clear()
        logger.info("Performance data cleared.")
