"""Frequent-set, association-rule and sequential pattern discovery."""

from collections import Counter, defaultdict
from itertools import combinations
from math import ceil
from time import perf_counter

import joblib
import numpy as np
import pandas as pd

from .common import MODELS, atomic, config, save_table
from .features import CONVENTIONAL
from .protocol import partition

RULE_PATH = MODELS / "patterns.joblib"
DELIMITER = " + "
OUTCOME = "Outcome=Major"
RULE_LABELS = np.array(["Low", "Elevated", "High", "Extreme"])
SEQ_LABELS = np.array(["Low", "High", "Extreme"])
SEQ_PAIR = ("TOTUSJH", "MEANSHR")
DYNAMIC_SUFFIXES = ("__slope", "__change", "__volatility", "__max_step")


def fit_tail_cuts(values, quantiles=(0.50, 0.80, 0.95)):
    """Compute strictly increasing tail-aware quantile edges on discovery data."""
    arr = np.asarray(values, dtype=float)
    finite = arr[np.isfinite(arr)]
    if finite.size == 0:
        return np.arange(len(quantiles), dtype=float)
    floor = float(np.min(finite))
    above = finite[finite > floor]
    cuts = np.quantile(finite, quantiles).astype(float)
    # Handle zero-inflated / mass-point distributions (e.g., R_VALUE == 0 for >50% quiet ARs)
    if (not np.all(np.diff(cuts) > 0) or cuts[0] <= floor) and above.size >= 10:
        first = float(floor + (above.min() - floor) * 0.5)
        if not np.all(np.diff(cuts) > 0):
            inner_q = np.linspace(0.35, 0.85, len(quantiles) - 1)
            pos_cuts = np.quantile(above, inner_q)
            cuts = np.concatenate([[first], pos_cuts])
        else:
            cuts[0] = min(first, float(0.5 * (floor + cuts[1])))
    # Guarantee strict monotonicity even for pathological distributions
    for i in range(1, len(cuts)):
        if cuts[i] <= cuts[i - 1]:
            cuts[i] = np.nextafter(cuts[i - 1], np.inf)
    return cuts


def select_rule_inputs(discovery, max_static=5, max_dynamic=3):
    """Select diverse static and dynamic magnetic drivers strictly on Partition 1."""
    candidates = [c for c in CONVENTIONAL
                  if not c.startswith(("window__", "HC_ANGLE__")) and c in discovery.columns
                  and discovery[c].nunique() > 10]
    y = discovery.target.to_numpy(dtype=float)
    # Fast univariate Spearman-style rank correlation with discovery target
    scores = {}
    for col in candidates:
        s = discovery[col]
        if s.isna().mean() > 0.25:
            continue
        r = s.rank(pct=True).corr(pd.Series(y, index=discovery.index))
        if np.isfinite(r):
            scores[col] = abs(float(r))
    ranked = sorted(scores, key=scores.get, reverse=True)
    # Build correlation matrix only over top-40 ranked candidates for speed
    pool = ranked[:40]
    corr = discovery[pool].corr(method="spearman").abs()

    static_chosen, dynamic_chosen = [], []
    used_params = Counter()

    for col in pool:
        param = col.split("__")[0]
        is_dyn = col.endswith(DYNAMIC_SUFFIXES)
        if is_dyn:
            if len(dynamic_chosen) >= max_dynamic:
                continue
        else:
            if len(static_chosen) >= max_static:
                continue
        if used_params[param] >= 2:
            continue
        existing = static_chosen + dynamic_chosen
        if all(corr.loc[col, prev] < 0.85 for prev in existing):
            (dynamic_chosen if is_dyn else static_chosen).append(col)
            used_params[param] += 1
        if len(static_chosen) >= max_static and len(dynamic_chosen) >= max_dynamic:
            break

    # Backfill dynamic features if fewer than max_dynamic were in top 40
    if len(dynamic_chosen) < max_dynamic:
        dyn_pool = [c for c in ranked if c.endswith(DYNAMIC_SUFFIXES) and c not in dynamic_chosen][:25]
        if dyn_pool:
            all_cols = list(dict.fromkeys(static_chosen + dynamic_chosen + dyn_pool))
            dcorr = discovery[all_cols].corr(method="spearman").abs()
            for col in dyn_pool:
                param = col.split("__")[0]
                if used_params[param] >= 2:
                    continue
                if all(dcorr.loc[col, prev] < 0.85 for prev in static_chosen + dynamic_chosen):
                    dynamic_chosen.append(col)
                    used_params[param] += 1
                if len(dynamic_chosen) >= max_dynamic:
                    break
    return static_chosen + dynamic_chosen


