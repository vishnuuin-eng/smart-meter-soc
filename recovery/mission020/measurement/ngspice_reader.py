#!/usr/bin/env python3
"""Mission020: strict ngspice ASCII transient raw reader (0 sims).

Parses the format the frozen autonomy016 decks produce
(`set filetype=ascii; write <path>.raw i(vdd) v(out) ...`):

    Title: ...
    Date: ...
    Plotname: Transient Analysis
    Flags: real
    No. Variables: N
    No. Points: M
    Variables:
        0   time    time
        1   i(vdd)  current
        2   v(out)  voltage
        ...
    Values:
     0  <time>
        <i(vdd)>
        <v(out)>
        ...
     1  ...

i.e. each point is its index followed by N values spread over multiple
lines. Variables are selected BY IDENTITY (name), never by position:
in the deck write order i(vdd) precedes v(out), and any permutation
must read identically.

Fail-closed (see POLARITY.md section 4): wrong plotname, non-real
flags, missing/duplicate headers or variables, wrong variable
type/unit, points/token mismatch (truncated/clipped/extra), wrong
point-index sequence, non-finite values, time reversal/duplicate, and
time gaps above the deck maximum are all rejected with RawError.
Cycle-coverage and polarity checks live in extractor020 (they need the
bench definition); `validate_timebase` here enforces gap/monotonicity
and optional coverage bounds supplied by the caller.
"""
import math
from pathlib import Path

# Deck .tran 0.5n ... 0.5n caps output step at 0.5 ns; 0.51 ns is a 2%
# ASCII/float-rounding tolerance only (POLARITY.md section 4.4).
MAX_GAP_NS = 0.51
EXPECTED_PLOTNAME = "Transient Analysis"
_ALLOWED_TYPES = {"time", "voltage", "current"}
_HEADER_KEYS = ("Title", "Date", "Plotname", "Flags",
                "No. Variables", "No. Points")


class RawError(ValueError):
    """Named raw-format/validity rejection. `code` is machine-readable."""

    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code


class RawTrace:
    def __init__(self, headers, variables, columns, n_points):
        self.headers = headers            # dict str->str
        self.variables = variables        # list[(index, name, type)]
        self._columns = columns           # dict name->[float]
        self.n_points = n_points

    @property
    def names(self):
        return [name for _, name, _ in self.variables]

    def series(self, name):
        """Column by identity; KeyError -> RawError if absent."""
        try:
            return self._columns[name]
        except KeyError:
            raise RawError("missing_variable",
                           f"variable {name!r} not in raw {self.names}")

    @property
    def time_s(self):
        return self.series("time")

    @property
    def v_out(self):
        return self.series("v(out)")


def _expected_type(name):
    if name == "time":
        return "time"
    if name.startswith("v(") and name.endswith(")"):
        return "voltage"
    if name.startswith("i(") and name.endswith(")"):
        return "current"
    return None


