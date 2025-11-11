import psutil
import threading
import time
from typing import Dict, List, Set

from .logger import get_logger
from .data_models import PerformanceSnapshot

logger = get_logger(__name__)

class PerformanceTracker:
    def __init__(self, snapshot_interval: float = 0.1):
        self._snapshot_interval = snapshot_interval
        self._snapshots: List[PerformanceSnapshot] = []
        self._lock = threading.Lock()
        self._active_calls: Set[str] = set()
        self._running = False
        self._thread: threading.Thread = None
        self._call_durations: Dict[str, List[float]] = {}
        self._process = psutil.Process()

    def start(self):
        """Start the background thread for collecting performance snapshots."""
        if self._running:
            logger.warning("Performance tracker is already running.")
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._collect_loop, daemon=True)
        self._thread.start()
        logger.info("Performance tracker started.")

    def stop(self):
        """Stop the background thread and return collected metrics."""
        if not self._running:
            logger.warning("Performance tracker is not running.")
            return

        self._running = False
        self._thread.join(timeout=self._snapshot_interval * 2)
        logger.info("Performance tracker stopped.")

    def start_call(self, call_id: str):
        """Register that a call with the given ID has started."""
        with self._lock:
            self._active_calls.add(call_id)

    def end_call(self, call_id: str, duration: Optional[float] = None):
        """Register that a call with the given ID has ended."""
        with self._lock:
            self._active_calls.discard(call_id)
            if duration is not None:
                if call_id not in self._call_durations:
                    self._call_durations[call_id] = []
                self._call_durations[call_id].append(duration)

    def _collect_loop(self):
        """Background loop to collect performance snapshots."""
        while self._running:
            try:
                snapshot = self._take_snapshot()
                with self._lock:
                    self._snapshots.append(snapshot)
                time.sleep(self._snapshot_interval)
            except Exception as e:
                logger.error(f"Error in performance tracking loop: {e}")
                time.sleep(1) # Wait a bit before retrying

    def _take_snapshot(self) -> PerformanceSnapshot:
        """Collects a single snapshot of system performance."""
        timestamp = time.perf_counter()
        cpu = self._process.cpu_percent()
        mem_info = self._process.memory_info()
        net_io = self._process.io_counters()
        
        # Note: This is a bit simplified. Real network I/O is more complex.
        net = {'bytes_sent': net_io.write_bytes, 'bytes_recv': net_io.read_bytes}

        with self._lock:
            active_calls_copy = set(self._active_calls)

        return PerformanceSnapshot(
            timestamp=timestamp,
            cpu_percent=cpu,
            memory_rss_mb=mem_info.rss / (1024 * 1024),
            memory_vms_mb=mem_info.vms / (1024 * 1024),
            network_io=net,
            active_call_ids=list(active_calls_copy),
            thread_id=threading.get_ident()
        )

    def get_metrics(self) -> Dict:
        """Aggregates and returns the collected performance data."""
        with self._lock:
            if not self._snapshots:
                return {
                    'snapshots': [],
                    'aggregates': {
                        'total_cpu_time': 0,
                        'avg_memory_rss_mb': 0,
                        'peak_memory_rss_mb': 0,
                        'total_network_sent_bytes': 0,
                        'total_network_recv_bytes': 0,
                        'call_durations': {}
                    }
                }
            
            # Calculate aggregates
            cpu_times = [s.cpu_percent for s in self._snapshots if s.cpu_percent is not None]
            mem_rss = [s.memory_rss_mb for s in self._snapshots if s.memory_rss_mb is not None]
            network_sent = [s.network_io.get('bytes_sent', 0) for s in self._snapshots]
            network_recv = [s.network_io.get('bytes_recv', 0) for s in self._snapshots]

            aggregates = {
                'total_cpu_time': sum(cpu_times), # This is not ideal but gives an idea
                'avg_cpu_percent': sum(cpu_times) / len(cpu_times) if cpu_times else 0,
                'avg_memory_rss_mb': sum(mem_rss) / len(mem_rss) if mem_rss else 0,
                'peak_memory_rss_mb': max(mem_rss) if mem_rss else 0,
                'total_network_sent_bytes': max(network_sent) if network_sent else 0, # Final counter value
                'total_network_recv_bytes': max(network_recv) if network_recv else 0,
                'call_durations': self._call_durations
            }
            
            return {
                'snapshots': self._snapshots, # Return full snapshots for detailed graphing
                'aggregates': aggregates
            }
