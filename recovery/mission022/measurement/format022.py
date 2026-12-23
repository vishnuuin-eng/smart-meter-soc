#!/usr/bin/env python3
"""Mission022 workstream B: full 23-column raw format contract (0 sims).

The frozen autonomy016 decks write 22 variables
(``write <abs path>.raw i(vdd) v(out) ... v(xota.clb0)`` with
``set filetype=ascii``); ngspice prepends ``time``, so a genuine
deck raw has exactly **23 variables / 23 value columns per point**
(plus the point index token: 24 tokens per point in Values:).

Mission020/021 synthetic fixtures mostly used a 3-column subset
(time, i(vdd), v(out)); the frozen reader/extractor select by
identity and accept any superset/permutation. That is correct for
*measurement*, but it is not the deck-format contract: a raw that
is merely measurable (reordered, subset, extra column) is not
evidence that the frozen deck ran byte-identical. This module is
the stricter, fail-closed format gate that a future approved
baseline raw must pass BEFORE its D is decided:

  * exactly 23 variables, exact names, exact order
    (time, i(vdd), v(out), ..., v(xota.clb0)), exact types
    (time / current / voltage...), indices 0..22;
  * header ``No. Variables: 23`` and ``No. Points: M`` consistent
    with the variable lines and with the Values token count
    (exactly M * 24 tokens: index + 23 values per point);
  * every column present at full length, all values finite.

It does not replace the frozen reader (structural parse, gap /
monotonicity / polarity live there and in the extractor); it is
an additional exact-format check layered on top. Synthetic
fixtures that pass it are still synthetic and qualify nothing.
"""
import math

# Deck .control write order (all four frozen decks, verified
# against deck bytes in test_measurement022.py).
DECK_WRITE_VARS = (
    "i(vdd)", "v(out)", "v(n1)", "v(nb_cascn)",
    "v(xota.nd1a)", "v(xota.nd2a)", "v(xota.nd1c)",
    "v(xota.nd2c)", "v(xota.g1)", "v(xota.g2)",
    "v(xota.nt)", "v(xota.na)", "v(xota.no)", "v(xota.nb)",
    "v(pb_fold_in)", "v(pb_tail_in)", "v(chop)",
    "v(chop_b)", "v(chbr)", "v(chbr_b)", "v(xota.cla0)",
    "v(xota.clb0)",
)
EXPECTED_VARIABLES = ("time",) + DECK_WRITE_VARS
N_VARIABLES = 23
assert len(DECK_WRITE_VARS) == 22 and len(EXPECTED_VARIABLES) == 23


def expected_type(name):
    if name == "time":
        return "time"
    if name.startswith("i("):
        return "current"
    return "voltage"


EXPECTED_TYPES = tuple(expected_type(n) for n in EXPECTED_VARIABLES)


class FormatError(ValueError):
    """Named fail-closed format rejection; `code` is machine-readable."""

    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code


def validate_full23_text(text):
    """Structural 23-column check on raw ASCII text (no parse of
    values beyond token counting). Returns {n_variables, n_points,
    tokens_per_point}. Raises FormatError on any defect."""
    if not isinstance(text, str) or not text.strip():
        raise FormatError("empty_raw", "raw text is empty/not text")
    if "\x00" in text:
        raise FormatError("binary_raw", "NUL bytes: not ASCII raw")
    lines = text.splitlines()
    values_at = [i for i, l in enumerate(lines)
                 if l.strip() == "Values:"]
    if len(values_at) != 1:
        raise FormatError(
            "values_section",
            f"expected exactly one 'Values:' line, found {len(values_at)}")
    head, body = lines[:values_at[0]], lines[values_at[0] + 1:]

    headers, variables, in_vars = {}, [], False
    for raw in head:
        line = raw.strip()
        if not line:
            continue
        if line == "Variables:":
            in_vars = True
            continue
        if in_vars:
            parts = line.split()
            if len(parts) != 3 or not parts[0].isdigit():
                raise FormatError(
                    "bad_variable_line",
                    f"variable line not 'index name type': {raw!r}")
            variables.append((int(parts[0]), parts[1], parts[2]))
        elif ":" in line:
            key, _, val = line.partition(":")
            headers[key.strip()] = val.strip()

    try:
        n_vars = int(headers["No. Variables"])
        n_points = int(headers["No. Points"])
    except (KeyError, ValueError):
        raise FormatError(
            "bad_header_count",
            "No. Variables/No. Points missing or not integers")
    if n_vars != N_VARIABLES:
        raise FormatError(
            "wrong_variable_count",
            f"No. Variables={n_vars}, deck format is exactly "
            f"{N_VARIABLES} (time + 22 write variables); a subset "
            "or superset raw is measurable at best, not deck-format "
            "reproduction evidence")
    if len(variables) != N_VARIABLES:
        raise FormatError(
            "wrong_variable_count",
            f"{len(variables)} variable lines != {N_VARIABLES}")
    if [i for i, _, _ in variables] != list(range(N_VARIABLES)):
        raise FormatError(
            "variable_index_sequence",
            f"variable indices {[i for i, _, _ in variables]} "
            f"!= 0..{N_VARIABLES - 1}")
    names = tuple(n for _, n, _ in variables)
    if names != EXPECTED_VARIABLES:
        raise FormatError(
            "wrong_variable_order",
            f"variable names/order {list(names)} != deck format "
            f"{list(EXPECTED_VARIABLES)} (identity-selected "
            "measurement may still work; format gate fails closed)")
    types = tuple(t for _, _, t in variables)
    if types != EXPECTED_TYPES:
        raise FormatError(
            "wrong_variable_type",
            f"variable types {list(types)} != {list(EXPECTED_TYPES)}")
    if n_points <= 0:
        raise FormatError("bad_header_count",
                          f"No. Points={n_points} <= 0")
    tokens = []
    for line in body:
        tokens.extend(line.split())
    expected_tokens = n_points * (N_VARIABLES + 1)  # index + 23 cols
    if len(tokens) != expected_tokens:
        kind = ("truncated/clipped" if len(tokens) < expected_tokens
                else "extra data")
        raise FormatError(
            "token_count_mismatch",
            f"{kind}: {len(tokens)} value tokens != No. Points "
            f"{n_points} x (23 columns + index) = {expected_tokens}")
    return {"n_variables": N_VARIABLES, "n_points": n_points,
            "tokens_per_point": N_VARIABLES + 1,
            "variables": list(EXPECTED_VARIABLES)}


