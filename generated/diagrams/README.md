# Generated diagrams

Mermaid diagrams **generated** from `model/elements/` by `tools/build_diagrams.py` (CLAUDE.md §13: diagrams are generated, never hand-drawn). Regenerate to refresh; do not edit by hand.

- `authority-graph.mermaid` — the §3 authority graph: nodes by `authority_class`, edges = `consumes` (the typecheck, visualized).
- `zones.mermaid` — elements by trust zone (HLD §5).
- `planes.mermaid` — elements by architectural plane (SAD §4).

Authority classes: {'control': 4, 'disposer': 5, 'enforcer': 4, 'fallback': 1, 'human_authority': 4, 'observer': 4, 'proposer': 3, 'sourced_truth': 4}. 37 elements total; 29 authority-classed.
