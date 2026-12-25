"""Mission047 SAR offset-calibration hardware model (golden reference).

Realises the Mission046 SAR concept (sar_cal.py: sign-only binary search on
the existing trim DAC, <=6 decisions, half-LSB centring, analytic residual
sigma 24.5uV at LSB85) as implementable hardware:

  SarFsmModel      cycle-faithful Python mirror of sar_offset_cal.v
                   (same states, bounds update, limit check, verify,
                   timeout/abort restore-committed failure handling).
  MeasurementChannel  analog-side contract model: D(code) with PVT table
                   (D0, LSB per corner/temp), DAC unit-mismatch INL,
                   averaged-measurement Gaussian noise, stuck-sign and
                   no-response fault injection.
  calibrate()      end-to-end: FSM + channel -> code, residual, decisions.
  analytic_residual_sigma()  quantisation + meas-noise budget.

Sign convention (identical in RTL): meas_sign=1 iff averaged
D(trial_code) >= threshold, threshold = target - LSB/2 (half-LSB centring:
sign-only search returns first code >= threshold, so residual vs target is
centred in [-LSB/2, +LSB/2) absent noise/clip).

PVT defaults below are Mission046/047 nominal measurements where available
(ss/ff hot LSB m11: 74.8/73.7uV, 046 trimscale nominal; D0 hot/cold nominal
046). They are model inputs, NOT silicon data; tests also sweep generic
values so conclusions do not hinge on these points. Update from
../results_dtrim_mc.json nominal table when integrating.
"""
import math
import random
from dataclasses import dataclass, field

CODE_MIN, CODE_MAX = -31, 31

# corner: (D0_uV nominal code0, LSB_uV) -- 046 nominal, m11 LSB hot measured,
# cold LSB = hot * r with r from 047 nominal (filled in README table);
# defaults here use r=0.75 placeholder ONLY for model tests, labelled.
PVT_NOMINAL_046 = {
    "ss105": (-1091.0, 74.8), "ssm40": (-642.0, 74.8 * 0.75),
    "ff105": (-1452.0, 73.7), "ffm40": (-610.0, 73.7 * 0.75),
    "tt27": (-900.0, 74.0),
}


def analytic_residual_sigma(lsb_uV, meas_noise_uV=0.0):
    """Residual sigma: uniform quantisation LSB/sqrt(12) RSS meas-noise
    contribution. Meas noise enters ~1:1 for sign decisions near threshold
    (046 analytic MC: LSB85 -> 24.5uV @0, 26.5 @10, 35.0 @25, 52.3 @50;
    this RSS form gives 24.5/26.5/35.1/55.7 -- close, slightly pessimistic
    at large noise; use MC in tests for the measured curve)."""
    return math.hypot(lsb_uV / math.sqrt(12.0), meas_noise_uV)


@dataclass
class MeasurementChannel:
    """Analog measurement path: averaged D sign at a trial code."""
    d0_uV: float                 # D at code 0, at cal corner/temp
    lsb_uV: float                # trim LSB at cal corner/temp (>0, monotonic nominal)
    target_uV: float = 0.0       # desired residual D after cal
    meas_noise_uV: float = 0.0   # sigma of averaged D measurement
    unit_mismatch_frac: float = 0.0  # per-unit current sigma / unit (INL source)
    rng: random.Random = field(default_factory=lambda: random.Random(47))
    stuck_sign: int = None       # fault: always return this sign (0/1)
    no_response: bool = False    # fault: never assert valid (timeout path)
    _unit_err: list = field(default_factory=list, repr=False)

    def __post_init__(self):
        # per-unit errors for codes -31..+31 (thermometer DAC: D(code) sums
        # |code| unit currents; unit i error ~ N(0, unit_mismatch_frac*LSB))
        if self.unit_mismatch_frac > 0:
            self._unit_err = [self.rng.gauss(0.0, self.unit_mismatch_frac * self.lsb_uV)
                              for _ in range(CODE_MAX)]
        self.threshold_uV = self.target_uV - self.lsb_uV / 2.0
        self.requests = 0

    def true_D(self, code):
        d = self.d0_uV + code * self.lsb_uV
        if self._unit_err:
            if code > 0:
                d += sum(self._unit_err[:code])
            elif code < 0:
                d -= sum(self._unit_err[:-code])
        return d

    def measure(self, code):
        """Return sign 0/1, or None if no response (timeout fault)."""
        self.requests += 1
        if self.no_response:
            return None
        if self.stuck_sign is not None:
            return self.stuck_sign
        v = self.true_D(code)
        if self.meas_noise_uV > 0:
            v += self.rng.gauss(0.0, self.meas_noise_uV)
        return 1 if v >= self.threshold_uV else 0

    def monotonic(self):
        ds = [self.true_D(c) for c in range(CODE_MIN, CODE_MAX + 1)]
        return all(b > a for a, b in zip(ds, ds[1:]))


