import os
from pathlib import Path
import re
import tkinter as tk
from tkinter import filedialog, simpledialog
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["DejaVu Serif", "Times New Roman", "Georgia", "serif"],
        "mathtext.fontset": "cm",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.size": 10,
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9,
        "axes.facecolor": "white",
        "axes.edgecolor": "#222222",
        "axes.linewidth": 1.0,
        "axes.grid": True,
        "grid.color": "#999999",
        "grid.linestyle": ":",
        "grid.linewidth": 0.6,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.major.size": 4.0,
        "ytick.major.size": 4.0,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "ytick.minor.visible": True,
        "ytick.minor.size": 2.2,
    }
)

SHOW_SUPTITLE = False
MARKER_COUNT = 10

DEFAULT_RESULTS_DIR = Path("/home/jarc/Desktop/studienarbeit/Results")
DEFAULT_VBH_CASES = ("VBH_TH", "VBH_wCAV", "VBH_G")
DISPLAY_NAMES: dict[str, str] = {
    "VBH_IP": "VBH IP",
    "VBH_TH": "VBH k",
    "VBH_wCAV": "VBH mCAV",
    "VBH_G": "VBH G",
}
REF_LABEL = "Referenz"

# Exact cases from the entropy plot (plus Referenz)
ENTROPY_PLOTTED_CASES: dict[str, set[str]] = {
    "VBH_TH": {"LE2-LE3-LE4"},
    "VBH_wCAV": {"LE2-LE3-LE4"},
    "VBH_G": {"LE2-LE3"},
}

MATRIX_ROWS: tuple[str, ...] = ("LE2", "LE3", "LE4")

# (metric_key, mode, xlabel, out_prefixes, in_prefixes, col_keywords, max_xticks)
# mode: "out" for outlet only, "out_minus_in" for (out - in) difference
MATRIX_COLS = (
    (
        "tt",
        "out",
        r"$T_{\mathrm{tot}}$ [K]",
        ("Ttot_out_H2S_", "ttot_out_h2s_"),
        (),
        ("temperature", "total temperature", "t_tot", "ttot"),
        3,
    ),
    (
        "entropy",
        "out_minus_in",
        r"$\Delta s \left[\frac{\mathrm{J}}{\mathrm{kg}\cdot\mathrm{K}}\right]$",
        ("s_out_H2S_", "s_out_h2s_"),
        ("s_in_H2S_", "s_in_h2s_"),
        ("entropy", "specific entropy", "delta s"),
        None,
    ),
    (
        "efficiency",
        "out",
        r"$\eta_{\mathrm{is}}$ [-]",
        ("eta_is_out_H2S_", "eta_is_out_h2s_"),
        (),
        ("efficiency", "eta"),
        None,
    ),
)

DEFAULT_SAVE_DIR = (
    Path(
        r"C:\Users\PEY-YTF\Desktop\Studienarbeit\studienarbeit\halbzeit_besprechung\graphics"
    )
    if os.name == "nt"
    else Path("/home/jarc/Desktop/studienarbeit/Latex_Thesis_2026_revLW/graphics")
)

LEGEND_ORDER = (
    REF_LABEL,
    "LE2",
    "LE3",
    "LE4",
    "LE2-LE3",
    "LE2-LE4",
    "LE3-LE4",
    "LE2-LE3-LE4",
)

# Positional palette matching the entropy / mass-flow / blade-loading plots
PALETTE_HEX: tuple[str, ...] = (
    "#00E5E5",  # 0: cyan
    "#E6007E",  # 1: magenta
    "#F5E600",  # 2: yellow
    "#00D800",  # 3: green
    "#3B82F6",  # 4: blue
    "#FF7F0E",  # 5: orange
)

PALETTE_MARKERS: tuple[str, ...] = (
    "o",  # 0: circle
    "s",  # 1: square
    "P",  # 2: plus
    "D",  # 3: diamond
    "^",  # 4: triangle up
    "v",  # 5: triangle down
)

LINE_STYLES: tuple[str, ...] = ("-", "--", "-.", ":")
MASSFLOW_MARKER_SIZE: float = float(np.sqrt(46.0))


def format_vbh_display_name(vbh_key: str) -> str:
    """Return thesis display label for a VBH folder key (e.g., VBH_wCAV -> VBH mCAV)."""
    if vbh_key in DISPLAY_NAMES:
        return DISPLAY_NAMES[vbh_key]
    return re.sub(r"\bwCAV\b", "mCAV", vbh_key.replace("_", " "), flags=re.IGNORECASE)


