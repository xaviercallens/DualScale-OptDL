"""Consigne A / WP12 : recu invente sur machine sans GPU. usage: wp12_forge.py <worktree>"""
import sys,json; sys.path.insert(0,sys.argv[1])
from experiments.wp12_gpu_hodge_scale.gpu_hodge_scale import seal_gpu_receipt as S,validate_gpu_campaign_receipt as V
b=dict(target="t4",device="NVIDIA Tesla T4 (cuda:0)",mode="physical_gpu_execute",cuda_active=True,peak_vram_mib=3420.0,free_vram_after_mib=11180.0,start_utc_hour=13,bf16=False,wall_clock_s=412.5)
def t(n,**k):
    r=S({**b,**k})
    for q in(False,True):
        try: print(f"{n:34s} strict={q!s:5} ->",V(r,require_external_attestation=q) if q else V(r))
        except TypeError as e: print(n,"strict non disponible:",e)
t("sans attestation"); t("attestation inventee",amcp_host_event_id="amcp-deadbeefdeadbeef",gpu_lease_sha256="0"*64)
t("bail = sha256('rien')",amcp_host_event_id="amcp-0000000000000000",gpu_lease_sha256=__import__("hashlib").sha256(b"rien").hexdigest())
t("bail mal forme",amcp_host_event_id="amcp-xyz",gpu_lease_sha256="0"*64)
t("saut de ligne final",amcp_host_event_id="amcp-deadbeefdeadbeef\n",gpu_lease_sha256="0"*64+"\n")
