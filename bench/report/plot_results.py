import os
import glob
import json
from collections import defaultdict
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
RESULTS_DIR = os.path.join(ROOT, 'results')
PLOTS_DIR = os.path.join(ROOT, 'plots')
os.makedirs(PLOTS_DIR, exist_ok=True)

# Target scales to compare apples-to-apples
TARGETS = {
    'bulk_inserts': ('rows', 100000),
    'point_lookups': ('lookups', 10000),
    'range_queries': ('queries', 10000),
    'updates': ('updates', 10000),
}

# Friendly engine labels
LABELS = {
    'sqlite': 'SQLite',
    'sqlcipher': 'SQLCipher',
    'hybrid': 'Hybrid (field-level)',
    'hybrid-indexed': 'Hybrid (indexed selector)'
}


def parse_filename(fname: str):
    # pattern: {workload}_{engine}_{n}.json
    base = os.path.basename(fname)
    if not base.endswith('.json'): return None
    parts = base[:-5].split('_')
    if len(parts) < 3:
        return None
    workload = parts[0]
    # engine may contain hyphens, so engine = join(parts[1:-1])
    n_str = parts[-1]
    engine = '_'.join(parts[1:-1])
    try:
        n = int(n_str)
    except ValueError:
        n = None
    return workload, engine, n


def load_results():
    # data[workload][(engine, n)] = (wall_time, extra)
    data = defaultdict(dict)
    for f in glob.glob(os.path.join(RESULTS_DIR, '*.json')):
        meta = parse_filename(f)
        if not meta:
            continue
        workload, engine, n = meta
        with open(f, 'r') as fh:
            obj = json.load(fh)
        data[workload][(engine, n)] = (obj.get('wall_time_s'), obj.get('extra', {}))
    return data


def select_by_target(entries: dict, workload: str):
    # entries: (engine,n) -> (wall_time, extra)
    if workload not in TARGETS:
        return entries
    key, want = TARGETS[workload]
    out = {}
    for (eng, n), (wt, extra) in entries.items():
        if extra and key in extra and extra[key] == want:
            out[(eng, n)] = (wt, extra)
    return out


def plot_summary_grid(data: dict):
    # Build subplots (2x2) for target scales; if target missing, fall back to whatever exists
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    ax_map = {
        'bulk_inserts': axes[0, 0],
        'point_lookups': axes[0, 1],
        'range_queries': axes[1, 0],
        'updates': axes[1, 1],
    }

    for workload, ax in ax_map.items():
        entries = data.get(workload, {})
        if not entries:
            ax.set_visible(False)
            continue
        tgt = select_by_target(entries, workload)
        use = tgt if tgt else entries
        # Collapse by engine (pick the first matching n for label simplicity)
        engines = sorted(set(eng for eng, _ in use.keys()))
        vals = []
        labels = []
        for eng in engines:
            # pick the best (min wall_time) among scales if multiple
            candidates = [(wt, n) for (e, n), (wt, extra) in use.items() if e == eng]
            if not candidates:
                continue
            wt, n = sorted(candidates)[0]
            vals.append(wt)
            label = LABELS.get(eng, eng)
            labels.append(label)
        bars = ax.bar(labels, vals, color=['#4e79a7', '#f28e2b', '#59a14f', '#e15759'][:len(labels)])
        ax.set_title(workload.replace('_', ' ').title())
        ax.set_ylabel('Wall time (s)')
        ax.grid(axis='y', linestyle='--', alpha=0.4)
        ax.set_axisbelow(True)
        for rect, v in zip(bars, vals):
            ax.text(rect.get_x() + rect.get_width()/2, rect.get_height(), f"{v:.3f}s", ha='center', va='bottom', fontsize=8)

    fig.suptitle('SQLite vs SQLCipher vs Hybrid Benchmarks (WAL, sync=FULL)')
    fig.tight_layout(rect=[0, 0.03, 1, 0.95])
    out_path = os.path.join(PLOTS_DIR, 'summary.png')
    fig.savefig(out_path, dpi=150)
    print(f"Saved plot to {out_path}")


def plot_per_workload(data: dict):
    # For each workload, plot ALL results found (all engines and scales)
    for workload, entries in data.items():
        # Prepare labels like "Engine (n=...)" for clarity
        items = sorted(entries.items(), key=lambda kv: (kv[0][0], kv[0][1] or 0))
        labels = [f"{LABELS.get(eng, eng)} (n={n})" for (eng, n), _ in items]
        vals = [wt for (_, (wt, extra)) in items]

        fig, ax = plt.subplots(figsize=(max(8, 0.4*len(labels)), 6))
        bars = ax.bar(labels, vals, color='#4e79a7')
        ax.set_title(f"{workload.replace('_', ' ').title()} – All Results")
        ax.set_ylabel('Wall time (s)')
        ax.grid(axis='y', linestyle='--', alpha=0.4)
        ax.set_axisbelow(True)
        for tick in ax.get_xticklabels():
            tick.set_rotation(45)
            tick.set_horizontalalignment('right')
        for rect, v in zip(bars, vals):
            ax.text(rect.get_x() + rect.get_width()/2, rect.get_height(), f"{v:.3f}s", ha='center', va='bottom', fontsize=8)
        out_path = os.path.join(PLOTS_DIR, f"{workload}.png")
        fig.tight_layout()
        fig.savefig(out_path, dpi=150)
        print(f"Saved plot to {out_path}")


def main():
    data = load_results()
    plot_summary_grid(data)
    plot_per_workload(data)


if __name__ == '__main__':
    main()