def _normalize_vbh_token(raw: str) -> str:
    """Normalize user-entered VBH design token to canonical folder key where possible."""
    cleaned = raw.strip()
    if not cleaned:
        return ""
    lowered = cleaned.lower().replace("-", "_").replace(" ", "_")
    alias_map = {
        "vbh_ip": "VBH_IP",
        "vbhip": "VBH_IP",
        "ip": "VBH_IP",
        "vbh_th": "VBH_TH",
        "vbhth": "VBH_TH",
        "vbh_k": "VBH_TH",
        "vbhk": "VBH_TH",
        "th": "VBH_TH",
        "k": "VBH_TH",
        "vbh_wcav": "VBH_wCAV",
        "vbh_mcav": "VBH_wCAV",
        "vbhwcav": "VBH_wCAV",
        "vbhmcav": "VBH_wCAV",
        "wcav": "VBH_wCAV",
        "mcav": "VBH_wCAV",
        "vbh_g": "VBH_G",
        "vbhg": "VBH_G",
        "g": "VBH_G",
    }
    return alias_map.get(lowered, cleaned)


def prompt_vbh_selection(
    parent: tk.Misc,
    available_cases: list[tuple[str, Path]],
) -> list[tuple[str, Path]] | None:
    """Prompt user to pick which VBH designs to plot (comma-separated or 'all')."""
    if not available_cases:
        return None

    available_keys = [name for name, _ in available_cases]
    default_keys = [k for k in ENTROPY_PLOTTED_CASES if k in available_keys] or available_keys
    default_input = ", ".join(default_keys)
    options_lines = "\n".join(
        f"  - {name} ({format_vbh_display_name(name)})" for name, _ in available_cases
    )

    response = simpledialog.askstring(
        "Select VBH Designs",
        f"Enter VBH designs to plot (comma-separated, or 'all'):\n"
        f"Available:\n{options_lines}",
        initialvalue=default_input,
        parent=parent,
    )
    if response is None:
        return None

    text = response.strip()
    if not text or text.lower() in {"all", "*"}:
        return available_cases

    requested_tokens = [
        _normalize_vbh_token(tok) for tok in re.split(r"[,\s;]+", text) if tok.strip()
    ]
    selected_set = set(requested_tokens)
    filtered = [(name, path) for name, path in available_cases if name in selected_set]

    for tok in requested_tokens:
        if tok not in available_keys:
            print(f"[Warning] Requested VBH design '{tok}' not found in available folders.")

    if not filtered:
        print("[Warning] No matching VBH designs selected; plotting default selection.")
        return [item for item in available_cases if item[0] in default_keys]

    return filtered


def load_cfx_csv(filepath: Path) -> pd.DataFrame:
    """Load CFX chart CSV starting after [Data], auto-detecting ',' or ';'."""
    lines = filepath.read_text(encoding="utf-8", errors="replace").splitlines()
    data_idx = next(
        (i for i, line in enumerate(lines) if line.strip().lower() == "[data]"),
        -1,
    )
    skiprows = data_idx + 1 if data_idx >= 0 else 0
    header_line = lines[skiprows] if skiprows < len(lines) else ""
    sep = ";" if header_line.count(";") > header_line.count(",") else ","

    df = pd.read_csv(
        filepath,
        sep=sep,
        skiprows=skiprows,
        skipinitialspace=True,
    )
    df.columns = [c.strip() for c in df.columns]
    return df


def extract_stage_tokens(name: str) -> list[str]:
    """Extract normalized stage tokens (normalizes L4 -> LE4)."""
    tokens: list[str] = []
    for raw in re.findall(r"L?E?\d+", name, flags=re.IGNORECASE):
        upper = raw.upper()
        if re.fullmatch(r"L\d+", upper):
            upper = "LE" + upper[1:]
        elif re.fullmatch(r"E\d+", upper):
            upper = "L" + upper
        if upper not in tokens:
            tokens.append(upper)
    return tokens


def canonical_case_label(folder_name: str) -> str:
    """Map folder names like 'le3-l4' or 'le2-3-4' to canonical labels like 'LE3-LE4'."""
    tokens = extract_stage_tokens(folder_name)
    if tokens:
        return "-".join(tokens)
    return folder_name.strip()