def parse_raw_text(text, required=("time", "v(out)")):
    """Parse + structurally validate ngspice ASCII raw text -> RawTrace.
    Raises RawError on any defect; never returns a partial trace."""
    if not isinstance(text, str) or not text.strip():
        raise RawError("empty_raw", "raw text is empty/not text")
    if "\x00" in text:
        raise RawError("binary_raw", "NUL bytes: not ASCII raw "
                       "(deck sets filetype=ascii)")
    lines = text.splitlines()
    # Locate the single Values: section.
    values_at = [i for i, l in enumerate(lines)
                 if l.strip() == "Values:"]
    if len(values_at) != 1:
        raise RawError("values_section",
                       f"expected exactly one 'Values:' line, "
                       f"found {len(values_at)}")
    head_lines = lines[:values_at[0]]
    value_lines = lines[values_at[0] + 1:]

    headers = {}
    variables = []
    in_variables = False
    seen_variables_marker = False
    for raw_line in head_lines:
        line = raw_line.strip()
        if not line:
            continue
        if line == "Variables:":
            if seen_variables_marker:
                raise RawError("duplicate_header", "second 'Variables:'")
            seen_variables_marker = True
            in_variables = True
            continue
        if in_variables:
            parts = line.split()
            if len(parts) != 3 or not parts[0].isdigit():
                raise RawError("bad_variable_line",
                               f"variable line not 'index name type': "
                               f"{raw_line!r}")
            variables.append((int(parts[0]), parts[1], parts[2]))
            continue
        if ":" not in line:
            raise RawError("bad_header_line", f"header line {raw_line!r}")
        key, _, val = line.partition(":")
        key, val = key.strip(), val.strip()
        if key in headers:
            raise RawError("duplicate_header", f"header {key!r} repeated")
        headers[key] = val
    if not seen_variables_marker:
        raise RawError("missing_header", "no 'Variables:' section")
    for key in _HEADER_KEYS:
        if key not in headers or headers[key] == "":
            raise RawError("missing_header", f"header {key!r} missing/empty")
    if headers["Plotname"] != EXPECTED_PLOTNAME:
        raise RawError("wrong_plotname",
                       f"Plotname {headers['Plotname']!r} != "
                       f"{EXPECTED_PLOTNAME!r}")
    flags = headers["Flags"].split()
    if "real" not in flags or "complex" in flags:
        raise RawError("wrong_flags",
                       f"Flags {headers['Flags']!r}: need real, not complex")
    try:
        n_vars = int(headers["No. Variables"])
        n_points = int(headers["No. Points"])
    except ValueError:
        raise RawError("bad_header_count",
                       "No. Variables/No. Points not integers")
    if n_vars <= 0 or n_points <= 0:
        raise RawError("bad_header_count",
                       f"No. Variables={n_vars} No. Points={n_points}")
    if len(variables) != n_vars:
        raise RawError("variable_count_mismatch",
                       f"{len(variables)} variable lines != "
                       f"No. Variables {n_vars}")
    if [idx for idx, _, _ in variables] != list(range(n_vars)):
        raise RawError("variable_index_sequence",
                       f"variable indices {[i for i,_,_ in variables]} "
                       f"!= 0..{n_vars-1}")
    names = [name for _, name, _ in variables]
    if len(set(names)) != len(names):
        dup = sorted({n for n in names if names.count(n) > 1})
        raise RawError("duplicate_variable", f"duplicate variables {dup}")
    for _, name, vtype in variables:
        if vtype not in _ALLOWED_TYPES:
            raise RawError("wrong_type",
                           f"{name} type {vtype!r} not in "
                           f"{sorted(_ALLOWED_TYPES)}")
        want = _expected_type(name)
        if want is None:
            raise RawError("unknown_variable",
                           f"variable {name!r} is not time/v(...)/i(...)")
        if vtype != want:
            raise RawError("wrong_unit_type",
                           f"{name} declared type {vtype!r}, expected "
                           f"{want!r} (wrong unit/type refused)")
    for req in required:
        if req not in names:
            raise RawError("missing_variable",
                           f"required variable {req!r} absent from {names}")

    tokens = []
    for line in value_lines:
        tokens.extend(line.split())
    expected_tokens = n_points * (n_vars + 1)
    if len(tokens) != expected_tokens:
        kind = ("truncated/clipped" if len(tokens) < expected_tokens
                else "extra data")
        raise RawError("points_mismatch",
                       f"{kind}: {len(tokens)} value tokens != "
                       f"No. Points {n_points} x (No. Variables "
                       f"{n_vars}+1) = {expected_tokens}")
    columns = {name: [] for name in names}
    stride = n_vars + 1
    for p in range(n_points):
        chunk = tokens[p * stride:(p + 1) * stride]
        try:
            index = int(chunk[0])
        except ValueError:
            raise RawError("bad_point_index",
                           f"point {p}: index token {chunk[0]!r} "
                           "not an integer")
        if index != p:
            raise RawError("point_index_sequence",
                           f"point {p}: index {index} != {p}")
        for name, tok in zip(names, chunk[1:]):
            try:
                val = float(tok)
            except ValueError:
                raise RawError("non_numeric_value",
                               f"point {p} {name}: {tok!r}")
            if not math.isfinite(val):
                raise RawError("nonfinite_value",
                               f"point {p} {name}: {tok!r} not finite")
            columns[name].append(val)
    trace = RawTrace(headers, variables, columns, n_points)
    validate_timebase(trace.time_s)
    return trace


def validate_timebase(times_s, max_gap_ns=MAX_GAP_NS,
                      cover_start_ns=None, cover_end_ns=None):
    """Strictly increasing, finite, gap <= max_gap_ns, optional coverage.
    Times in seconds; bounds/gap in ns. Raises RawError."""
    t_ns = [float(x) * 1e9 for x in times_s]
    if len(t_ns) < 2:
        raise RawError("missing_cycles", "timebase has <2 points")
    if not all(math.isfinite(x) for x in t_ns):
        raise RawError("nonfinite_value", "non-finite time")
    for i in range(len(t_ns) - 1):
        dt = t_ns[i + 1] - t_ns[i]
        if dt <= 0:
            raise RawError("time_reversal",
                           f"time not strictly increasing at point "
                           f"{i}: {t_ns[i]:.6f} -> {t_ns[i+1]:.6f} ns "
                           "(reversal/duplicate)")
        if dt > max_gap_ns:
            raise RawError("time_gap",
                           f"{dt:.4f} ns gap at {t_ns[i]:.3f} ns exceeds "
                           f"deck max step tolerance {max_gap_ns} ns "
                           "(0.5 ns deck max + 2%)")
    if cover_start_ns is not None and t_ns[0] > cover_start_ns:
        raise RawError("missing_cycles",
                       f"trace starts {t_ns[0]:.3f} ns > required "
                       f"{cover_start_ns} ns")
    if cover_end_ns is not None and t_ns[-1] < cover_end_ns:
        raise RawError("missing_cycles",
                       f"trace ends {t_ns[-1]:.3f} ns < required "
                       f"{cover_end_ns} ns (missing cycles)")
    return True


def read_raw(path, required=("time", "v(out)")):
    """Read a raw file (bytes decoded as ASCII, strict) and parse it."""
    data = Path(path).read_bytes()
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError as e:
        raise RawError("binary_raw", f"{path}: not ASCII raw ({e})")
    return parse_raw_text(text, required=required)
