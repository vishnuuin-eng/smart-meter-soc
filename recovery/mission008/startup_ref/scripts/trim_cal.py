#!/usr/bin/env python3
"""Mission008-A trim calibration algorithm simulation (python, no ngspice).

Plant (from Mission007 measured): Rset trim scale 0.80-1.30x, 0.5% step,
101 valid codes in 7 bits (codes 101-127 reserved/invalid).
  code c -> Rscale(c) = 0.80 + 0.005*c
  Iref(c) = 100uA * s_true / Rscale(c),  s_true = scale that zeroes error
Pre-trim spread model: s_true lognormal, sigma from m007 terms:
  resistor corner +-20% (treated sigma_R=6.7% if +-20% ~ 3sigma; sensitivity
  also run sigma_R=10%), Vref mismatch sigma 1.10%, mirror ratio sigma 0.48%
  (m007 MC n=10). RSS sigma_s = sqrt(6.7^2+1.1^2+0.48^2) = 6.80%.
  NOTE: corner extremes measured s=0.832..1.262 (decoupled, 27C) must be
  inside range; lognormal tails beyond 0.80/1.30 = range-saturation failures,
  must be DETECTED (rail + residual check), not silently shipped.
Measurement: relative noise sigma_m per reading (0.05/0.1/0.3%), ADC
quantization q=0.05% of reading (uniform), averaging N readings, optional
outlier rate. Algorithms compared on identical dies/noise seeds:
  A binary_search : 7 measurements (monotonic I(c)), pick nearest code
  B interp_verify : measure c=0 and c=100, interpolate s, set code, verify,
                    +-1 correction if |err|>0.30%, re-verify (3-5 meas)
  C linear_scan   : measure all 101 codes (reference bound, 101 meas)
  D interp_noverify: 2 meas, no verify (shows verify value under noise)
Acceptance at cal (27C): |err|<=0.35% guardband (quantization alone +-0.25%);
dies failing after algorithm retries are flagged, not passed.
Storage/power-cycle/error-detect: simulated bit-flip injection on stored
word variants: (i) 7b raw, (ii) 7b+parity, (iii) 7b+CRC4, (iv) dual copy
7b+parity each + compare, (v) dual copy + CRC4 each. Undetected-wrong-code
rate and resulting |Ierr| distribution. Spec in REPORT.md.
"""
import json, math, os, random, statistics

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODES = list(range(101))
def rscale(c): return 0.80 + 0.005 * c
def iref_err_pct(s, c): return (s / rscale(c) - 1.0) * 100.0

class Meas:
    def __init__(self, s, sigma_m, q, navg, rng, outlier_p=0.0):
        self.s, self.sigma_m, self.q, self.navg, self.rng = s, sigma_m, q, navg, rng
        self.outlier_p = outlier_p; self.n = 0
    def err(self, c):
        """Measured Iref error % at code c (averaged, quantized)."""
        true = iref_err_pct(self.s, c)
        vals = []
        for _ in range(self.navg):
            v = true + self.rng.gauss(0, self.sigma_m * 100)  # sigma_m frac -> %
            if self.rng.random() < self.outlier_p:
                v += self.rng.choice([-1, 1]) * self.rng.uniform(1.0, 3.0)
            vals.append(v)
        m = statistics.median(vals) if self.outlier_p else sum(vals) / len(vals)
        self.n += 1
        return round(m / (self.q * 100)) * (self.q * 100)

def clamp_code(c): return max(0, min(100, int(round(c))))

def algo_binary(meas):
    lo, hi = 0, 100
    for _ in range(7):
        mid = (lo + hi) // 2
        if meas.err(mid) > 0: lo = mid + 1   # current high -> increase R
        else: hi = mid - 1
        if lo > hi: break
    cand = [clamp_code(c) for c in (lo - 1, lo, lo + 1)]
    # final pick by model-free nearest predicted from last sign info: verify
    best = min(set(cand), key=lambda c: abs(meas.err(c)))
    return best