def apriori(transactions, minimum, max_len):
    inverted = defaultdict(set)
    for tid, row in enumerate(transactions):
        for item in row:
            inverted[(item,)].add(tid)
    level = {k: v for k, v in inverted.items() if len(v) >= minimum}
    counts = {key: len(ids) for key, ids in level.items()}
    for size in range(2, max_len + 1):
        candidates = {}
        for left, right in combinations(sorted(level), 2):
            if left[:-1] != right[:-1]:
                continue
            candidate = left + (right[-1],)
            if all(k in level for k in combinations(candidate, size - 1)):
                both = level[left] & level[right]
                if len(both) >= minimum:
                    candidates[candidate] = both
        level = candidates
        counts.update({k: len(v) for k, v in level.items()})
    return counts


class FPNode:
    def __init__(self, item=None, parent=None):
        self.item = item
        self.parent = parent
        self.count = 0
        self.children = {}


def fp_growth(transactions, minimum, max_len):
    found = {}

    def mine(paths, suffix):
        frequency = Counter()
        for path, weight in paths:
            for item in path:
                frequency[item] += weight
        frequent = {item: n for item, n in frequency.items() if n >= minimum}
        root, links = FPNode(), defaultdict(list)
        for path, weight in paths:
            node = root
            for item in sorted((i for i in path if i in frequent), key=lambda i: (-frequent[i], i)):
                if item not in node.children:
                    node.children[item] = FPNode(item, node)
                    links[item].append(node.children[item])
                node = node.children[item]
                node.count += weight
        for item in sorted(frequent, key=lambda i: (frequent[i], i)):
            extension = (*suffix, item)
            found[tuple(sorted(extension))] = frequent[item]
            if len(extension) >= max_len:
                continue
            projected = []
            for leaf in links[item]:
                parent, path = leaf.parent, []
                while parent.item is not None:
                    path.append(parent.item)
                    parent = parent.parent
                if path:
                    projected.append((path, leaf.count))
            if projected:
                mine(projected, extension)

    mine([(row, 1) for row in transactions], ())
    return found


def prefixspan(sequences, minimum, max_len):
    """Count ordered subsequences once per window using earliest occurrences."""
    results = {}

    def grow(prefix, projections):
        extensions = defaultdict(list)
        for seq, start in projections:
            seen = set()
            for i in range(start, len(seq)):
                item = seq[i]
                if item not in seen:
                    extensions[item].append((seq, i + 1))
                    seen.add(item)
        for item, projected in extensions.items():
            if len(projected) >= minimum:
                pattern = (*prefix, item)
                results[pattern] = len(projected)
                if len(pattern) < max_len:
                    grow(pattern, projected)

    grow((), [(seq, 0) for seq in sequences])
    return results


def contains_sequence(seq, pattern, contiguous=False):
    if contiguous:
        return any(tuple(seq[i:i + len(pattern)]) == pattern for i in range(len(seq) - len(pattern) + 1))
    found = 0
    for state in seq:
        if found < len(pattern) and state == pattern[found]:
            found += 1
    return found == len(pattern)


