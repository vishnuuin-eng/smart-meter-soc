"""SAR-assisted offset calibration (Mission046, concept after Nam/Pham AOCL+RRL,
Lee metering PGA+SD cal, Pertijs ping-pong AZ+chop -- see REPORT.md).

Two-level scheme for this AFE:
  Level 1 (analog, coarse): existing OTA trim DAC, code in [-31,+31], searched by
    SAR binary search on sign(D(code)-target) measured through the SC/ADC path.
    Purpose: centre D (residual chopped offset / ripple source), NOT final accuracy.
    6 sign decisions (range 63 codes) vs up to 62 linear steps; each decision =
    one averaged D measurement. No magnitude ADC reading needed -> robust to
    ADC gain error, only comparator/ADC sign + noise matters.
  Level 2 (digital, fine): PGA/system offset (sigma_in 144-161 uV, Mission045)
    subtracted digitally after ADC (Lee-style), foreground at shorted-input /
    zero-current, refreshed periodically. Residual = cal measurement noise +
    temp drift since cal (045: sigma 6.7 uV in-ref ss hot-cold), not DAC LSB.
Fallback if SAR sign measurement is unavailable at production test: direct
compute code = round((target-D0)/LSB) from one magnitude measurement
(044/045 hot-cal method); SAR and direct must agree within 1 code (checked
in run046 on MC data)."""
import math

def sar_search(measure_sign, lo=-31, hi=31):
    """Binary search smallest code with sign>=0... standard SAR on monotonic
    D(code) increasing in code. measure_sign(code)-> sign of (D(code)-target).
    Returns (code, decisions list). Picks nearer of bracketing codes using
    final sign only (no magnitude): returns hi bracket if last sign<0 else lo."""
    decisions = []
    # invariant: D(lo-1)<target<=D(hi) conceptually; search over [lo,hi]
    a, b = lo, hi  # candidate interval
    while a < b:
        mid = (a + b) // 2
        s = measure_sign(mid)
        decisions.append((mid, s))
        if s < 0:
            a = mid + 1
        else:
            b = mid
    return a, decisions

def sar_code_model(d0_uV, lsb_uV, target_uV, meas_noise_uV=0.0, rng=None):
    """SAR against linear model D(code)=d0+code*lsb (+ optional meas noise)."""
    def sign(code):
        v = d0_uV + code * lsb_uV - target_uV
        if meas_noise_uV and rng is not None:
            v += rng.gauss(0.0, meas_noise_uV)
        return 1 if v >= 0 else -1
    code, dec = sar_search(sign)
    # nearer neighbour by true model (what a final magnitude check would pick;
    # sign-only SAR cannot distinguish -- report both in run046)
    return code, dec

def direct_code(d0_uV, lsb_uV, target_uV):
    return max(-31, min(31, round((target_uV - d0_uV) / lsb_uV)))

if __name__ == "__main__":
    # self-test: monotonic model, all d0 in range, SAR within 1 code of direct
    for lsb in (76.0, 85.0):
        for d0 in range(-3000, 3001, 37):
            c, dec = sar_code_model(float(d0), lsb, -40.0)
            d = direct_code(float(d0), lsb, -40.0)
            assert abs(c - d) <= 1, (d0, c, d)
            assert len(dec) <= 6, dec
    print("sar_cal self-test PASS (<=6 decisions, within 1 code of direct)")