@dataclass
class SarResult:
    code: int
    success: bool
    decisions: int
    clip_hi: bool = False
    clip_lo: bool = False
    verify_corrected: bool = False
    err_timeout: bool = False
    err_abort: bool = False
    trial_trace: list = field(default_factory=list)


class SarFsmModel:
    """Mirror of sar_offset_cal.v search/failure semantics (not cycle timing
    of settle/timeout counters; those are verified in the Verilog TB)."""

    def __init__(self, code_min=CODE_MIN, code_max=CODE_MAX, reset_code=0,
                 verify_en=False, skip_limit_check=False):
        self.code_min, self.code_max = code_min, code_max
        self.committed_code = reset_code
        self.verify_en = verify_en
        self.skip_limit_check = skip_limit_check

    def run(self, channel, abort_after=None):
        """abort_after=k: abort injected after k measurements (fault test)."""
        lo, hi = self.code_min, self.code_max
        trace, decisions = [], 0
        last_code = last_sign = None

        def meas(code):
            nonlocal decisions, last_code, last_sign
            if abort_after is not None and decisions >= abort_after:
                return "abort"
            s = channel.measure(code)
            if s is None:
                return "timeout"
            decisions += 1
            trace.append((code, s))
            last_code, last_sign = code, s
            return s

        while lo < hi:
            mid = (lo + hi) // 2          # floor, matches RTL arithmetic shift
            s = meas(mid)
            if s in ("abort", "timeout"):
                return SarResult(self.committed_code, False, decisions,
                                 err_timeout=(s == "timeout"),
                                 err_abort=(s == "abort"), trial_trace=trace)
            if s == 0:
                lo = mid + 1
            else:
                hi = mid
        final = lo
        # limit check: ending on an unmeasured limit
        if not self.skip_limit_check and final in (self.code_min, self.code_max) \
                and last_code != final:
            s = meas(final)
            if s in ("abort", "timeout"):
                return SarResult(self.committed_code, False, decisions,
                                 err_timeout=(s == "timeout"),
                                 err_abort=(s == "abort"), trial_trace=trace)
        verify_corrected = False
        if self.verify_en and last_code != final:
            s = meas(final)
            if s in ("abort", "timeout"):
                return SarResult(self.committed_code, False, decisions,
                                 err_timeout=(s == "timeout"),
                                 err_abort=(s == "abort"), trial_trace=trace)
            if s == 0 and final < self.code_max:
                final += 1
                verify_corrected = True
        clip_hi = final == self.code_max and last_code == self.code_max and last_sign == 0
        clip_lo = final == self.code_min and last_code == self.code_min and last_sign == 1
        self.committed_code = final
        return SarResult(final, True, decisions, clip_hi=clip_hi, clip_lo=clip_lo,
                         verify_corrected=verify_corrected, trial_trace=trace)


def calibrate(channel, fsm=None, abort_after=None):
    fsm = fsm or SarFsmModel()
    res = fsm.run(channel, abort_after=abort_after)
    resid = channel.true_D(res.code) - channel.target_uV if res.success else None
    return res, resid


def direct_code(d0_uV, lsb_uV, target_uV):
    """046 fallback: one magnitude measurement, code=round((target-D0)/LSB)."""
    return max(CODE_MIN, min(CODE_MAX, round((target_uV - d0_uV) / lsb_uV)))