def rule_metrics(matches, outcomes, harps=None):
    n = len(matches)
    antecedent, consequent = int(matches.sum()), int(outcomes.sum())
    both = int((matches & outcomes).sum())
    a, b, joint = antecedent / n, consequent / n, both / n
    confidence = both / antecedent if antecedent else np.nan
    out = dict(
        n_observations=n, matches=antecedent, joint_count=both, support=joint,
        antecedent_support=a, consequent_support=b, confidence=confidence,
        lift=confidence / b if b else np.nan, leverage=joint - a * b,
        conviction=(1 - b) / (1 - confidence) if confidence != 1 else np.inf,
    )
    if harps is not None:
        h = np.asarray(harps)
        total_harps = max(len(np.unique(h)), 1)
        out["harp_matches"] = int(len(np.unique(h[matches]))) if antecedent else 0
        out["harp_joint"] = int(len(np.unique(h[matches & outcomes]))) if both else 0
        out["harp_support"] = out["harp_joint"] / total_harps
    return out


def levels(values, cuts, labels=RULE_LABELS):
    x = np.asarray(values, dtype=float)
    return np.where(np.isfinite(x), labels[np.searchsorted(cuts, x, side="right")], "Missing")


def transactions(frame, cuts, labels=RULE_LABELS):
    columns = [[f"{name}={v}" for v in levels(frame[name], cut, labels)] for name, cut in cuts.items()]
    return [frozenset(v for v in row if not v.endswith("=Missing")) for row in zip(*columns)]


def sequences(frame, cuts, pair=SEQ_PAIR, labels=SEQ_LABELS):
    states = [
        [levels(frame[f"{name}__segment{i}"], cuts[name], labels) for i in range(4)]
        for name in pair
    ]
    left_tag = "Helicity" if pair[0] == "TOTUSJH" else pair[0]
    right_tag = "Shear" if pair[1] == "MEANSHR" else pair[1]
    return [tuple(f"{left_tag}:{states[0][i][r]}/{right_tag}:{states[1][i][r]}" for i in range(4))
            for r in range(len(frame))]


def pattern_features(frame, bundle):
    r_labels = np.asarray(bundle.get("rule_labels", RULE_LABELS))
    s_labels = np.asarray(bundle.get("seq_labels", SEQ_LABELS))
    pair = tuple(bundle.get("seq_pair", SEQ_PAIR))
    tx = transactions(frame, bundle["cuts"], r_labels)
    seq = sequences(frame, bundle["sequence_cuts"], pair, s_labels)
    columns = {}
    for index, pattern in enumerate(bundle["rules"], 1):
        items = set(pattern)
        columns[f"rule_{index:02}"] = np.fromiter((items <= row for row in tx), dtype=np.int8)
    for index, pattern in enumerate(bundle["sequences"], 1):
        columns[f"sequence_{index:02}"] = np.fromiter(
            (contains_sequence(row, pattern) for row in seq), dtype=np.int8)
    return pd.DataFrame(columns, index=frame.index)


def _select_diverse_rules(major_frame, limit):
    """Pick high-lift, HARP-supported major-flare rules while avoiding single-item repetition."""
    pool = major_frame[(major_frame.lift > 1.5) & (major_frame.harp_matches >= 12)].copy()
    if pool.empty:
        pool = major_frame[major_frame.lift > 1.0].copy()
    chosen, item_uses = [], Counter()
    for row in pool.itertuples(index=False):
        tokens = tuple(row.antecedent.split(DELIMITER))
        # Prefer multi-item rules and cap how often a single token dominates the indicator set
        if any(item_uses[t] >= 3 for t in tokens):
            continue
        chosen.append(tokens)
        for t in tokens:
            item_uses[t] += 1
        if len(chosen) >= limit:
            break
    if len(chosen) < limit:
        for row in pool.itertuples(index=False):
            tokens = tuple(row.antecedent.split(DELIMITER))
            if tokens not in chosen:
                chosen.append(tokens)
            if len(chosen) >= limit:
                break
    return chosen