def algo_interp(meas, verify=True):
    e0 = meas.err(0); e100 = meas.err(100)
    # I(c) prop 1/Rscale: s_est from each end, average in log domain
    s1 = rscale(0) * (1 + e0 / 100); s2 = rscale(100) * (1 + e100 / 100)
    s_est = math.sqrt(max(s1, 1e-9) * max(s2, 1e-9))
    c = clamp_code((s_est - 0.80) / 0.005)
    if verify:
        for _ in range(2):
            e = meas.err(c)
            if abs(e) <= 0.30: break
            c2 = clamp_code(c + (1 if e > 0 else -1) * max(1, round(abs(e) / 0.5)))
            if c2 == c: break
            c = c2
        else:
            meas.err(c)  # final verify reading
    return c

def algo_scan(meas):
    return min(CODES, key=lambda c: abs(meas.err(c)))

ALGOS = {"binary_search": algo_binary,
         "interp_verify": lambda m: algo_interp(m, True),
         "interp_noverify": lambda m: algo_interp(m, False),
         "linear_scan": algo_scan}

def run_mc(n_dies=20000, sigma_s=0.068, sigma_m=0.001, q=0.0005, navg=16,
           outlier_p=0.0, seed=20261223):
    rng = random.Random(seed)
    dies = [math.exp(rng.gauss(0, sigma_s)) for _ in range(n_dies)]
    out = {}
    for name, fn in ALGOS.items():
        errs, nmeas, railed, flagged = [], [], 0, 0
        for i, s in enumerate(dies):
            m = Meas(s, sigma_m, q, navg, random.Random(seed * 1000003 + i),
                     outlier_p)
            c = fn(m)
            e = iref_err_pct(s, c)
            errs.append(e); nmeas.append(m.n)
            if c in (0, 100): railed += 1
            # production flag rule: verify reading at final code, |e_meas|>0.35
            # (one extra reading, not counted in algo meas for scan/binary
            #  comparison fairness it IS counted here separately)
            if abs(m.err(c)) > 0.35: flagged += 1
        ae = sorted(abs(e) for e in errs)
        out[name] = {
            "n_dies": n_dies, "meas_per_die_mean": round(statistics.mean(nmeas), 2),
            "err_mean_pct": round(statistics.mean(errs), 4),
            "err_sigma_pct": round(statistics.pstdev(errs), 4),
            "abs_err_p50_pct": round(ae[int(0.50 * n_dies)], 4),
            "abs_err_p99_pct": round(ae[int(0.99 * n_dies)], 4),
            "abs_err_max_pct": round(ae[-1], 4),
            "frac_abs_err_gt_0p35pct": round(sum(a > 0.35 for a in ae) / n_dies, 5),
            "frac_abs_err_gt_0p5pct": round(sum(a > 0.5 for a in ae) / n_dies, 5),
            "frac_railed_code": round(railed / n_dies, 5),
            "frac_flagged_by_verify": round(flagged / n_dies, 5),
        }
    # ideal quantization-only bound (perfect measurement, nearest code)
    qerr = [min(abs(iref_err_pct(s, c)) for c in CODES) for s in dies]
    out["ideal_quantization_bound"] = {
        "abs_err_p99_pct": round(sorted(qerr)[int(0.99 * n_dies)], 4),
        "abs_err_max_pct": round(max(qerr), 4),
        "frac_abs_err_gt_0p35pct": round(sum(a > 0.35 for a in qerr) / n_dies, 5)}
    out["plant"] = {"sigma_s": sigma_s, "sigma_m_per_reading": sigma_m,
                    "quant_step_frac": q, "navg": navg, "outlier_p": outlier_p,
                    "frac_s_outside_trim_range": round(
                        sum(s < 0.80 or s > 1.30 for s in dies) / n_dies, 5)}
    return out

