#!/usr/bin/env python3
"""AUTONOMY-014 typed, immutable, hash-addressed artifacts.

An artifact is the only thing agents exchange.  Its content hash covers
(kind, schema_version, producer, payload, parent hashes) in canonical
JSON -- no timestamps, no absolute paths, no dict-order dependence -- so
the same work always hashes identically (deterministic replay) and any
later edit is detectable (immutability).  Payloads are deep-frozen on
construction; mutation attempts raise instead of silently rewriting
history.  Non-finite floats are rejected: UNKNOWN is None, named.
"""
import hashlib
import json
import math
from dataclasses import dataclass
from types import MappingProxyType

SCHEMA_VERSION = "1.0"
KINDS = {"spec", "agent_result", "sim_result", "knowledge_entry",
         "gate_verdict", "recovery_decision", "checkpoint", "claim"}
MAX_PAYLOAD_BYTES = 256_000


class ArtifactError(ValueError):
    pass


def _check_finite(obj, path="$"):
    if isinstance(obj, float) and not math.isfinite(obj):
        raise ArtifactError(f"non-finite float at {path}: use None for "
                            "UNKNOWN, never NaN/inf in an artifact")
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                raise ArtifactError(f"non-string key {k!r} at {path}")
            _check_finite(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            _check_finite(v, f"{path}[{i}]")
    elif not isinstance(obj, (str, int, float, bool, type(None))):
        raise ArtifactError(f"unserialisable type {type(obj).__name__} "
                            f"at {path}")


def canonical_json(obj):
    _check_finite(obj)
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False)


def canonicalize(obj):
    """Deep-copy with dict keys sorted (via canonical JSON round-trip)
    so insertion order can never leak into results or hashes."""
    return json.loads(canonical_json(thaw(obj)))


def content_hash(obj):
    return hashlib.sha256(canonical_json(obj).encode()).hexdigest()


def _freeze(obj):
    if isinstance(obj, dict):
        return MappingProxyType({k: _freeze(v) for k, v in obj.items()})
    if isinstance(obj, (list, tuple)):
        return tuple(_freeze(v) for v in obj)
    return obj


def thaw(obj):
    if isinstance(obj, MappingProxyType) or isinstance(obj, dict):
        return {k: thaw(v) for k, v in obj.items()}
    if isinstance(obj, tuple):
        return [thaw(v) for v in obj]
    return obj


@dataclass(frozen=True)
class Artifact:
    kind: str
    producer: str
    payload: object                 # deep-frozen mapping
    parents: tuple = ()             # parent artifact hashes
    schema_version: str = SCHEMA_VERSION
    artifact_id: str = ""           # derived from content hash

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ArtifactError(f"unknown artifact kind {self.kind!r}")
        if self.schema_version != SCHEMA_VERSION:
            raise ArtifactError(
                f"schema_version {self.schema_version!r} != "
                f"{SCHEMA_VERSION!r}: abstain, do not best-effort parse")
        if not self.producer:
            raise ArtifactError("producer required (provenance)")
        payload = thaw(self.payload)
        if not isinstance(payload, dict):
            raise ArtifactError("payload must be a mapping")
        blob = canonical_json(payload)
        if len(blob.encode()) > MAX_PAYLOAD_BYTES:
            raise ArtifactError(
                f"payload {len(blob)} B exceeds bound "
                f"{MAX_PAYLOAD_BYTES} B; summarise, keep raw data "
                "outside artifacts under manifest")
        object.__setattr__(self, "payload", _freeze(payload))
        object.__setattr__(self, "parents", tuple(self.parents))
        expect = self._hash()
        if self.artifact_id and self.artifact_id != expect:
            raise ArtifactError(
                f"artifact_id mismatch: stored {self.artifact_id[:12]}.. "
                f"!= content {expect[:12]}.. (tampered or corrupted)")
        object.__setattr__(self, "artifact_id", expect)

    def _hash(self):
        return content_hash({
            "kind": self.kind, "schema_version": self.schema_version,
            "producer": self.producer, "payload": thaw(self.payload),
            "parents": list(self.parents)})

    def verify(self):
        return self._hash() == self.artifact_id

    def to_dict(self):
        return {"kind": self.kind, "producer": self.producer,
                "payload": thaw(self.payload),
                "parents": list(self.parents),
                "schema_version": self.schema_version,
                "artifact_id": self.artifact_id}

    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict):
            raise ArtifactError("artifact record is not a mapping")
        extra = set(d) - {"kind", "producer", "payload", "parents",
                          "schema_version", "artifact_id"}
        if extra:
            raise ArtifactError(f"non-whitelisted artifact fields "
                                f"{sorted(extra)}")
        return cls(kind=d["kind"], producer=d["producer"],
                   payload=d["payload"],
                   parents=tuple(d.get("parents", ())),
                   schema_version=d.get("schema_version", SCHEMA_VERSION),
                   artifact_id=d.get("artifact_id", ""))


class ArtifactStore:
    """Bounded in-memory store keyed by content hash.  Re-adding the
    same content is idempotent (returns existing); there is no update
    or delete API -- corrections are new artifacts citing parents."""

    def __init__(self, max_artifacts=512):
        self.max_artifacts = max_artifacts
        self._by_id = {}

    def add(self, artifact):
        if artifact.artifact_id in self._by_id:
            return self._by_id[artifact.artifact_id], False
        if len(self._by_id) >= self.max_artifacts:
            raise ArtifactError(
                f"artifact store bound {self.max_artifacts} reached; "
                "refusing unbounded growth")
        self._by_id[artifact.artifact_id] = artifact
        return artifact, True

    def get(self, artifact_id):
        return self._by_id.get(artifact_id)

    def __len__(self):
        return len(self._by_id)

    def ids(self):
        return sorted(self._by_id)

    def verify_all(self):
        return [aid for aid, a in self._by_id.items() if not a.verify()]
