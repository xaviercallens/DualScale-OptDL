"""Fail-closed public dataset loader with $HF_TOKEN / $ZENODO_TOKEN auth and pinned SHA-256 verification.

Security & Elenchus v2.0 invariants:
  1. Never prints, logs, returns, or persists the value of `$HF_TOKEN` or `$ZENODO_TOKEN`;
     attaches `Authorization: Bearer <token>` only on matching allowed domains (`huggingface.co`
     for `HF_TOKEN`, `zenodo.org` for `ZENODO_TOKEN`), and records only boolean `auth_env_present`.
  2. Graceful public HTTPS fallback when environment tokens are unset (so public GitHub Actions CI
     replays identically without secrets).
  3. Plain-text ASCII formats only (zero `pickle` deserialization).
  4. Fail-closed verification of exact byte length and 64-hex SHA-256 digest on BOTH fresh downloads
     and local cache hits (`DatasetIntegrityError` on any mismatch).
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request


class DatasetIntegrityError(RuntimeError):
    """Raised fail-closed whenever a public dataset byte count or SHA-256 digest mismatches."""


@dataclass(frozen=True)
class PublicDatasetSpec:
    key: str
    provider: str  # "huggingface" | "zenodo" | "stanford_gset"
    url: str
    expected_bytes: int
    expected_sha256: str
    license_id: str
    citation: str
    auth_env_var: str | None = None


@dataclass(frozen=True)
class VerifiedDatasetPayload:
    spec: PublicDatasetSpec
    local_path: Path
    raw_bytes: bytes
    actual_sha256: str
    from_cache: bool
    auth_env_present: bool

    def decode_utf8(self) -> str:
        return self.raw_bytes.decode("utf-8")


_HF_ISING_BASE = (
    "https://huggingface.co/datasets/SecureFinAI-Lab/Ising_Model_Instances/resolve/main/data/2D/Classic/BCQS"
)

_BCQS16_PINNED: tuple[tuple[int, int, str], ...] = (
    (0, 417, "2e26ef190e365126a8f6b7a55b35294de8206b9058b6cb834b79548d037d4b0d"),
    (1, 391, "f3acf414bf652766f6d54ba316c1c6cbc3ac05a4816b2dee3b403bb874fe5d52"),
    (2, 422, "d9118b6397cf1430d90fe81efb12c7b746b519bf375d40c94502363155c0fc99"),
    (3, 412, "0e8345b0bbb6c461fa263807d86af1748435ca11762e2f7494859b6cef35968e"),
    (4, 408, "fe6c0d49dd938e22afcb4b75cf6fb6f31a9039a6e66fe1345fc6d84813b1746a"),
    (5, 408, "d86357895cb46fc8c92f84ba66153f116c954965b9fbc1a6e5690c45224b3a93"),
    (6, 399, "af0de5e9a236f7623eeb644f490df95e81bb015604d3aac9a51b3fe21ec7b271"),
    (7, 403, "01aef29525c81e4c12916be726879f6820218bf2d9a740c9b2b8b465932b1613"),
    (8, 424, "7f0baaba54e89605a024aa31035f66577d27ebccfbdce32effd4986fd24390b6"),
    (9, 412, "789ceb157c419b06aa22fc6a53c563ab2e8f8d2c5c7319a28270e74082510a4f"),
)

_BCQS36_PINNED: tuple[tuple[int, int, str], ...] = (
    (0, 1005, "0d5787a85308fcec96d64b64fbac993701bd4c5b087d50ea6eb89ecc081f7d46"),
    (1, 963, "6c7ee50e21ddfcc48eb06cf52f4d33f5e728b23cd967389edd016744e36b4eff"),
    (2, 1008, "826db71a885c0f8fb31a599bab25bdeef05b17651108b956f9f26ba2bd8da699"),
    (3, 1007, "64fc41f740d950c9c47480e424c82c8fa92bd8307fd566c71368bc41e4cc9a60"),
    (4, 1005, "bf0d63bc6e3de84f3a6158a4061172cb175d32cc8295c286655e9432e6756926"),
    (5, 992, "7e3c1ea3e570d932c48289008aec2895599eca34e8d7c398b6e2c1964ba7527d"),
    (6, 996, "fb3e6dcce259301a0a9b9f9f06c2bb1260f3ed615bff99fbf86f84be345961d7"),
    (7, 979, "b3add0bbc252d841c3cdb06ac7471f4be3a7297323c8b0907e824b56891443d0"),
    (8, 1025, "0d5ad848cca0f4b5a487cd66c097b38a36ba09315b523d9639708191444e76c9"),
    (9, 1007, "e868fa81638ebe2be0e0a657d21b0ac8d92596a20c35a225247ee0af85cfc26e"),
)


def _build_manifest() -> dict[str, PublicDatasetSpec]:
    specs: list[PublicDatasetSpec] = [
        PublicDatasetSpec(
            key="hf_optdigits",
            provider="huggingface",
            url="https://huggingface.co/datasets/mstz/optdigits/resolve/main/optdigits.data",
            expected_bytes=563639,
            expected_sha256="e1b683cc211604fe8fd8c4417e6a69f31380e0c61d4af22e93cc21e9257ffedd",
            license_id="CC-BY-4.0 (UCI ML Repository / mstz HF mirror)",
            citation="Alpaydin & Kaynak (1998), UCI Optical Recognition of Handwritten Digits",
            auth_env_var="HF_TOKEN",
        ),
        PublicDatasetSpec(
            key="zenodo_thomson_5000",
            provider="zenodo",
            url="https://zenodo.org/api/records/22748040/files/5000.txt/content",
            expected_bytes=357499,
            expected_sha256="efa3ea70df74888aa1b276291f67990b78016bc1fb9d759cf773bd9b3a8ba448",
            license_id="CC-BY-4.0",
            citation="Lavrov & Nikonov (Zenodo DOI 10.5281/zenodo.22748040), Thomson Problem on S^2 N=5000",
            auth_env_var="ZENODO_TOKEN",
        ),
        PublicDatasetSpec(
            key="stanford_gset_g14",
            provider="stanford_gset",
            url="https://web.stanford.edu/~yyye/yyye/Gset/G14",
            expected_bytes=43043,
            expected_sha256="dc769b978a40d458f693d5bd2cf8b8cceabd430b8e976204746696179c3d5945",
            license_id="Public Academic Benchmark (Stanford / Helmberg & Rendl 2000)",
            citation="Helmberg & Rendl (2000) / Ye Stanford Gset G14 (|V|=800, |E|=4694, best-known cut 3064)",
            auth_env_var=None,
        ),
    ]
    for seed_idx, n_bytes, digest in _BCQS16_PINNED:
        specs.append(
            PublicDatasetSpec(
                key=f"hf_ising_bcqs16_seed{seed_idx}",
                provider="huggingface",
                url=f"{_HF_ISING_BASE}/16/N16_seed{seed_idx}.txt",
                expected_bytes=n_bytes,
                expected_sha256=digest,
                license_id="OpenMDW-1.0",
                citation=f"SecureFinAI-Lab/Ising_Model_Instances 2D Classic BCQS N=16 seed={seed_idx}",
                auth_env_var="HF_TOKEN",
            )
        )
    for seed_idx, n_bytes, digest in _BCQS36_PINNED:
        specs.append(
            PublicDatasetSpec(
                key=f"hf_ising_bcqs36_seed{seed_idx}",
                provider="huggingface",
                url=f"{_HF_ISING_BASE}/36/N36_seed{seed_idx}.txt",
                expected_bytes=n_bytes,
                expected_sha256=digest,
                license_id="OpenMDW-1.0",
                citation=f"SecureFinAI-Lab/Ising_Model_Instances 2D Classic BCQS N=36 seed={seed_idx}",
                auth_env_var="HF_TOKEN",
            )
        )
    return {s.key: s for s in specs}


PINNED_PUBLIC_DATASETS: dict[str, PublicDatasetSpec] = _build_manifest()

_ALLOWED_AUTH_HOSTS: dict[str, tuple[str, ...]] = {
    "HF_TOKEN": ("huggingface.co", "hf.co"),
    "ZENODO_TOKEN": ("zenodo.org", "sandbox.zenodo.org"),
}


def default_cache_dir() -> Path:
    """Cache directory outside the git working tree so downloads never dirty git status."""
    raw = os.environ.get("DSDL_DATA_CACHE_DIR", "/tmp/dsdl_public_datasets_cache").strip()
    return Path(raw if raw else "/tmp/dsdl_public_datasets_cache")


def _host_matches_allowed(url: str, allowed_suffixes: tuple[str, ...]) -> bool:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        return False
    host = (parsed.hostname or "").lower()
    return any(host == dom or host.endswith(f".{dom}") for dom in allowed_suffixes)


def build_request_headers(
    spec: PublicDatasetSpec,
    environ: dict[str, str] | None = None,
    include_auth: bool = True,
) -> tuple[dict[str, str], bool]:
    """Build HTTP headers attaching env Bearer token ONLY when host matches allowed domain.

    Returns `(headers_dict, auth_env_present)`. Caller must NEVER print or serialize `headers_dict`.
    """
    env = os.environ if environ is None else environ
    headers: dict[str, str] = {
        "User-Agent": "DualScale-OptDL-Elenchus-Verifier/0.1",
        "Accept": "text/plain, application/octet-stream, */*",
    }
    if spec.auth_env_var is None:
        return headers, False

    token_val = env.get(spec.auth_env_var, "").strip()
    auth_present = bool(token_val)
    allowed_domains = _ALLOWED_AUTH_HOSTS.get(spec.auth_env_var, ())
    if include_auth and auth_present and _host_matches_allowed(spec.url, allowed_domains):
        headers["Authorization"] = f"Bearer {token_val}"
    return headers, auth_present


def verify_payload_bytes(spec: PublicDatasetSpec, data: bytes, source_label: str) -> str:
    """Fail-closed exact byte-length and SHA-256 verification."""
    actual_len = len(data)
    actual_sha = hashlib.sha256(data).hexdigest()
    if actual_len != spec.expected_bytes:
        raise DatasetIntegrityError(
            f"FAIL-CLOSED [{spec.key}] from {source_label}: byte count {actual_len} != "
            f"pinned {spec.expected_bytes}"
        )
    if actual_sha != spec.expected_sha256:
        raise DatasetIntegrityError(
            f"FAIL-CLOSED [{spec.key}] from {source_label}: sha256 {actual_sha} != "
            f"pinned {spec.expected_sha256}"
        )
    return actual_sha


def _download_bytes_https(
    spec: PublicDatasetSpec,
    environ: dict[str, str] | None = None,
    timeout_sec: float = 30.0,
    max_retries: int = 3,
) -> tuple[bytes, bool]:
    headers, auth_present = build_request_headers(spec, environ=environ, include_auth=True)
    last_err: Exception | None = None

    for attempt in range(max_retries):
        use_headers = headers
        # If an authenticated request fails with 401/403 on a public file, retry once unauthenticated
        # while still enforcing the exact pinned SHA-256 digest on the response payload.
        if attempt > 0 and "Authorization" in headers and isinstance(last_err, urllib.error.HTTPError):
            if last_err.code in (401, 403):
                use_headers, _ = build_request_headers(spec, environ=environ, include_auth=False)
        req = urllib.request.Request(spec.url, headers=use_headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                return resp.read(), auth_present
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            last_err = exc
            if attempt + 1 < max_retries:
                time.sleep(0.5 * (attempt + 1))

    raise DatasetIntegrityError(
        f"FAIL-CLOSED [{spec.key}]: HTTPS download from {spec.provider} failed after {max_retries} attempts "
        f"({type(last_err).__name__})"
    )


def load_verified_dataset(
    key: str,
    cache_dir: Path | None = None,
    force_download: bool = False,
    allow_network: bool = True,
    environ: dict[str, str] | None = None,
) -> VerifiedDatasetPayload:
    """Load and cryptographically verify a pinned public dataset by key."""
    if key not in PINNED_PUBLIC_DATASETS:
        raise KeyError(f"Unknown public dataset key '{key}' (not in PINNED_PUBLIC_DATASETS)")
    spec = PINNED_PUBLIC_DATASETS[key]
    cdir = default_cache_dir() if cache_dir is None else Path(cache_dir)
    cdir.mkdir(parents=True, exist_ok=True)
    cache_file = cdir / f"{spec.key}.raw"

    _, auth_present = build_request_headers(spec, environ=environ, include_auth=False)

    if cache_file.is_file() and not force_download:
        cached_bytes = cache_file.read_bytes()
        # Fail-closed even on local cache! Never silently overwrite a corrupted cache file when
        # allow_network=False (offline/tamper audit) or during normal verification.
        actual_sha = verify_payload_bytes(spec, cached_bytes, source_label=f"cache:{cache_file.name}")
        return VerifiedDatasetPayload(
            spec=spec,
            local_path=cache_file,
            raw_bytes=cached_bytes,
            actual_sha256=actual_sha,
            from_cache=True,
            auth_env_present=auth_present,
        )

    if not allow_network:
        raise DatasetIntegrityError(
            f"FAIL-CLOSED [{spec.key}]: cache miss at {cache_file} with allow_network=False"
        )

    raw_bytes, auth_present = _download_bytes_https(spec, environ=environ)
    actual_sha = verify_payload_bytes(spec, raw_bytes, source_label=spec.url)

    tmp_file = cdir / f".{spec.key}.tmp.{os.getpid()}"
    tmp_file.write_bytes(raw_bytes)
    tmp_file.replace(cache_file)

    return VerifiedDatasetPayload(
        spec=spec,
        local_path=cache_file,
        raw_bytes=raw_bytes,
        actual_sha256=actual_sha,
        from_cache=False,
        auth_env_present=auth_present,
    )


def verify_all_pinned_datasets(cache_dir: Path | None = None) -> list[dict[str, object]]:
    """Fetch (or read from cache) and SHA-256-verify all 23 pinned public dataset files."""
    manifest_receipts: list[dict[str, object]] = []
    for key in sorted(PINNED_PUBLIC_DATASETS.keys()):
        payload = load_verified_dataset(key, cache_dir=cache_dir)
        manifest_receipts.append(
            {
                "key": payload.spec.key,
                "provider": payload.spec.provider,
                "url": payload.spec.url,
                "bytes": len(payload.raw_bytes),
                "sha256": payload.actual_sha256,
                "license": payload.spec.license_id,
                "from_cache": payload.from_cache,
                "auth_env_var": payload.spec.auth_env_var,
                "auth_env_present": payload.auth_env_present,
            }
        )
    return manifest_receipts
