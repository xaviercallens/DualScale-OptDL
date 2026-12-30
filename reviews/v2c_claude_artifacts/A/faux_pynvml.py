"""Faux pilote NVML, compteur qui avance. A copier sous le nom pynvml.py dans un dossier du PYTHONPATH."""
import time
_t=time.perf_counter()
def nvmlInit(): pass
def nvmlDeviceGetHandleByIndex(i): return i
def nvmlDeviceGetTotalEnergyConsumption(h): return 1e6+(time.perf_counter()-_t)*3e4