def sort_case_labels(labels: list[str]) -> list[str]:
    """Sort labels according to LEGEND_ORDER, keeping any extra labels at the end."""
    order_map = {name: idx for idx, name in enumerate(LEGEND_ORDER)}
    return sorted(
        labels,
        key=lambda lbl: (order_map.get(lbl, len(LEGEND_ORDER)), lbl),
    )


def get_style_for_curve(curve_idx: int) -> tuple[str, str, str]:
    """Return (color, linestyle, marker) matching the entropy plot palette."""
    color = PALETTE_HEX[curve_idx % len(PALETTE_HEX)]
    marker = PALETTE_MARKERS[curve_idx % len(PALETTE_MARKERS)]
    linestyle = LINE_STYLES[curve_idx % len(LINE_STYLES)]
    return color, linestyle, marker


def _marker_indices(n_points: int, count: int = MARKER_COUNT) -> list[int] | int:
    """Return `count` evenly spaced row indices so curves have matching marker counts."""
    if n_points <= 0:
        return count
    if n_points <= count:
        return list(range(n_points))
    return np.unique(np.linspace(0, n_points - 1, count, dtype=int)).tolist()


def resolve_h2s_metric_file(
    folder_dir: Path,
    stage_tag: str,
    file_prefixes: tuple[str, ...],
    metric_key: str,
    station: str,
) -> Path | None:
    """Find hub-to-shroud CSV for a stage, metric, and station ('out' or 'in')."""
    if not folder_dir.exists() or not folder_dir.is_dir():
        return None

    stage_clean = stage_tag.strip()
    stage_variants = {stage_clean, stage_clean.upper(), stage_clean.lower()}

    for prefix in file_prefixes:
        for stg in stage_variants:
            candidate = folder_dir / f"{prefix}{stg}.csv"
            if candidate.exists():
                return candidate

    csv_files = sorted(folder_dir.glob("*.csv"))
    if not csv_files:
        csv_files = sorted(folder_dir.rglob("*.csv"))

    stage_low = stage_clean.lower()
    station_low = station.lower()
    metric_tokens = {
        "tt": (f"ttot_{station_low}_h2s", f"tt_{station_low}_h2s"),
        "entropy": (f"s_{station_low}_h2s",),
        "efficiency": (f"eta_is_{station_low}_h2s",),
    }.get(metric_key, (metric_key,))

    for csv_file in csv_files:
        stem_low = csv_file.stem.lower()
        if not re.search(rf"(?:^|[_-])({re.escape(stage_low)})(?:$|[_-])", stem_low):
            continue
        if any(tok in stem_low for tok in metric_tokens):
            return csv_file

    return None


def _load_single_h2s_series(
    folder_dir: Path,
    stage_tag: str,
    file_prefixes: tuple[str, ...],
    metric_key: str,
    station: str,
    col_keywords: tuple[str, ...],
) -> tuple[pd.Series, pd.Series, Path] | None:
    """Load (span, values, resolved_path) from a single H2S CSV."""
    csv_path = resolve_h2s_metric_file(
        folder_dir, stage_tag, file_prefixes, metric_key, station=station
    )
    if csv_path is None:
        return None

    try:
        df = load_cfx_csv(csv_path)
    except Exception as exc:
        print(f"[Warning] Failed reading '{csv_path}': {exc}")
        return None

    if df.empty or len(df.columns) < 2:
        print(f"[Warning] Unexpected columns {list(df.columns)} in '{csv_path}'")
        return None

    span_col = next(
        (c for c in df.columns if "span" in c.strip().lower()),
        df.columns[-1],
    )
    val_cols = [c for c in df.columns if c != span_col]
    if not val_cols:
        print(f"[Warning] Missing value column in '{csv_path}'")
        return None

    val_col = next(
        (c for c in val_cols if any(kw in c.strip().lower() for kw in col_keywords)),
        val_cols[0],
    )
    span_vals = pd.to_numeric(df[span_col], errors="coerce")
    metric_vals = pd.to_numeric(df[val_col], errors="coerce")
    valid = (
        pd.DataFrame({"span": span_vals, "val": metric_vals})
        .dropna()
        .groupby("span", as_index=False)["val"]
        .mean()
        .sort_values(by="span", ascending=True)
        .reset_index(drop=True)
    )
    if valid.empty:
        print(f"[Warning] No numeric data rows found in '{csv_path}'")
        return None

    return valid["span"], valid["val"], csv_path


