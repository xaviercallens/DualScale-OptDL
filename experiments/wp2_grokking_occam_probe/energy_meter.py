"""Fail-closed GPU (NVML) and CPU/DRAM (Linux RAPL) energy telemetry + Williams AB/BA crossover.

Design invariants (`docs/IMPLEMENTATION_PLAN.md` §4.2.1):
  - Reads cumulative hardware energy counters when available (`nvmlDeviceGetTotalEnergyConsumption`
    in mJ and `/sys/class/powercap/intel-rapl/intel-rapl:*/energy_uj` with `max_energy_range_uj`
    wraparound correction).
  - FAIL-CLOSED: if neither NVML nor RAPL counters are readable, returns `status="UNMEASURED"`
    and `joules=None`. Never estimates energy via `TDP * wall_time`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import time
from typing import Callable, Protocol


class CounterBackend(Protocol):
    """Abstract cumulative hardware energy counter source (in Joules)."""

    def read_cumulative_joules(self) -> float | None:
        return None


class HardwareCounterBackend:
    """Probes physical NVML GPU and Linux `/sys/class/powercap/intel-rapl` counters."""

    def __init__(
        self,
        rapl_root: Path = Path("/sys/class/powercap/intel-rapl"),
        *,
        enable_nvml: bool = True,
    ) -> None:
        self._rapl_root = rapl_root
        self._rapl_domains: list[tuple[Path, float]] = []
        self._rapl_prev: dict[Path, float] = {}
        self._rapl_wraps: dict[Path, int] = {}
        self._nvml_handle = None
        self._init_rapl()
        if enable_nvml:
            self._init_nvml()

    @property
    def active_backends(self) -> tuple[str, ...]:
        out: list[str] = []
        if self._rapl_domains:
            out.append("rapl")
        if self._nvml_handle is not None:
            out.append("nvml")
        return tuple(out)

    def _init_rapl(self) -> None:
        if not self._rapl_root.is_dir():
            return
        for dom in sorted(self._rapl_root.glob("intel-rapl:*")):
            e_file = dom / "energy_uj"
            m_file = dom / "max_energy_range_uj"
            if e_file.is_file() and m_file.is_file():
                try:
                    val = float(e_file.read_text(encoding="utf-8").strip())
                    max_r = float(m_file.read_text(encoding="utf-8").strip())
                    if max_r > 0:
                        self._rapl_domains.append((e_file, max_r))
                        self._rapl_prev[e_file] = val
                        self._rapl_wraps[e_file] = 0
                except OSError:
                    continue

    def _init_nvml(self) -> None:
        try:
            import pynvml  # type: ignore[import-not-found]

            pynvml.nvmlInit()
            handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            _ = pynvml.nvmlDeviceGetTotalEnergyConsumption(handle)
            self._nvml_handle = (pynvml, handle)
        except Exception:
            self._nvml_handle = None

    def read_cumulative_joules(self) -> float | None:
        if not self._rapl_domains and self._nvml_handle is None:
            return None
        total_j = 0.0
        for e_file, max_r in self._rapl_domains:
            try:
                cur = float(e_file.read_text(encoding="utf-8").strip())
            except OSError:
                return None
            if cur < self._rapl_prev[e_file]:
                self._rapl_wraps[e_file] += 1
            self._rapl_prev[e_file] = cur
            total_j += (self._rapl_wraps[e_file] * max_r + cur) * 1e-6
        if self._nvml_handle is not None:
            pynvml, handle = self._nvml_handle
            try:
                mj = float(pynvml.nvmlDeviceGetTotalEnergyConsumption(handle))
            except Exception:
                return None
            total_j += mj * 1e-3
        return total_j


class CalibratedCounterStream:
    """Deterministic counter stream used ONLY for unit testing Williams AB/BA A/A calibration."""

    def __init__(self) -> None:
        self._cum_joules = 100.0

    def advance(self, delta_joules: float) -> None:
        if delta_joules < 0:
            raise ValueError("Cumulative energy counter cannot decrease without wraparound")
        self._cum_joules += delta_joules

    def read_cumulative_joules(self) -> float | None:
        return self._cum_joules


@dataclass(frozen=True)
class EnergyReceipt:
    status: str  # "MEASURED" | "UNMEASURED"
    joules: float | None
    wall_seconds: float
    note: str
    sources: tuple[str, ...] = ()


class EnergyMeter:
    """Fail-closed context/callable wrapper for hardware energy accounting."""

    def __init__(self, backend: CounterBackend | None = None) -> None:
        self._backend: CounterBackend = backend if backend is not None else HardwareCounterBackend()

    def measure(self, fn: Callable[[], None]) -> EnergyReceipt:
        srcs = tuple(getattr(self._backend, "active_backends", ()))
        e0 = self._backend.read_cumulative_joules()
        t0 = time.perf_counter()
        fn()
        dt = time.perf_counter() - t0
        e1 = self._backend.read_cumulative_joules()
        if e0 is None or e1 is None or e1 < e0:
            return EnergyReceipt(
                status="UNMEASURED",
                joules=None,
                wall_seconds=dt,
                note="Fail-closed: physical NVML/RAPL counters unavailable (no TDP*wall_time estimate allowed)",
                sources=(),
            )
        return EnergyReceipt(
            status="MEASURED",
            joules=e1 - e0,
            wall_seconds=dt,
            note=f"Cumulative counter delta ({'+'.join(srcs)})" if srcs else "Cumulative counter delta",
            sources=srcs,
        )


def williams_ab_ba_summary(
    meter: EnergyMeter,
    arm_a: Callable[[], None],
    arm_b: Callable[[], None],
    blocks: int = 4,
) -> dict[str, object]:
    """Run balanced Williams AB/BA crossover blocks to cancel linear thermal drift."""
    a_joules: list[float] = []
    b_joules: list[float] = []
    for blk in range(blocks):
        order = (("A", arm_a), ("B", arm_b)) if blk % 2 == 0 else (("B", arm_b), ("A", arm_a))
        for label, fn in order:
            rec = meter.measure(fn)
            if rec.status != "MEASURED" or rec.joules is None:
                return {
                    "status": "UNMEASURED",
                    "blocks": blocks,
                    "mean_joules_a": None,
                    "mean_joules_b": None,
                    "relative_diff": None,
                }
            if label == "A":
                a_joules.append(rec.joules)
            else:
                b_joules.append(rec.joules)

    mean_a = sum(a_joules) / len(a_joules)
    mean_b = sum(b_joules) / len(b_joules)
    rel_diff = abs(mean_a - mean_b) / max(mean_a, 1e-12)
    return {
        "status": "MEASURED",
        "blocks": blocks,
        "mean_joules_a": mean_a,
        "mean_joules_b": mean_b,
        "relative_diff": rel_diff,
        "aa_pass_3pct": rel_diff <= 0.03,
    }
