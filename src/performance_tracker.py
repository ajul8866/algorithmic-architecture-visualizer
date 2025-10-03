"""
Performance monitoring and metrics collection module.

This module provides classes for tracking system performance,
including memory usage, CPU load, and other relevant metrics
during code execution.
"""

import gc
import os
import psutil
import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .config import config
from .logger import get_logger

logger = get_logger(__name__)


@dataclass
class MemorySnapshot:
    """Represents a snapshot of memory usage at a point in time."""
    timestamp: float
    rss: int  # Resident Set Size in bytes
    vms: int  # Virtual Memory Size in bytes
    shared: int  # Shared memory in bytes
    text: int  # Text (code) in bytes
    lib: int  # Library in bytes
    data: int  # Data + stack in bytes
    dirty: int  # Dirty pages in bytes
    percent: float  # Memory percentage

    def as_dict(self) -> Dict[str, float]:
        """Convert snapshot to dictionary."""
        return {
            'timestamp': self.timestamp,
            'rss_mb': round(self.rss / (1024 * 1024), 2),
            'vms_mb': round(self.vms / (1024 * 1024), 2),
            'percent': self.percent,
        }


@dataclass
class CPUSnapshot:
    """Represents a snapshot of CPU usage."""
    timestamp: float
    percent: float
    user_time: float
    system_time: float
    idle_time: float

    def as_dict(self) -> Dict[str, float]:
        """Convert snapshot to dictionary."""
        return {
            'timestamp': self.timestamp,
            'percent': self.percent,
            'user_time': self.user_time,
            'system_time': self.system_time,
            'idle_time': self.idle_time,
        }


