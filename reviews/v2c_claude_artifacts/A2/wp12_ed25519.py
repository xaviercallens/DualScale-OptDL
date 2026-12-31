"""PR 64 : signature WP12. usage: <arbre>"""
import sys; sys.path.insert(0,sys.argv[1])
import experiments.wp12_gpu_hodge_scale.gpu_hodge_scale as g
R=[("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",""),("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb","72"),("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7","af82")]
S=["e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b","92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00","6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a"]
print("RFC 8032 1-3 :",[g._ed25519_derive_and_sign(bytes.fromhex(k),bytes.fromhex(m))[1]==s for (k,m),s in zip(R,S)])
base=dict(target="t4",device="NVIDIA Tesla T4 (cuda:0)",mode="physical_gpu_execute",cuda_active=True,peak_vram_mib=3420.0,free_vram_after_mib=11180.0,start_utc_hour=13,bf16=False,wall_clock_s=412.5,git_commit="b"*40,gpu_lease_sha256="a"*64)
def go(name,seed=b"\7"*32,trust=None,ex=1500,ev="amcp-0123456789abcdef",leases=None,commit_sig=None):
    r=g.seal_gpu_receipt({**base,"amcp_host_event_id":ev,"exec_utc":ex}); pk,sig=g._ed25519_derive_and_sign(seed,f"{r['self_seal_sha256']}:{commit_sig or 'b'*40}:{ev}:{'a'*64}".encode())
    L=leases if leases is not None else {ev:{"lease_sha256":"a"*64,"start_utc":1000,"end_utc":2000,"consumed":False}}
    f=lambda:g.validate_gpu_campaign_receipt({**r,"host_ed25519_sig_hex":sig},require_external_attestation=True,trusted_host_leases=L,trusted_host_pubkey_hex=trust or pk)
    print(f"{name:44s}",[(x["verified"],x["attestation_tier"]) for x in (f(),f())]); return pk
pk=go("signature valide, presentee deux fois"); go("autre cle que la cle de confiance",seed=b"\x08"*32,trust=pk)
go("hors fenetre du bail",ex=5000); go("commit signe different",commit_sig="c"*40); go("bail sans bornes",leases={"amcp-0123456789abcdef":{"lease_sha256":"a"*64}})
go("exec_utc=1500 (00h25) mais start_utc_hour=13")
