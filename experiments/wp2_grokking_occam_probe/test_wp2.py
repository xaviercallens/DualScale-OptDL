"""Unit and reproducibility tests for WP2 (`DSDL-WP2-01`)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp2_grokking_occam_probe.dualscale_svd import (
    EF21E8Compressor,
    dualscale_filter_lora,
    quantize_e8,
    quantize_z8,
)
from experiments.wp2_grokking_occam_probe.energy_meter import (
    CalibratedCounterStream,
    EnergyMeter,
    HardwareCounterBackend,
    williams_ab_ba_summary,
)
from experiments.wp2_grokking_occam_probe.ggn_slq_probe import estimate_ggn_occam_slq
from experiments.wp2_grokking_occam_probe.local_shapley_energy import allocate_shapley_energy
from experiments.wp2_grokking_occam_probe.qlora_vram_estimate import estimate_vram
from experiments.wp2_grokking_occam_probe.run_wp2_study import run_study


class WP2Tests(unittest.TestCase):
    def test_vram_within_rtx2070_hard_cap(self) -> None:
        rep = estimate_vram()
        self.assertTrue(rep.within_hard_cap)
        self.assertLessEqual(rep.estimated_peak_mib, 6500.0)
        self.assertGreater(rep.safety_margin_vs_device_mib, 1500.0)

    def test_nc1_dualscale_svd_zero_sigma_is_identity(self) -> None:
        rng = np.random.default_rng(20261228)
        b0 = rng.standard_normal((40, 12))
        a0 = rng.standard_normal((12, 30))
        b1, a1, s_filt = dualscale_filter_lora(b0, a0, sigma=0.0)
        self.assertEqual(s_filt.shape, (12,))
        self.assertLessEqual(float(np.max(np.abs((b0 @ a0) - (b1 @ a1)))), 1e-12)

    def test_e8_beats_z8_near_conway_sloane_and_dynamic_ef21_contracts(self) -> None:
        rng = np.random.default_rng(20261228)
        x = rng.normal(0.0, 0.75, size=(512, 8))
        mse_e8 = float(np.mean((x - quantize_e8(x, scale=0.35)) ** 2))
        mse_z8 = float(np.mean((x - quantize_z8(x, scale=0.35)) ** 2))
        # Conway-Sloane exact ratio G(E8)/G(Z8) = 929/1080 ≈ 0.8602 < 1.0
        self.assertLess(mse_e8, 0.90 * mse_z8)

        comp = EF21E8Compressor(shape=x.shape, scale=0.85, rotation_seed=20261228, dynamic_rms_scale=True)
        e1 = float(np.mean((x - comp.step(x)) ** 2))
        for _ in range(3):
            comp.step(x)
        e5 = float(np.mean((x - comp.step(x)) ** 2))
        self.assertLess(e5, 0.05 * e1)

    def test_ggn_slq_matches_diagonal_spd_spectrum(self) -> None:
        diag = np.linspace(0.5, 4.0, 32, dtype=np.float64)
        eps = 1e-3
        exact_half_logdet = 0.5 * float(np.sum(np.log(diag + eps)))
        rep = estimate_ggn_occam_slq(
            lambda v: diag * v,
            dim=32,
            epsilon=eps,
            num_probes=8,
            lanczos_steps=16,
            seed=20261228,
        )
        self.assertAlmostEqual(rep.lambda_max, 4.0, delta=0.15)
        self.assertAlmostEqual(rep.half_log_det, exact_half_logdet, delta=1.5)

    def test_nc2_shapley_monotone_ratchet_excludes_poisoned_peer(self) -> None:
        target = np.array([1.0, -1.0, 0.5, -0.5], dtype=np.float64)
        alloc = allocate_shapley_energy(
            peer_deltas=[0.95 * target, -2.5 * target],
            peer_joules=[5.0, 5.0],
            val_loss_fn=lambda d: float(np.sum((d - target) ** 2)),
        )
        self.assertGreater(alloc.weights[0], 0.99)
        self.assertEqual(alloc.weights[1], 0.0)
        self.assertIn(1, alloc.excluded_peers)

    def test_nc3_energy_meter_fails_closed_without_counters(self) -> None:
        backend_none = HardwareCounterBackend(rapl_root=Path("/nonexistent_rapl"), enable_nvml=False)
        self.assertEqual(backend_none.active_backends, ())
        meter = EnergyMeter(backend=backend_none)
        rec = meter.measure(lambda: None)
        self.assertEqual(rec.status, "UNMEASURED")
        self.assertIsNone(rec.joules)

        # Simulate GPU-driver host without RAPL (Claude Code V2 node1 scenario: NVML active, RAPL absent)
        class _FakeNvml:
            def __init__(self) -> None:
                self.mj = 10_000.0

            def nvmlDeviceGetTotalEnergyConsumption(self, _handle: object) -> float:
                return self.mj

        fake_nvml = _FakeNvml()
        backend_nvml = HardwareCounterBackend(rapl_root=Path("/nonexistent_rapl"), enable_nvml=False)
        backend_nvml._nvml_handle = (fake_nvml, "gpu0")
        self.assertEqual(backend_nvml.active_backends, ("nvml",))
        rec_gpu = EnergyMeter(backend=backend_nvml).measure(lambda: setattr(fake_nvml, "mj", 12_500.0))
        self.assertEqual(rec_gpu.status, "MEASURED")
        self.assertEqual(rec_gpu.sources, ("nvml",))
        self.assertIn("nvml", rec_gpu.note)
        self.assertAlmostEqual(float(rec_gpu.joules or 0.0), 2.5, places=9)

        stream = CalibratedCounterStream()
        cal_meter = EnergyMeter(backend=stream)
        summary = williams_ab_ba_summary(
            cal_meter,
            arm_a=lambda: stream.advance(25.0),
            arm_b=lambda: stream.advance(25.2),
            blocks=2,
        )
        self.assertEqual(summary["status"], "MEASURED")
        self.assertTrue(summary["aa_pass_3pct"])

    def test_study_receipt_is_bit_identical_and_preserves_unedited_verdicts(self) -> None:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            run_study(Path(d1))
            run_study(Path(d2))
            b1 = (Path(d1) / "results" / "wp2_receipt.json").read_bytes()
            b2 = (Path(d2) / "results" / "wp2_receipt.json").read_bytes()
            self.assertEqual(hashlib.sha256(b1).hexdigest(), hashlib.sha256(b2).hexdigest())
            data = json.loads(b1.decode("utf-8"))
            hv = data["hypotheses_verdict"]
            self.assertTrue(hv["H1_WP2_VRAM"])
            self.assertTrue(hv["H2_WP2_DualScale_GGN"])
            # H3 pre-registered <= 0.85 threshold honestly fails against Conway-Sloane 929/1080 = 0.8602
            self.assertFalse(hv["H3_WP2_E8_Quantizer"])
            self.assertTrue(hv["H4_WP2_FailClosed_Energy"])
            self.assertTrue(hv["all_negative_controls"])
            self.assertFalse(hv["kill_criterion_triggered"])


if __name__ == "__main__":
    unittest.main()
