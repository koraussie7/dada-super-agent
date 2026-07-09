#!/usr/bin/env python3
"""Per-provider token usage report for Hermes state.db.

Usage:
    python3 provider-token-report.py             # Last 1 day
    python3 provider-token-report.py 7           # Last 7 days
    python3 provider-token-report.py 1 opencode-go  # Single provider

Outputs a markdown report with per-provider breakdown.
"""
import sqlite3, json, os, sys
from datetime import datetime, timezone

DB = os.path.expanduser("~/.hermes/state.db")
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 1
PROVIDER_FILTER = sys.argv[2] if len(sys.argv) > 2 else None

def report(provider_label, provider_filter):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cutoff = datetime.now(timezone.utc).timestamp() - DAYS * 86400

    if provider_filter:
        rows = conn.execute(
            "SELECT * FROM sessions WHERE billing_provider = ? AND started_at > ?",
            (provider_filter, cutoff)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM sessions WHERE started_at > ?", (cutoff,)
        ).fetchall()

    total_in = sum(r['input_tokens'] or 0 for r in rows)
    total_out = sum(r['output_tokens'] or 0 for r in rows)
    total = total_in + total_out
    sessions = len(rows)
    if provider_filter:
        rows2 = conn.execute(
            "SELECT SUM(input_tokens) as total_in, SUM(output_tokens) as total_out FROM sessions WHERE started_at > ?",
            (cutoff,)
        ).fetchone()
        all_total = (rows2['total_in'] or 0) + (rows2['total_out'] or 0)
        share = f" ({total / all_total * 100:.1f}% of total)" if all_total else ""
    else:
        share = ""

    models = {}
    for r in rows:
        m = r['model'] or 'unknown'
        models.setdefault(m, {'in': 0, 'out': 0, 'sessions': 0})
        models[m]['in'] += r['input_tokens'] or 0
        models[m]['out'] += r['output_tokens'] or 0
        models[m]['sessions'] += 1

    sources = {}
    for r in rows:
        src = r['source'] or 'unknown'
        sources.setdefault(src, {'in': 0, 'out': 0, 'sessions': 0})
        sources[src]['in'] += r['input_tokens'] or 0
        sources[src]['out'] += r['output_tokens'] or 0
        sources[src]['sessions'] += 1

    conn.close()

    lines = [f"📊 {provider_label or 'All Providers'} — Token Usage ({DAYS}d)"]
    lines.append(f"• Sessions: {sessions}  |  Input: {total_in // 1000}K  |  Output: {total_out // 1000}K  |  Total: {total // 1000000}.{(total % 1000000) // 100000:01d}M{share}")
    if models:
        lines.append("• By Model:")
        for m, d in sorted(models.items(), key=lambda x: -(x[1]['in'] + x[1]['out'])):
            t = d['in'] + d['out']
            lines.append(f"  - {m}: {d['sessions']} sessions, {t // 1000}K tokens")
    if sources:
        lines.append("• By Platform:")
        for s, d in sorted(sources.items(), key=lambda x: -(x[1]['in'] + x[1]['out'])):
            t = d['in'] + d['out']
            pct = t / total * 100 if total else 0
            lines.append(f"  - {s}: {t // 1000}K ({pct:.1f}%)")
    return "\n".join(lines)

if not PROVIDER_FILTER:
    conn = sqlite3.connect(DB)
    providers = [r[0] for r in conn.execute("SELECT DISTINCT billing_provider FROM sessions WHERE billing_provider IS NOT NULL").fetchall()]
    conn.close()
    # Also show "all" for comparison
    print(report(f"All Providers ({len(providers)} active)", None))
    print("")
    for p in sorted(providers):
        print("─" * 40)
        print("")
        print(report(p.capitalize(), p))
        print("")
else:
    print(report(PROVIDER_FILTER.capitalize(), PROVIDER_FILTER))