def _select_diverse_sequences(seq_frame, limit=6):
    """Retain both dynamic state-transition buildup sequences and persistent extreme sequences."""
    pool = seq_frame[(seq_frame.algorithm == "PrefixSpan") & (seq_frame.lift > 1.2)
                     & (seq_frame.harp_matches >= 10)].copy()
    if pool.empty:
        pool = seq_frame[(seq_frame.algorithm == "PrefixSpan") & (seq_frame.lift > 1.0)].copy()
    transitions = pool[pool.is_transition]
    persistent = pool[~pool.is_transition]
    chosen = []
    # Reserve up to half of slots for dynamic transition patterns (state changes across 3h bins)
    for src, cap in [(transitions, limit // 2), (persistent, limit - min(len(transitions), limit // 2))]:
        added = 0
        for row in src.itertuples(index=False):
            pat = tuple(row.pattern.split(" → "))
            if pat not in chosen:
                chosen.append(pat)
                added += 1
            if added >= cap or len(chosen) >= limit:
                break
    # Fill any remaining slots by overall lift
    for row in pool.itertuples(index=False):
        pat = tuple(row.pattern.split(" → "))
        if pat not in chosen:
            chosen.append(pat)
        if len(chosen) >= limit:
            break
    return chosen


def run_patterns():
    settings = config("model")
    train, valid = partition(1), partition(4)
    rule_inputs = select_rule_inputs(train, max_static=5, max_dynamic=3)
    cuts = {name: fit_tail_cuts(train[name], (0.50, 0.80, 0.95)) for name in rule_inputs}
    train_tx = transactions(train, cuts, RULE_LABELS)
    valid_tx = transactions(valid, cuts, RULE_LABELS)
    annotated = [
        row | {f"Outcome={'Major' if target else 'Non-major'}", f"Class={cls}"}
        for row, target, cls in zip(train_tx, train.target, train.flare_class)
    ]
    train_y = {"Outcome=Major": train.target.eq(1), "Outcome=Non-major": train.target.eq(0),
               **{f"Class={cls}": train.flare_class.eq(cls) for cls in train.flare_class.unique()}}
    valid_y = {"Outcome=Major": valid.target.eq(1), "Outcome=Non-major": valid.target.eq(0),
               **{f"Class={cls}": valid.flare_class.eq(cls) for cls in train.flare_class.unique()}}
    train_harps, valid_harps = train.harp.to_numpy(), valid.harp.to_numpy()

    minimum = ceil(len(train) * settings["rule_min_support"])
    itemsets, rules, summaries, outputs = [], [], [], []
    for label, algorithm in [("Apriori", apriori), ("FP-Growth", fp_growth)]:
        start = perf_counter()
        counts = algorithm(annotated, minimum, settings["rule_max_itemset"])
        seconds = perf_counter() - start
        outputs.append(counts)
        before = len(rules)
        for entries, count in counts.items():
            itemsets.append(dict(algorithm=label, items=DELIMITER.join(entries),
                                 length=len(entries), count=count, support=count / len(train)))
            outcomes = set(entries) & train_y.keys()
            antecedent = sorted(set(entries) - outcomes)
            if len(outcomes) != 1 or not antecedent:
                continue
            outcome = next(iter(outcomes))
            aset = set(antecedent)
            if count / counts[tuple(antecedent)] < settings["rule_min_confidence"]:
                continue
            t_metrics = rule_metrics(np.array([aset <= row for row in train_tx]),
                                     train_y[outcome].to_numpy(), train_harps)
            v_metrics = rule_metrics(np.array([aset <= row for row in valid_tx]),
                                     valid_y[outcome].to_numpy(), valid_harps)
            rules.append(dict(algorithm=label, antecedent=DELIMITER.join(antecedent),
                              consequent=outcome, **t_metrics,
                              **{f"validation_{k}": v for k, v in v_metrics.items()}))
        this_rules = rules[before:]
        major = [row for row in this_rules if row["consequent"] == OUTCOME]
        summaries.append(dict(algorithm=label, itemsets=len(counts), rules=len(this_rules),
                              major_rules=len(major), best_major_lift=max((r["lift"] for r in major), default=np.nan),
                              mining_seconds=seconds))
    if outputs[0] != outputs[1]:
        raise ValueError("Apriori and FP-Growth did not agree under equal settings")
    frame = pd.DataFrame(rules).sort_values(["lift", "support", "antecedent"], ascending=[False, False, True])
    save_table("rules/association_rules.csv", frame)
    save_table("rules/frequent_itemsets.csv", pd.DataFrame(itemsets))
    save_table("rules/algorithm_comparison.csv", pd.DataFrame(summaries).assign(itemsets_agree=True))

    major_apr = frame[(frame.algorithm == "Apriori") & (frame.consequent == OUTCOME)]
    chosen_rules = _select_diverse_rules(major_apr, settings["pattern_features"])

    seq_cuts = {
        name: fit_tail_cuts(train[[f"{name}__segment{i}" for i in range(4)]].to_numpy().ravel(), (0.75, 0.93))
        for name in SEQ_PAIR
    }
    t_seq = sequences(train, seq_cuts, SEQ_PAIR, SEQ_LABELS)
    v_seq = sequences(valid, seq_cuts, SEQ_PAIR, SEQ_LABELS)
    seq_min = ceil(len(train) * settings["sequential_min_support"])
    prefixes = prefixspan(t_seq, seq_min, 3)
    ngrams = Counter(ngram for seq in t_seq for ngram in {
        seq[i:i + n] for n in (2, 3) for i in range(len(seq) - n + 1)
    })
    sequential = []
    for method, patterns, contiguous in [("PrefixSpan", prefixes, False), ("N-gram", ngrams, True)]:
        for pattern, count in patterns.items():
            if len(pattern) < 2 or count < seq_min or any("Missing" in s for s in pattern):
                continue
            t_metrics = rule_metrics(np.array([contains_sequence(s, pattern, contiguous) for s in t_seq]),
                                     train.target.eq(1).to_numpy(), train_harps)
            v_metrics = rule_metrics(np.array([contains_sequence(s, pattern, contiguous) for s in v_seq]),
                                     valid.target.eq(1).to_numpy(), valid_harps)
            sequential.append(dict(
                algorithm=method, pattern=" → ".join(pattern), length=len(pattern),
                is_transition=len(set(pattern)) > 1, **t_metrics,
                **{f"validation_{k}": v for k, v in v_metrics.items()},
            ))
    seq_frame = pd.DataFrame(sequential).sort_values(["lift", "antecedent_support", "pattern"],
                                                     ascending=[False, False, True])
    save_table("rules/sequential_patterns.csv", seq_frame)
    chosen_seqs = _select_diverse_sequences(seq_frame, limit=6)

    bundle = {
        "rule_inputs": rule_inputs,
        "rule_labels": list(RULE_LABELS),
        "seq_labels": list(SEQ_LABELS),
        "seq_pair": list(SEQ_PAIR),
        "cuts": cuts,
        "sequence_cuts": seq_cuts,
        "rules": chosen_rules,
        "sequences": chosen_seqs,
    }
    atomic(RULE_PATH, lambda p: joblib.dump(bundle, p))
    mapping = ([{"feature": f"rule_{i:02}", "signature": DELIMITER.join(rule)}
                for i, rule in enumerate(bundle["rules"], 1)] +
               [{"feature": f"sequence_{i:02}", "signature": " → ".join(seq)}
                for i, seq in enumerate(bundle["sequences"], 1)])
    save_table("rules/model_patterns.csv", pd.DataFrame(mapping))
    disc_rows = []
    for name, cut in cuts.items():
        disc_rows.append({"feature": name, "scope": "association",
                          "cut_1": cut[0], "cut_2": cut[1], "cut_3": cut[2]})
    for name, cut in seq_cuts.items():
        disc_rows.append({"feature": name, "scope": "sequence",
                          "cut_1": cut[0], "cut_2": cut[1], "cut_3": np.nan})
    save_table("rules/discretization.csv", pd.DataFrame(disc_rows))
    print(f"Patterns: {len(frame) // 2:,} unique rules ({len(major_apr)} major), "
          f"{len(seq_frame):,} sequences ({int(seq_frame.is_transition.sum())} transitions), "
          f"selected {len(chosen_rules)} rules + {len(chosen_seqs)} sequences", flush=True)
