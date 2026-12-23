#!/usr/bin/env python3
"""AUTONOMY-014 resumable orchestrator: typed artifacts exchanged
between the 10 AEIC agents (013), interrupt/resume, deterministic
replay, immutable hash-chained records, hard bounds.

State machine per node:
  PENDING -> READY -> RUNNING -> SUCCEEDED | FAILED | ABSTAINED
  PENDING -> BLOCKED   (a required upstream abstained/blocked)
  any non-terminal -> INTERRUPTED (run-level interrupt; resumable)

Records: append-only JSONL, each record hash-chained to its
predecessor (prev_hash).  Editing, deleting or reordering a record
breaks verification.  No timestamps inside hashed content: a logical
sequence number orders records, so replay is bit-deterministic.
Checkpoint: atomic snapshot (tmp + rename) of node states + artifact
store; resume verifies the chain before trusting the snapshot, skips
terminal nodes (idempotency key = hash(agent, inputs, parents)), and
continues.  Bounds: max_steps, max_artifacts, max_record_bytes;
exceeding one stops the run as BOUND_EXCEEDED, never silently grows.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artifacts import Artifact, ArtifactStore, canonical_json, \
    canonicalize, content_hash, thaw  # noqa: E402
import recovery  # noqa: E402

TERMINAL = {"SUCCEEDED", "FAILED", "ABSTAINED", "BLOCKED"}
# agent-result status -> node state (FAIL/DEFECT are completed work
# with a negative verdict: evidence exchanged, downstream may run)
_STATUS_TO_STATE = {"OK": "SUCCEEDED", "FAIL": "FAILED",
                    "DEFECT": "FAILED", "ABSTAIN": "ABSTAINED"}


def _load_013_agents():
    """Reuse 013 agents (not copied).  Search sibling autonomy013."""
    here = os.path.dirname(os.path.abspath(__file__))
    cand = os.path.join(here, "..", "..", "autonomy013", "aeic")
    cand = os.path.normpath(cand)
    if cand not in sys.path:
        sys.path.insert(0, cand)
    import agents as agents013
    return agents013


class Node:
    def __init__(self, node_id, agent_name, inputs, depends_on=(),
                 allow_abstained_upstream=False):
        self.node_id = node_id
        self.agent_name = agent_name
        # canonical key order: resume/replay must see identical inputs
        # regardless of the caller's dict insertion order
        self.inputs = canonicalize(_sanitize(inputs))
        self.depends_on = tuple(depends_on)
        self.allow_abstained_upstream = allow_abstained_upstream
        self.state = "PENDING"
        self.artifact_id = None
        self.result_status = None
        self.blocked_reason = ""
        self.attempts = []

    def idempotency_key(self, parent_ids):
        return content_hash({"agent": self.agent_name,
                             "inputs": self.inputs,
                             "parents": sorted(parent_ids)})

    def to_dict(self):
        return {"node_id": self.node_id, "agent_name": self.agent_name,
                "inputs": self.inputs,
                "depends_on": list(self.depends_on),
                "allow_abstained_upstream":
                    self.allow_abstained_upstream,
                "state": self.state, "artifact_id": self.artifact_id,
                "result_status": self.result_status,
                "blocked_reason": self.blocked_reason,
                "attempts": list(self.attempts)}

    @classmethod
    def from_dict(cls, d):
        n = cls(d["node_id"], d["agent_name"], d["inputs"],
                d.get("depends_on", ()),
                d.get("allow_abstained_upstream", False))
        n.state = d["state"]
        n.artifact_id = d.get("artifact_id")
        n.result_status = d.get("result_status")
        n.blocked_reason = d.get("blocked_reason", "")
        n.attempts = list(d.get("attempts", []))
        return n


class RecordLog:
    """Append-only hash-chained JSONL.  verify() re-derives the chain."""

    def __init__(self, path, max_bytes=2_000_000):
        self.path = path
        self.max_bytes = max_bytes
        self.seq = 0
        self.last_hash = "GENESIS"
        if os.path.exists(path):
            records = self.read_all(path)
            ok, detail = self.verify_records(records)
            if not ok:
                raise ValueError(f"record log {path} fails chain "
                                 f"verification: {detail}")
            if records:
                self.seq = records[-1]["seq"] + 1
                self.last_hash = records[-1]["record_hash"]

    @staticmethod
    def read_all(path):
        out = []
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    @staticmethod
    def verify_records(records):
        prev, seq = "GENESIS", 0
        for r in records:
            if r.get("seq") != seq:
                return False, f"seq gap/reorder at {r.get('seq')} != {seq}"
            if r.get("prev_hash") != prev:
                return False, f"prev_hash break at seq {seq}"
            body = {k: r[k] for k in r if k != "record_hash"}
            if content_hash(body) != r.get("record_hash"):
                return False, f"record_hash mismatch at seq {seq} " \
                              "(edited record)"
            prev, seq = r["record_hash"], seq + 1
        return True, f"{len(records)} records, chain intact"

    def append(self, event, data):
        record = {"seq": self.seq, "event": event, "data": data,
                  "prev_hash": self.last_hash}
        record["record_hash"] = content_hash(record)
        line = canonical_json(record) + "\n"
        size = os.path.getsize(self.path) if os.path.exists(self.path) \
            else 0
        if size + len(line.encode()) > self.max_bytes:
            raise OverflowError(
                f"record log bound {self.max_bytes} B would be "
                "exceeded; run stops, history is not truncated")
        with open(self.path, "a") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        self.seq += 1
        self.last_hash = record["record_hash"]
        return record


class Orchestrator:
    def __init__(self, workdir, nodes, agent_factory=None,
                 max_steps=64, max_artifacts=512):
        self.workdir = workdir
        os.makedirs(workdir, exist_ok=True)
        self.nodes = {n.node_id: n for n in nodes}
        if len(self.nodes) != len(nodes):
            raise ValueError("duplicate node ids")
        for n in nodes:
            for d in n.depends_on:
                if d not in self.nodes:
                    raise ValueError(f"node {n.node_id} depends on "
                                     f"unknown {d}")
        self._check_acyclic()
        self.order = [n.node_id for n in nodes]   # declared order
        self.agent_factory = agent_factory or self._default_factory
        self.max_steps = max_steps
        self.store = ArtifactStore(max_artifacts=max_artifacts)
        self.log = RecordLog(os.path.join(workdir, "records.jsonl"))
        self.steps_used = 0
        self.run_status = "PENDING"

    def _check_acyclic(self):
        state = {}

        def visit(nid, stack):
            if state.get(nid) == "done":
                return
            if state.get(nid) == "open":
                raise ValueError(f"dependency cycle {stack + [nid]}")
            state[nid] = "open"
            for d in self.nodes[nid].depends_on:
                visit(d, stack + [nid])
            state[nid] = "done"

        for nid in self.nodes:
            visit(nid, [])

    @staticmethod
    def _default_factory(agent_name):
        mod = _load_013_agents()
        for cls in mod.AGENTS:
            if cls.name == agent_name:
                return cls()
        raise ValueError(f"unknown agent {agent_name!r}")

    # ------------------------------------------------------ checkpoint
    def _checkpoint_path(self):
        return os.path.join(self.workdir, "checkpoint.json")

    def checkpoint(self):
        snap = {"nodes": [self.nodes[i].to_dict() for i in self.order],
                "artifacts": [self.store.get(a).to_dict()
                              for a in self.store.ids()],
                "steps_used": self.steps_used,
                "run_status": self.run_status,
                "log_seq": self.log.seq,
                "log_last_hash": self.log.last_hash}
        snap["snapshot_hash"] = content_hash(
            {k: v for k, v in snap.items()})
        tmp = self._checkpoint_path() + ".tmp"
        with open(tmp, "w") as f:
            f.write(canonical_json(snap))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self._checkpoint_path())   # atomic
        return snap

    @classmethod
    def resume(cls, workdir, agent_factory=None, max_steps=64):
        """Load checkpoint, verify snapshot + record chain, rebuild.
        Terminal nodes are kept; INTERRUPTED/RUNNING nodes re-queue."""
        with open(os.path.join(workdir, "checkpoint.json")) as f:
            snap = json.load(f)
        expect = snap.pop("snapshot_hash", None)
        if content_hash(snap) != expect:
            raise ValueError("checkpoint snapshot_hash mismatch: "
                             "snapshot edited/corrupted, resume refused")
        nodes = [Node.from_dict(d) for d in snap["nodes"]]
        orch = cls(workdir, nodes, agent_factory=agent_factory,
                   max_steps=max_steps)
        if orch.log.seq != snap["log_seq"] or \
                orch.log.last_hash != snap["log_last_hash"]:
            raise ValueError("record log does not match checkpoint: "
                             "history diverged, resume refused")
        for ad in snap["artifacts"]:
            orch.store.add(Artifact.from_dict(ad))  # hash-verified
        orch.steps_used = snap["steps_used"]
        for n in orch.nodes.values():
            if n.state in ("RUNNING", "INTERRUPTED", "READY"):
                n.state = "PENDING"
        orch.run_status = "RESUMED"
        orch.log.append("resumed", {"steps_used": orch.steps_used,
                                    "terminal": sorted(
                                        n.node_id for n in
                                        orch.nodes.values()
                                        if n.state in TERMINAL)})
        orch.checkpoint()   # snapshot must include the resumed record
        return orch

    # ------------------------------------------------------------ run
    def _ready(self, node):
        return all(self.nodes[d].state in TERMINAL
                   for d in node.depends_on)

    def _blocked_reason(self, node):
        for d in node.depends_on:
            up = self.nodes[d]
            if up.state in ("ABSTAINED", "BLOCKED") and \
                    not node.allow_abstained_upstream:
                return (f"upstream {d} {up.state}: required evidence "
                        "absent, not invented")
        return ""

    def run(self, interrupt_after_steps=None):
        """Execute until all terminal, interrupt_after_steps steps in
        this call, or the step bound.  Returns run summary dict."""
        steps_this_call = 0
        while True:
            pending = [self.nodes[i] for i in self.order
                       if self.nodes[i].state not in TERMINAL]
            if not pending:
                self.run_status = "COMPLETED"
                break
            progressed = False
            for node in pending:
                if node.state in TERMINAL or not self._ready(node):
                    continue
                reason = self._blocked_reason(node)
                if reason:
                    node.state = "BLOCKED"
                    node.blocked_reason = reason
                    self.log.append("node_blocked",
                                    {"node": node.node_id,
                                     "reason": reason})
                    progressed = True
                    continue
                if interrupt_after_steps is not None and \
                        steps_this_call >= interrupt_after_steps:
                    node.state = "INTERRUPTED"
                    self.run_status = "INTERRUPTED"
                    self.log.append("interrupted",
                                    {"next_node": node.node_id,
                                     "steps_used": self.steps_used})
                    self.checkpoint()
                    return self.summary()
                if self.steps_used >= self.max_steps:
                    self.run_status = "BOUND_EXCEEDED"
                    self.log.append("bound_exceeded",
                                    {"max_steps": self.max_steps,
                                     "steps_used": self.steps_used})
                    self.checkpoint()
                    return self.summary()
                self._execute(node)
                steps_this_call += 1
                progressed = True
            if not progressed:
                self.run_status = "STUCK"
                self.log.append("stuck", {"pending":
                                          [n.node_id for n in pending]})
                break
        self.log.append("run_finished", {"run_status": self.run_status,
                                         "steps_used": self.steps_used})
        self.checkpoint()
        return self.summary()

    def _execute(self, node):
        node.state = "RUNNING"
        parent_ids = [self.nodes[d].artifact_id for d in node.depends_on
                      if self.nodes[d].artifact_id]
        key = node.idempotency_key(parent_ids)
        # exchange: upstream artifact ids + statuses travel with inputs
        inputs = dict(node.inputs)
        inputs["_upstream"] = {
            d: {"artifact_id": self.nodes[d].artifact_id,
                "state": self.nodes[d].state,
                "result_status": self.nodes[d].result_status}
            for d in node.depends_on}
        self.log.append("node_started", {"node": node.node_id,
                                         "agent": node.agent_name,
                                         "idempotency_key": key,
                                         "parents": parent_ids})
        try:
            result = self.agent_factory(node.agent_name).run(inputs)
            payload = result.to_dict()
            status = payload["status"]
        except Exception as exc:  # agent defect: classify, quarantine
            status = "DEFECT"
            payload = {"agent": node.agent_name, "status": status,
                       "outputs": {}, "quantities": {},
                       "defects": [f"agent exception: "
                                   f"{type(exc).__name__}: {exc}"],
                       "missing": [], "next_step": "fix agent; "
                       "result quarantined"}
        payload = json.loads(canonical_json(_sanitize(payload)))
        artifact = Artifact(kind="agent_result", producer=node.agent_name,
                            payload=payload, parents=tuple(parent_ids))
        self.store.add(artifact)
        node.artifact_id = artifact.artifact_id
        node.result_status = status
        node.state = _STATUS_TO_STATE.get(status, "FAILED")
        self.steps_used += 1
        decision = None
        if status in ("FAIL", "DEFECT", "ABSTAIN"):
            cls = recovery.classify(
                status, payload.get("defects", []),
                payload.get("missing", []))
            decision = recovery.decide(cls, attempts=node.attempts)
            node.attempts.append(decision["action"])
        self.log.append("node_finished",
                        {"node": node.node_id, "state": node.state,
                         "result_status": status,
                         "artifact_id": artifact.artifact_id,
                         "recovery": decision})
        self.checkpoint()

    def summary(self):
        states = {i: self.nodes[i].state for i in self.order}
        statuses = [self.nodes[i].result_status for i in self.order
                    if self.nodes[i].result_status]
        order = {"DEFECT": 3, "FAIL": 2, "ABSTAIN": 1, "OK": 0}
        worst = max(statuses, key=lambda s: order.get(s, 0)) \
            if statuses else None
        return {"run_status": self.run_status, "node_states": states,
                "result_statuses": {i: self.nodes[i].result_status
                                    for i in self.order},
                "worst_result_status": worst,
                "steps_used": self.steps_used,
                "artifact_ids": {i: self.nodes[i].artifact_id
                                 for i in self.order},
                "blocked_reasons": {i: self.nodes[i].blocked_reason
                                    for i in self.order
                                    if self.nodes[i].blocked_reason},
                "records": self.log.seq}


def _sanitize(obj):
    """Non-finite floats -> None (named abstention, as in 013 adapter);
    tuples -> lists; anything else non-JSON -> its repr string."""
    import math
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    if isinstance(obj, dict):
        return {str(k): _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]
    if isinstance(obj, (str, int, float, bool, type(None))):
        return obj
    return repr(obj)


def replay(workdir, fresh_dir, agent_factory=None):
    """Deterministic replay: rebuild nodes from the original
    checkpoint's declared inputs, run uninterrupted in fresh_dir, and
    compare artifact ids per node.  Equal ids = same work, bit for
    bit.  Blocked nodes compare by state."""
    with open(os.path.join(workdir, "checkpoint.json")) as f:
        snap = json.load(f)
    original = {d["node_id"]: d for d in snap["nodes"]}
    nodes = [Node(d["node_id"], d["agent_name"], d["inputs"],
                  d.get("depends_on", ()),
                  d.get("allow_abstained_upstream", False))
             for d in snap["nodes"]]
    orch = Orchestrator(fresh_dir, nodes, agent_factory=agent_factory)
    summary = orch.run()
    per_node = {}
    for nid, d in original.items():
        if d["state"] == "BLOCKED":
            per_node[nid] = summary["node_states"][nid] == "BLOCKED"
        elif d["state"] in TERMINAL:
            per_node[nid] = (summary["artifact_ids"][nid] ==
                             d["artifact_id"])
        else:
            per_node[nid] = None      # was not terminal: not comparable
    comparable = [v for v in per_node.values() if v is not None]
    return {"status": "OK" if comparable and all(comparable) else "DEFECT",
            "per_node_match": per_node,
            "replay_summary": summary}


def default_pipeline(sections):
    """All 10 agents, typed exchange.  sections: {agent_name: inputs}.
    Dependencies encode evidence flow, not mere ordering."""
    spec = [
        ("n1_spec", "1_spec_feasibility", ()),
        ("n3_device", "3_pdk_device_char", ()),
        ("n4_sizing", "4_sizing", ("n1_spec", "n3_device")),
        ("n2_arch", "2_architecture_ranking", ("n1_spec", "n4_sizing")),
        ("n5_verify", "5_verification_measurement_audit", ()),
        ("n6_layout", "6_layout_area_matching", ()),
        ("n7_diag", "7_diagnosis", ("n5_verify",)),
        ("n8_system", "8_system_integration", ("n1_spec", "n6_layout")),
        ("n9_qual", "9_independent_qualification",
         ("n5_verify", "n8_system")),
        ("n10_knowledge", "10_knowledge_metrics", ("n9_qual",)),
    ]
    return [Node(nid, agent, dict(sections.get(agent, {})), deps,
                 allow_abstained_upstream=True)
            for nid, agent, deps in spec]