# ---- storage error detection ----
def crc4(data7):
    crc = 0
    for i in range(6, -1, -1):
        bit = (data7 >> i) & 1
        top = (crc >> 3) & 1
        crc = ((crc << 1) & 0xF) | bit
        if top: crc ^= 0b0011  # x^4+x+1 low bits
    for _ in range(4):
        top = (crc >> 3) & 1
        crc = (crc << 1) & 0xF
        if top: crc ^= 0b0011
    return crc

def encode(c, scheme):
    p = bin(c).count("1") & 1
    if scheme == "raw7": return [c]
    if scheme == "parity": return [(c << 1) | p]
    if scheme == "crc4": return [(c << 4) | crc4(c)]
    if scheme == "dual_parity": return [(c << 1) | p] * 2
    if scheme == "dual_crc4": return [(c << 4) | crc4(c)] * 2
    raise ValueError(scheme)

def decode(words, scheme):
    """Return code or None if detected-corrupt / invalid."""
    def one(w):
        if scheme in ("raw7",):
            c = w
        elif scheme in ("parity", "dual_parity"):
            c, p = w >> 1, w & 1
            if (bin(c).count("1") & 1) != p: return None
        else:
            c, k = w >> 4, w & 0xF
            if crc4(c) != k: return None
        return c if 0 <= c <= 100 else None
    if len(words) == 1:
        return one(words[0])
    a, b = one(words[0]), one(words[1])
    if a is not None and a == b: return a
    if a is not None and b is None: return a
    if b is not None and a is None: return b
    return None  # both valid but disagree, or both corrupt

def storage_mc(n=200000, seed=7):
    rng = random.Random(seed)
    out = {}
    for scheme in ["raw7", "parity", "crc4", "dual_parity", "dual_crc4"]:
        for nbits_flip in [1, 2]:
            undetected_wrong = detected = ok = 0
            worst = 0.0
            for _ in range(n // 10):
                c = rng.randrange(101)
                words = encode(c, scheme)
                widths = [7, 8, 11, 8, 11][["raw7", "parity", "crc4",
                                             "dual_parity", "dual_crc4"].index(scheme)]
                total_bits = widths * len(words)
                flips = rng.sample(range(total_bits), nbits_flip)
                w2 = list(words)
                for f in flips:
                    wi, bi = divmod(f, widths)
                    w2[wi] ^= (1 << bi)
                dec = decode(w2, scheme)
                if dec is None: detected += 1
                elif dec != c:
                    undetected_wrong += 1
                    worst = max(worst, abs(iref_err_pct(rscale(c), dec)))
                else: ok += 1
            out[f"{scheme}_{nbits_flip}bit"] = {
                "trials": n // 10,
                "detected_frac": round(detected / (n // 10), 5),
                "undetected_wrong_frac": round(undetected_wrong / (n // 10), 6),
                "recovered_correct_frac": round(ok / (n // 10), 5),
                "worst_undetected_Ierr_pct": round(worst, 2)}
    return out

def main():
    R = {}
    R["nominal_sigma_m0p1pct_navg16"] = run_mc()
    R["noisy_sigma_m0p3pct_navg16"] = run_mc(sigma_m=0.003)
    R["noisy_sigma_m0p3pct_navg1"] = run_mc(sigma_m=0.003, navg=1)
    R["outlier1pct_sigma_m0p1pct_navg16_median"] = run_mc(outlier_p=0.01)
    R["wide_plant_sigma_s10pct"] = run_mc(sigma_s=0.10)
    R["storage_bitflip"] = storage_mc()
    with open(os.path.join(HERE, "results_trim.json"), "w") as f:
        json.dump(R, f, indent=1)
    for scen, v in R.items():
        print("==", scen)
        if scen == "storage_bitflip":
            for k, x in v.items(): print(" ", k, x)
        else:
            print("  plant", v["plant"], "ideal", v["ideal_quantization_bound"])
            for k in ALGOS: print(" ", k, v[k])

if __name__ == "__main__":
    main()