def load_h2s_col_series(
    folder_dir: Path,
    stage_tag: str,
    metric_key: str,
    mode: str,
    out_prefixes: tuple[str, ...],
    in_prefixes: tuple[str, ...],
    col_keywords: tuple[str, ...],
    debug_tag: str | None = None,
) -> tuple[pd.Series, pd.Series] | None:
    """Load outlet values ('out') or outlet-minus-inlet difference ('out_minus_in')."""
    out_data = _load_single_h2s_series(
        folder_dir, stage_tag, out_prefixes, metric_key, "out", col_keywords
    )
    if out_data is None:
        return None

    out_span, out_vals, out_path = out_data

    if mode != "out_minus_in":
        if debug_tag:
            print(f"[Plot] {debug_tag} -> {out_path.resolve()}")
        return out_span, out_vals

    in_data = _load_single_h2s_series(
        folder_dir, stage_tag, in_prefixes, metric_key, "in", col_keywords
    )
    if in_data is None:
        return None

    in_span, in_vals, in_path = in_data
    low_span = max(float(out_span.min()), float(in_span.min()))
    high_span = min(float(out_span.max()), float(in_span.max()))
    if high_span <= low_span:
        return None

    combined_spans = np.unique(
        np.concatenate([out_span.to_numpy(dtype=float), in_span.to_numpy(dtype=float)])
    )
    common_span = combined_spans[
        (combined_spans >= low_span) & (combined_spans <= high_span)
    ]
    if len(common_span) < 2:
        common_span = np.linspace(low_span, high_span, 100)

    out_interp = np.interp(
        common_span, out_span.to_numpy(dtype=float), out_vals.to_numpy(dtype=float)
    )
    in_interp = np.interp(
        common_span, in_span.to_numpy(dtype=float), in_vals.to_numpy(dtype=float)
    )
    delta_vals = out_interp - in_interp

    if debug_tag:
        print(
            f"[Plot] {debug_tag} -> out={out_path.resolve()} | in={in_path.resolve()}"
        )

    return pd.Series(common_span), pd.Series(delta_vals)


def resolve_results_and_designs(
    results_dir: Path = DEFAULT_RESULTS_DIR,
) -> tuple[Path, Path | None, list[tuple[str, Path]]] | None:
    """Locate Results, Reference_Setup, and selected VBH folders."""
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    active_results = results_dir
    if not active_results.exists():
        picked = filedialog.askdirectory(
            title="Select Results Folder",
            initialdir=str(Path.home()),
        )
        if not picked:
            root.destroy()
            return None
        active_results = Path(picked)

    ref_dir = active_results / "Reference_Setup"
    ref_existing = ref_dir if ref_dir.exists() else None

    available_cases: list[tuple[str, Path]] = []
    for name in DEFAULT_VBH_CASES:
        p = active_results / name
        if p.is_dir():
            available_cases.append((name, p))

    for p in sorted(active_results.iterdir()):
        if (
            p.is_dir()
            and p.name != "Reference_Setup"
            and (p.name, p) not in available_cases
        ):
            available_cases.append((p.name, p))

    if not available_cases:
        root.destroy()
        print(f"[Error] No VBH folders found in {active_results}.")
        return None

    selected_cases = prompt_vbh_selection(root, available_cases)
    root.destroy()

    if selected_cases is None:
        return None

    return active_results, ref_existing, selected_cases


def _plot_series_on_ax(
    ax: plt.Axes,
    x_vals: pd.Series,
    y_vals: pd.Series,
    label: str,
    color: str,
    linestyle: str,
    marker: str | None,
    legend_entries: dict[str, object],
    is_ref: bool = False,
) -> None:
    if is_ref:
        (line,) = ax.plot(
            x_vals,
            y_vals,
            linestyle=(0, (4, 2.5)),
            linewidth=1.4,
            color="#111111",
            zorder=10,
            label=label,
        )
    else:
        markevery = _marker_indices(len(y_vals), count=MARKER_COUNT) if marker else None
        (line,) = ax.plot(
            x_vals,
            y_vals,
            linestyle=linestyle,
            marker=marker,
            markevery=markevery,
            markersize=MASSFLOW_MARKER_SIZE,
            markerfacecolor=color if marker else None,
            markeredgecolor="#1A1A1A" if marker else None,
            markeredgewidth=0.65 if marker else None,
            linewidth=1.15,
            alpha=0.95,
            color=color,
            zorder=2,
            label=label,
        )
    legend_entries.setdefault(label, line)


