# Association and sequential mining

Training transactions encode four tail-aware discovery levels (`Low` <50%, `Elevated` 50–80%, `High` 80–95%,
`Extreme` ≥95%) across eight diverse static and dynamic magnetic drivers selected strictly on Partition 1.
Boolean presence, discretized quantitative levels, multiple measurements per antecedent, HARP-level support counts,
and the broad Outcome versus fine Class hierarchy are preserved. Discovery uses partition 1 and transport
measurements use partition 4.

Apriori joins frequent subsets and prunes supersets when a required subset is infrequent. FP-Growth compresses
transactions into a counted prefix tree and recursively mines conditional paths. Both verify exact itemset and rule agreement.

For antecedent A and consequent B, support is P(A∩B), confidence is P(B|A), lift is P(B|A)/P(B),
leverage is P(A∩B) − P(A)P(B), and conviction is (1 − P(B))/(1 − P(B|A)).
HARP match counts audit whether window-level support spans multiple distinct active regions.

| algorithm | itemsets | rules | major_rules | best_major_lift | mining_seconds | itemsets_agree |
| --- | --- | --- | --- | --- | --- | --- |
| Apriori | 517 | 256 | 11 | 20.6 | 0.7215 | True |
| FP-Growth | 517 | 256 | 11 | 20.6 | 0.852 | True |

## Highest-discovery-lift M/X signatures

| antecedent | matches | harp_matches | support | confidence | lift | validation_matches | validation_harp_matches | validation_confidence | validation_lift |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ABSNJZH__range=Extreme + R_VALUE__min=Extreme | 1854 | 47 | 0.008413 | 0.3296 | 20.6 | 1665 | 28 | 0.3766 | 17.76 |
| ABSNJZH__range=Extreme + R_VALUE__max=Extreme | 1917 | 48 | 0.008633 | 0.3271 | 20.44 | 1650 | 31 | 0.3909 | 18.43 |
| ABSNJZH__range=Extreme + MEANJZD__volatility=Low | 3569 | 82 | 0.0111 | 0.2258 | 14.11 | 3109 | 56 | 0.2525 | 11.9 |
| ABSNJZH__range=Extreme | 3632 | 85 | 0.01115 | 0.223 | 13.94 | 3165 | 56 | 0.2531 | 11.93 |
| R_VALUE__max=Extreme + R_VALUE__min=Extreme | 3314 | 77 | 0.00939 | 0.2058 | 12.86 | 2712 | 58 | 0.2614 | 12.33 |
| MEANJZD__volatility=Low + R_VALUE__max=Extreme | 3635 | 84 | 0.01001 | 0.2 | 12.5 | 2950 | 58 | 0.2519 | 11.88 |
| R_VALUE__max=Extreme | 3635 | 84 | 0.01001 | 0.2 | 12.5 | 2950 | 58 | 0.2519 | 11.88 |
| MEANJZD__volatility=Low + R_VALUE__min=Extreme | 3632 | 83 | 0.009693 | 0.1938 | 12.11 | 2949 | 62 | 0.2431 | 11.46 |

11 of 11 discovery major-outcome rules had validation lift above one.
Sample size and effects can differ by partition. Frozen indicators were ranked before validation.

## Ordered signatures

Each 12-hour observation is divided into four non-overlapping three-hour segments. Segment medians of
TOTUSJH (current helicity) and MEANSHR (magnetic shear) map to tail-aware `Low`/`High`/`Extreme` states
(75th/93rd discovery percentiles). PrefixSpan grows ordered subsequences via projected databases and may skip segments.
Contiguous N-grams require consecutive states. Both persistent-extreme and dynamic state-transition patterns are tracked.

| algorithm | patterns |
| --- | --- |
| N-gram | 29 |
| PrefixSpan | 30 |

| algorithm | pattern | is_transition | harp_matches | antecedent_support | confidence | lift | validation_lift |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PrefixSpan | Helicity:Extreme/Shear:Extreme → Helicity:Extreme/Shear:Extreme | False | 23 | 0.01837 | 0.2556 | 15.98 | 15.81 |
| N-gram | Helicity:Extreme/Shear:Extreme → Helicity:Extreme/Shear:Extreme | False | 22 | 0.01811 | 0.2548 | 15.92 | 15.87 |
| PrefixSpan | Helicity:Extreme/Shear:Extreme → Helicity:Extreme/Shear:Extreme → Helicity:Extreme/Shear:Extreme | False | 21 | 0.01641 | 0.2517 | 15.73 | 16.12 |
| N-gram | Helicity:Extreme/Shear:Extreme → Helicity:Extreme/Shear:Extreme → Helicity:Extreme/Shear:Extreme | False | 21 | 0.01623 | 0.2485 | 15.53 | 16.33 |
| N-gram | Helicity:Extreme/Shear:High → Helicity:Extreme/Shear:High | False | 40 | 0.04054 | 0.1172 | 7.324 | 10.12 |
| N-gram | Helicity:Extreme/Shear:High → Helicity:Extreme/Shear:High → Helicity:Extreme/Shear:High | False | 40 | 0.03596 | 0.1172 | 7.322 | 10.48 |
| PrefixSpan | Helicity:Extreme/Shear:High → Helicity:Extreme/Shear:High | False | 40 | 0.04117 | 0.1164 | 7.274 | 10.05 |
| PrefixSpan | Helicity:Extreme/Shear:High → Helicity:Extreme/Shear:High → Helicity:Extreme/Shear:High | False | 40 | 0.0369 | 0.1153 | 7.206 | 10.39 |
| N-gram | Helicity:Extreme/Shear:Low → Helicity:Extreme/Shear:Low → Helicity:Extreme/Shear:Low | False | 23 | 0.01188 | 0.1031 | 6.446 | 3.206 |
| PrefixSpan | Helicity:Extreme/Shear:Low → Helicity:Extreme/Shear:Low → Helicity:Extreme/Shear:Low | False | 25 | 0.01214 | 0.1009 | 6.307 | 3.143 |
