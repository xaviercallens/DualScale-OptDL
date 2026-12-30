"""Consigne A / WP2. usage: PYTHONPATH=<faux nvml> wp2_nvml.py <worktree>"""
import sys,dataclasses; sys.path.insert(0,sys.argv[1])
from pathlib import Path
from experiments.wp2_grokking_occam_probe.energy_meter import *
b=HardwareCounterBackend(rapl_root=Path("/absent")); r=EnergyMeter(backend=b).measure(lambda:sum(range(10**6)))
print("recu, compteur par defaut sans RAPL :",dataclasses.asdict(r)); print("champs du recu :",[f.name for f in dataclasses.fields(r)]); print("active_backends :",getattr(b,"active_backends","(absent)"))
from experiments.wp2_grokking_occam_probe.run_wp2_study import _run_negative_controls
print("controles negatifs de l'etude :",_run_negative_controls())