class MemoryTracker:
    """Tracks memory usage during code execution."""
    
    def __init__(self, sampling_interval: float = 0.1):
        """Initialize memory tracker.
        
        Args:
            sampling_interval: Interval between memory samples in seconds
        """
        self.sampling_interval = sampling_interval
        self._snapshots: List[MemorySnapshot] = []
        self._tracking = False
        self._tracking_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._process = psutil.Process(os.getpid())
        
        # Set up initial memory baseline
        gc.collect()
        self.baseline_memory = self._get_current_memory()
        
    def _get_current_memory(self) -> MemorySnapshot:
        """Get current memory usage."""
        try:
            memory_info = self._process.memory_info()
            memory_full_info = self._process.memory_full_info()
            memory_percent = self._process.memory_percent()
            
            return MemorySnapshot(
                timestamp=time.time(),
                rss=memory_info.rss,
                vms=memory_info.vms,
                shared=getattr(memory_full_info, 'shared', 0),
                text=getattr(memory_full_info, 'text', 0),
                lib=getattr(memory_full_info, 'lib', 0),
                data=getattr(memory_full_info, 'data', 0),
                dirty=getattr(memory_full_info, 'dirty', 0),
                percent=memory_percent
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            logger.warning(f"Could not access memory info: {e}")
            return None
    
    def _track_memory(self) -> None:
        """Continuously track memory usage."""
        while self._tracking:
            try:
                snapshot = self._get_current_memory()
                if snapshot:
                    with self._lock:
                        self._snapshots.append(snapshot)
                time.sleep(self.sampling_interval)
            except Exception as e:
                logger.error(f"Error tracking memory: {e}")
                break
    
    def start_tracking(self) -> None:
        """Start tracking memory usage."""
        if self._tracking:
            logger.warning("Memory tracking is already active")
            return
            
        self._tracking = True
        self._snapshots.clear()
        self._tracking_thread = threading.Thread(target=self._track_memory, daemon=True)
        self._tracking_thread.start()
        logger.debug("Started memory tracking")
    
    def stop_tracking(self) -> None:
        """Stop tracking memory usage."""
        if not self._tracking:
            return
            
        self._tracking = False
        if self._tracking_thread:
            self._tracking_thread.join(timeout=1.0)
        logger.debug("Stopped memory tracking")
    
    def get_snapshots(self) -> List[MemorySnapshot]:
        """Get all memory snapshots."""
        with self._lock:
            return self._snapshots.copy()
    
    def get_peak_memory(self) -> Optional[MemorySnapshot]:
        """Get the memory snapshot with peak RSS usage."""
        if not self._snapshots:
            return None
        return max(self._snapshots, key=lambda s: s.rss)
    
    def get_memory_increase(self) -> Optional[MemorySnapshot]:
        """Get the total memory increase from baseline."""
        if not self._snapshots or not self.baseline_memory:
            return None
            
        peak = self.get_peak_memory()
        if not peak:
            return None
            
        return MemorySnapshot(
            timestamp=peak.timestamp,
            rss=peak.rss - self.baseline_memory.rss,
            vms=peak.vms - self.baseline_memory.vms,
            shared=peak.shared - self.baseline_memory.shared,
            text=peak.text - self.baseline_memory.text,
            lib=peak.lib - self.baseline_memory.lib,
            data=peak.data - self.baseline_memory.data,
            dirty=peak.dirty - self.baseline_memory.dirty,
            percent=peak.percent - self.baseline_memory.percent
        )


class PerformanceTracker:
    """Main performance tracking orchestrator."""
    
    def __init__(self):
        """Initialize performance tracker."""
        self.memory_tracker = MemoryTracker(
            sampling_interval=config.get('performance.memory_sampling_interval', 0.1)
        )
        self._cpu_snapshots: List[CPUSnapshot] = []
        self._function_metrics: Dict[str, Dict] = defaultdict(lambda: {
            'calls': 0,
            'total_time': 0.0,
            'avg_time': 0.0,
            'max_time': 0.0,
            'min_time': float('inf'),
            'memory_before': 0,
            'memory_after': 0,
            'memory_peak': 0
        })
        self._tracking = False
        
    def start_tracking(self) -> None:
        """Start performance tracking."""
        if self._tracking:
            logger.warning("Performance tracking is already active")
            return
            
        self._tracking = True
        self.memory_tracker.start_tracking()
        logger.info("Started performance tracking")
    
    def stop_tracking(self) -> None:
        """Stop performance tracking."""
        if not self._tracking:
            return
            
        self._tracking = False
        self.memory_tracker.stop_tracking()
        logger.info("Stopped performance tracking")
    
    def record_function_entry(self, func_name: str) -> None:
        """Record function entry for metrics."""
        if not self._tracking:
            return
            
        metrics = self._function_metrics[func_name]
        metrics['calls'] += 1
        metrics['start_time'] = time.time()
        
        # Record memory before function call
        memory_before = self.memory_tracker._get_current_memory()
        if memory_before:
            metrics['memory_before'] = memory_before.rss
    
    def record_function_exit(self, func_name: str) -> None:
        """Record function exit and calculate metrics."""
        if not self._tracking:
            return
            
        metrics = self._function_metrics[func_name]
        if 'start_time' not in metrics:
            return
            
        execution_time = time.time() - metrics['start_time']
        metrics['total_time'] += execution_time
        metrics['avg_time'] = metrics['total_time'] / metrics['calls']
        metrics['max_time'] = max(metrics['max_time'], execution_time)
        metrics['min_time'] = min(metrics['min_time'], execution_time)
        
        # Record memory after function call
        memory_after = self.memory_tracker._get_current_memory()
        if memory_after:
            metrics['memory_after'] = memory_after.rss
            # Track peak memory for this function
            metrics['memory_peak'] = max(
                metrics['memory_peak'],
                memory_after.rss - metrics['memory_before']
            )
    
    def get_function_metrics(self) -> Dict[str, Dict]:
        """Get all function performance metrics."""
        # Convert defaultdict to regular dict and clean up
        return {
            name: {
                'calls': metrics['calls'],
                'total_time': round(metrics['total_time'], 6),
                'avg_time': round(metrics['avg_time'], 6),
                'max_time': round(metrics['max_time'], 6),
                'min_time': round(metrics['min_time'], 6) if metrics['min_time'] != float('inf') else 0,
                'memory_peak_mb': round(metrics['memory_peak'] / (1024 * 1024), 2)
            }
            for name, metrics in self._function_metrics.items()
            if metrics['calls'] > 0
        }
    
    def get_performance_summary(self) -> Dict:
        """Get a summary of all performance data."""
        memory_snapshots = self.memory_tracker.get_snapshots()
        peak_memory = self.memory_tracker.get_peak_memory()
        memory_increase = self.memory_tracker.get_memory_increase()
        
        return {
            'memory': {
                'snapshots': [s.as_dict() for s in memory_snapshots],
                'peak_mb': round(peak_memory.rss / (1024 * 1024), 2) if peak_memory else 0,
                'increase_mb': round(memory_increase.rss / (1024 * 1024), 2) if memory_increase else 0
            },
            'functions': self.get_function_metrics(),
            'tracking_duration': memory_snapshots[-1].timestamp - memory_snapshots[0].timestamp if len(memory_snapshots) > 1 else 0
        }
    
    def reset(self) -> None:
        """Reset all tracking data."""
        self.memory_tracker._snapshots.clear()
        self._cpu_snapshots.clear()
        self._function_metrics.clear()
        self._tracking = False
