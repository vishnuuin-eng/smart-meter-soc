#!/usr/bin/env python3
"""AUTONOMY-015 persistent knowledge + experiment ranking (C10).

014 knowledge was in-memory status discipline; learning was
NOT_QUALIFIED (OOD). This adds:
- a persistent, snapshot-hash-verified experiment store (tampered
  file refused), each record {context, strategy, reward 0..1,
  cost_sims, source};
- context-conditioned UCB ranking of strategies, with ABSTAIN on an
  unseen context (OOD is named, never extrapolated);
- a held-out evaluation on a LABELLED SYNTHETIC benchmark (best
  strategy depends on context) against a context-blind baseline.
  Passing qualifies the ranking mechanism in-distribution only; it
  is not evidence of general analog-design learning, and historical
  seed outcomes are kept separate from the synthetic metrics.
"""
import hashlib
import json
import math
import os

from _reuse import mod014

artifacts = mod014("artifacts")

# Historical outcomes from the mission record (013/014 checkpoints),
# seeded as knowledge, NOT used in synthetic held-out metrics.
HISTORICAL_SEEDS = [
 {"context": "mismatch_sigma:chopper", "strategy": "naive_wl_scaling",
  "reward": 0.0, "cost_sims": 24,
  "source": "autonomy013 CHECKPOINT: naive WL scaling falsified"},
 {"context": "mismatch_sigma:chopper", "strategy": "core_wl_x2",
  "reward": 0.5, "cost_sims": 24,
  "source": "autonomy014 CHECKPOINT: |mean|+3sigma 685->314uV ff-40, "
            "criterion FAIL, not adoptable"},
 {"context": "mismatch_sigma:chopper", "strategy": "timing_offset",
  "reward": 0.0, "cost_sims": 8,
  "source": "autonomy014 CHECKPOINT: timing sigma lever falsified"},
 {"context": "pga_drift:pga", "strategy": "early_packet_placement",
  "reward": 0.0, "cost_sims": 4,
  "source": "autonomy014 CHECKPOINT: placement+packet falsified, "
            "intrinsic demod ripple"},
 {"context": "startup_overshoot:bandgap", "strategy": "soft_start_cpg",
  "reward": 0.5, "cost_sims": 12,
  "source": "mission record: Cpg screen nb overshoot ~0mV tt, "
            "preliminary only, POR42 reserved"},
]


class ExperimentStore:
    def __init__(self, records=None, max_records=100000):
        self.records = list(records or [])
        self.max_records = max_records

    def record(self, context, strategy, reward, cost_sims=1,
               source=""):
        if not context or not strategy:
            raise ValueError("context and strategy required")
        if not (isinstance(reward, (int, float))
                and not isinstance(reward, bool)
                and math.isfinite(reward) and 0.0 <= reward <= 1.0):
            raise ValueError("reward must be finite in [0,1]; UNKNOWN "
                             "outcomes are not recorded as numbers")
        if len(self.records) >= self.max_records:
            raise ValueError("experiment store bound reached")
        rec = {"context": context, "strategy": strategy,
               "reward": float(reward), "cost_sims": cost_sims,
               "source": source}
        self.records.append(rec)
        return rec

    def save(self, path):
        body = {"store": "AUTONOMY015 EXPERIMENTS",
                "records": self.records}
        body["snapshot_hash"] = artifacts.content_hash(body)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            f.write(artifacts.canonical_json(body))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)

    @classmethod
    def load(cls, path):
        with open(path) as f:
            body = json.load(f)
        expect = body.pop("snapshot_hash", None)
        if artifacts.content_hash(body) != expect:
            raise ValueError("experiment store snapshot_hash mismatch: "
                             "tampered/corrupted, load refused")
        return cls(body["records"])


class StrategyRanker:
    """Context UCB: score = mean_reward + c*sqrt(log(N+1)/n)
    - cost_weight * mean_cost_sims. Unseen context -> ABSTAIN."""

    def __init__(self, store, exploration_c=0.5, cost_weight=0.001,
                 min_obs=3):
        self.store = store
        self.c = exploration_c
        self.cost_weight = cost_weight
        self.min_obs = min_obs

    def rank(self, context, strategies=None):
        rows = [r for r in self.store.records
                if r["context"] == context]
        if not rows:
            return {"status": "ABSTAIN", "context": context,
                    "missing": [f"no experiments in context {context!r} "
                                "(OOD): ranking not extrapolated"],
                    "ranking": []}
        by = {}
        for r in rows:
            by.setdefault(r["strategy"], []).append(r)
        names = strategies or sorted(by)
        total = len(rows)
        scored = []
        for name in names:
            rs = by.get(name, [])
            if not rs:
                scored.append({"strategy": name, "n": 0,
                               "mean_reward": None, "score": None,
                               "state": "UNTRIED_IN_CONTEXT"})
                continue
            mean = sum(r["reward"] for r in rs) / len(rs)
            cost = sum(r["cost_sims"] for r in rs) / len(rs)
            bonus = self.c * math.sqrt(math.log(total + 1) / len(rs))
            scored.append({"strategy": name, "n": len(rs),
                           "mean_reward": mean, "mean_cost_sims": cost,
                           "ucb_bonus": bonus,
                           "score": mean + bonus
                           - self.cost_weight * cost,
                           "state": "RANKED"})
        ranked = sorted([s for s in scored if s["score"] is not None],
                        key=lambda s: (-s["score"], s["strategy"]))
        confidence = "OK" if len(rows) >= self.min_obs else "LOW_N"
        return {"status": "OK" if confidence == "OK" else "ABSTAIN",
                "context": context, "n_context_obs": total,
                "confidence": confidence,
                "ranking": ranked,
                "untried": [s["strategy"] for s in scored
                            if s["state"] == "UNTRIED_IN_CONTEXT"],
                "missing": [] if confidence == "OK" else
                [f"only {len(rows)} obs in context (<{self.min_obs})"]}