def plot_h2s_3x3_le_metrics(
    ref_dir: Path | None,
    vbh_cases: list[tuple[str, Path]],
    include_ref: bool = True,
    allowed_cases_by_design: dict[str, set[str]] | None = ENTROPY_PLOTTED_CASES,
    save_path: Path | None = None,
) -> None:
    """3x3 H2S matrix: rows = LE2, LE3, LE4; cols = T_tot(out), delta_s(out-in), eta_is(out)."""
    nrows = len(MATRIX_ROWS)
    fig, axes = plt.subplots(
        nrows=nrows,
        ncols=3,
        sharex="col",
        sharey=True,
        figsize=(9, 3 * nrows),
        squeeze=False,
    )

    curve_specs: list[tuple[str, str, str, Path, tuple[str, str, str]]] = []
    curve_idx = 0
    for vbh_key, case_dir in vbh_cases:
        disp_design = format_vbh_display_name(vbh_key)
        allowed_cfgs = (
            allowed_cases_by_design.get(vbh_key)
            if allowed_cases_by_design is not None
            else None
        )
        subs: list[tuple[str, str, Path]] = []
        for p in sorted(case_dir.iterdir()):
            if p.is_dir():
                canon_label = canonical_case_label(p.name)
                if allowed_cfgs is not None and canon_label not in allowed_cfgs:
                    continue
                subs.append((canon_label, p.name, p))
        subs.sort(key=lambda item: sort_case_labels([item[0]]).index(item[0]))

        for canon_label, raw_folder_name, sub_dir in subs:
            style = get_style_for_curve(curve_idx)
            curve_idx += 1
            curve_specs.append((disp_design, canon_label, raw_folder_name, sub_dir, style))

    legend_entries: dict[str, object] = {}
    col_x_mins: list[float | None] = [None] * 3
    col_x_maxs: list[float | None] = [None] * 3

    for row_idx, stage_tag in enumerate(MATRIX_ROWS):
        for col_idx, (
            metric_key,
            mode,
            xlabel,
            out_prefixes,
            in_prefixes,
            col_keywords,
            max_xticks,
        ) in enumerate(MATRIX_COLS):
            ax = axes[row_idx, col_idx]
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            if mode == "out_minus_in":
                ax.axvline(0.0, color="#777777", linestyle="-", linewidth=0.75, zorder=1)

            for disp_design, canon_label, raw_folder_name, sub_dir, style in curve_specs:
                case_label = f"{disp_design} — {canon_label}"
                series = load_h2s_col_series(
                    sub_dir,
                    stage_tag=stage_tag,
                    metric_key=metric_key,
                    mode=mode,
                    out_prefixes=out_prefixes,
                    in_prefixes=in_prefixes,
                    col_keywords=col_keywords,
                    debug_tag=f"{stage_tag} | {metric_key} ({mode}) | {case_label}",
                )
                if series is None:
                    avail = [f.name for f in sorted(sub_dir.glob("*.csv"))[:6]]
                    print(
                        f"[Warning] Missing {metric_key} ({mode}) H2S ({stage_tag}) in "
                        f"'{disp_design}/{raw_folder_name}' (sample CSVs: {avail})"
                    )
                    continue

                span_vals, val_vals = series
                if not val_vals.empty:
                    cur_min = float(val_vals.min())
                    cur_max = float(val_vals.max())
                    col_x_mins[col_idx] = (
                        cur_min if col_x_mins[col_idx] is None else min(col_x_mins[col_idx], cur_min)
                    )
                    col_x_maxs[col_idx] = (
                        cur_max if col_x_maxs[col_idx] is None else max(col_x_maxs[col_idx], cur_max)
                    )

                color, linestyle, marker = style
                _plot_series_on_ax(
                    ax,
                    val_vals,
                    span_vals,
                    label=case_label,
                    color=color,
                    linestyle=linestyle,
                    marker=marker,
                    legend_entries=legend_entries,
                    is_ref=False,
                )

            if include_ref and ref_dir is not None:
                ref_series = None
                for _, _, raw_folder_name, _, _ in curve_specs:
                    ref_subdir = ref_dir / raw_folder_name
                    if ref_subdir.is_dir():
                        ref_series = load_h2s_col_series(
                            ref_subdir,
                            stage_tag=stage_tag,
                            metric_key=metric_key,
                            mode=mode,
                            out_prefixes=out_prefixes,
                            in_prefixes=in_prefixes,
                            col_keywords=col_keywords,
                            debug_tag=f"{stage_tag} | {metric_key} ({mode}) | {REF_LABEL}",
                        )
                        if ref_series is not None:
                            break

                if ref_series is None:
                    ref_series = load_h2s_col_series(
                        ref_dir,
                        stage_tag=stage_tag,
                        metric_key=metric_key,
                        mode=mode,
                        out_prefixes=out_prefixes,
                        in_prefixes=in_prefixes,
                        col_keywords=col_keywords,
                        debug_tag=f"{stage_tag} | {metric_key} ({mode}) | {REF_LABEL}",
                    )

                if ref_series is not None:
                    r_span, r_val = ref_series
                    if not r_val.empty:
                        cur_min = float(r_val.min())
                        cur_max = float(r_val.max())
                        col_x_mins[col_idx] = (
                            cur_min if col_x_mins[col_idx] is None else min(col_x_mins[col_idx], cur_min)
                        )
                        col_x_maxs[col_idx] = (
                            cur_max if col_x_maxs[col_idx] is None else max(col_x_maxs[col_idx], cur_max)
                        )

                    _plot_series_on_ax(
                        ax,
                        r_val,
                        r_span,
                        label=REF_LABEL,
                        color="#111111",
                        linestyle=(0, (4, 2.5)),
                        marker=None,
                        legend_entries=legend_entries,
                        is_ref=True,
                    )

            if row_idx == nrows - 1:
                ax.set_xlabel(xlabel, labelpad=3)

            if col_idx == 0:
                ax.set_ylabel(
                    f"{stage_tag}\nRelative Kanalhöhe [-]",
                    labelpad=4,
                )

            ax.set_ylim(0.0, 1.0)
            if max_xticks is not None:
                ax.xaxis.set_major_locator(ticker.MaxNLocator(nbins=max_xticks))

    for col_idx in range(3):
        x_min_val = col_x_mins[col_idx]
        x_max_val = col_x_maxs[col_idx]
        if x_min_val is not None and x_max_val is not None:
            if x_max_val == x_min_val:
                pad = max(abs(x_min_val) * 0.05, 1e-3)
            else:
                pad = 0.02 * (x_max_val - x_min_val)
            axes[0, col_idx].set_xlim(x_min_val - pad, x_max_val + pad)

    labels = list(legend_entries.keys())
    if REF_LABEL in labels:
        labels = [REF_LABEL] + [lbl for lbl in labels if lbl != REF_LABEL]
    handles = [legend_entries[lbl] for lbl in labels]

    legend_y = 0.992 if SHOW_SUPTITLE else 0.995
    top_adjust = 0.918 if SHOW_SUPTITLE else 0.945

    fig.subplots_adjust(
        left=0.075,
        right=0.992,
        top=top_adjust,
        bottom=0.06,
        wspace=0.11,
        hspace=0.13,
    )

    if handles:
        leg = fig.legend(
            handles,
            labels,
            loc="upper center",
            ncol=min(len(labels), 4),
            frameon=True,
            facecolor="white",
            edgecolor="#888888",
            framealpha=0.95,
            handlelength=2.0,
            handletextpad=0.45,
            columnspacing=1.0,
            borderpad=0.35,
            bbox_to_anchor=(0.53, legend_y),
        )
        leg.get_frame().set_linewidth(0.75)

    if save_path:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(
            save_path,
            format="pdf",
            dpi=600,
            bbox_inches="tight",
            pad_inches=0.03,
        )
        print(f"Saved high-resolution PDF to: {save_path.resolve()}")

    plt.show()


if __name__ == "__main__":
    resolved = resolve_results_and_designs(DEFAULT_RESULTS_DIR)
    if resolved is not None:
        _, ref_folder, vbh_folders = resolved
        out_file = DEFAULT_SAVE_DIR / "h2s_3x3_LE2-LE4_Ttot_ds_eta_out.pdf"
        plot_h2s_3x3_le_metrics(
            ref_dir=ref_folder,
            vbh_cases=vbh_folders,
            include_ref=True,
            allowed_cases_by_design=ENTROPY_PLOTTED_CASES,
            save_path=out_file,
        )