def validate_full23_trace(trace):
    """Exact-format check on a parsed trace (frozen reader output):
    names/order/types/count, header consistency, full-length finite
    columns. Returns a summary dict; raises FormatError."""
    names = tuple(trace.names)
    if len(names) != N_VARIABLES:
        raise FormatError(
            "wrong_variable_count",
            f"{len(names)} variables != {N_VARIABLES}: {list(names)}")
    if names != EXPECTED_VARIABLES:
        raise FormatError(
            "wrong_variable_order",
            f"variable names/order {list(names)} != deck format "
            f"{list(EXPECTED_VARIABLES)}")
    types = tuple(t for _, _, t in trace.variables)
    if types != EXPECTED_TYPES:
        raise FormatError(
            "wrong_variable_type",
            f"variable types {list(types)} != {list(EXPECTED_TYPES)}")
    if [i for i, _, _ in trace.variables] != list(range(N_VARIABLES)):
        raise FormatError("variable_index_sequence",
                          "variable indices != 0..22")
    hdr_vars = trace.headers.get("No. Variables")
    if hdr_vars != str(N_VARIABLES):
        raise FormatError(
            "wrong_variable_count",
            f"header No. Variables={hdr_vars!r} != '23'")
    for name in EXPECTED_VARIABLES:
        col = trace.series(name)
        if len(col) != trace.n_points:
            raise FormatError(
                "column_length_mismatch",
                f"{name}: {len(col)} values != No. Points "
                f"{trace.n_points}")
        if not all(math.isfinite(x) for x in col):
            raise FormatError("nonfinite_value",
                              f"{name}: non-finite value in column")
    return {"status": "FULL23_OK", "n_variables": N_VARIABLES,
            "n_points": trace.n_points,
            "variables": list(EXPECTED_VARIABLES),
            "qualified": False, "live_authority": False,
            "sims_spent": 0}


def intermediates_agree(a, b, tol_uv=1e-6, tol_v=1e-9):
    """Stage-by-stage intermediate agreement: 12 samples / 8
    residuals / 4 pair averages / D. D alone agreeing is NOT
    sufficient -- a permuted/compensating residual set with the
    same D must fail here. `a`/`b` are dicts with samples_V,
    dx_uv, pair_avg_uv, D_uv (reference021 / extractor020 shape).
    Returns per-stage booleans + overall; never raises on mere
    disagreement, raises ValueError on wrong stage lengths."""
    stages = {}
    for key, want_len, tol in (("samples_V", 12, tol_v),
                               ("dx_uv", 8, tol_uv),
                               ("pair_avg_uv", 4, tol_uv)):
        va, vb = list(a[key]), list(b[key])
        if len(va) != want_len or len(vb) != want_len:
            raise ValueError(
                f"{key}: lengths {len(va)}/{len(vb)} != {want_len} "
                "(12 samples / 8 residuals / 4 pairs contract)")
        stages[key] = all(abs(x - y) <= tol for x, y in zip(va, vb))
    stages["D_uv"] = abs(a["D_uv"] - b["D_uv"]) <= tol_uv
    stages["all"] = all(stages.values())
    return stages