# ------------------------------------------------ synthetic benchmark
# Labelled synthetic: best strategy is context-dependent by
# construction. Qualifies the ranking mechanism, nothing about silicon.
SYNTH_CONTEXTS = {
    "convergence:ota": "change_measurement",
    "mismatch_sigma:chopper": "scale_core_devices",
    "flicker_noise:pga": "change_topology",
    "area_overflow:afe": "change_floorplan",
    "startup_overshoot:bandgap": "soft_start",
    "routing_congestion:digital": "change_floorplan",
}
SYNTH_STRATEGIES = ["change_measurement", "scale_core_devices",
                    "change_topology", "change_floorplan", "soft_start",
                    "identical_retry"]


def _synth_reward(context, strategy, episode):
    best = SYNTH_CONTEXTS[context]
    base = 0.85 if strategy == best else \
        0.05 if strategy == "identical_retry" else 0.30
    h = hashlib.sha256(f"{context}|{strategy}|{episode}".encode()) \
        .digest()
    noise = (h[0] / 255.0 - 0.5) * 0.10     # deterministic +-0.05
    return max(0.0, min(1.0, base + noise))


def synth_episodes(reps=20):
    """Deterministic stratified episodes: full context x strategy grid
    per repetition; every 3rd repetition is held out, so every context
    and strategy appears in both train and held-out (in-distribution).
    Unseen-context behaviour is tested separately as OOD abstention."""
    eps, i = [], 0
    for rep in range(reps):
        for ctx in sorted(SYNTH_CONTEXTS):
            for strat in SYNTH_STRATEGIES:
                eps.append({"episode": i, "context": ctx,
                            "strategy": strat,
                            "reward": _synth_reward(ctx, strat, i),
                            "cost_sims": 4,
                            "source": "synthetic_benchmark",
                            "held_out": rep % 3 == 0})
                i += 1
    return eps


def held_out_evaluation(reps=20):
    eps = synth_episodes(reps)
    n = len(eps)
    train = [e for e in eps if not e["held_out"]]
    test_contexts = sorted({e["context"] for e in eps if e["held_out"]})
    store = ExperimentStore()
    for e in train:
        store.record(e["context"], e["strategy"], e["reward"],
                     e["cost_sims"], e["source"])
    ranker = StrategyRanker(store)
    # context-blind baseline: global mean reward per strategy
    by = {}
    for e in train:
        by.setdefault(e["strategy"], []).append(e["reward"])
    blind_best = max(by, key=lambda s: (sum(by[s]) / len(by[s]), s))
    rows, ranker_hits, blind_hits = [], 0, 0
    ranker_regret, blind_regret = [], []
    for ctx in test_contexts:
        best = SYNTH_CONTEXTS[ctx]
        r = ranker.rank(ctx, SYNTH_STRATEGIES)
        top = r["ranking"][0]["strategy"] if r["ranking"] else None
        ranker_hits += top == best
        blind_hits += blind_best == best
        # regret vs best strategy's expected reward (0.85 base)
        ranker_regret.append(0.85 - (0.85 if top == best else
                                     0.05 if top == "identical_retry"
                                     else 0.30))
        blind_regret.append(0.85 - (0.85 if blind_best == best else 0.30))
        rows.append({"context": ctx, "best_strategy": best,
                     "ranker_top": top, "blind_top": blind_best})
    ood = ranker.rank("unseen_context:block", SYNTH_STRATEGIES)
    k = len(test_contexts)
    return {
        "benchmark": "labelled synthetic, context-dependent best "
                     "strategy; qualifies ranking mechanism only",
        "n_episodes": n, "n_train": len(train),
        "n_held_out": n - len(train), "contexts": k,
        "ranker_top1_accuracy": ranker_hits / k,
        "blind_baseline_top1_accuracy": blind_hits / k,
        "ranker_mean_regret": sum(ranker_regret) / k,
        "blind_mean_regret": sum(blind_regret) / k,
        "ood_status": ood["status"],
        "rows": rows,
        "verdict": "PASS_IN_DISTRIBUTION" if ranker_hits == k
                   and blind_hits < k and ood["status"] == "ABSTAIN"
                   else "NOT_QUALIFIED",
        "limits": "synthetic benchmark; historical seeds separate; "
                  "no general analog-design learning claimed; "
                  "CPA UNKNOWN",
    }
