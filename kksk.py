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

# Set to True to include a figure suptitle above the legend, or False to omit it
SHOW_SUPTITLE = True

# Inter-stage inlet-to-inlet pairs to plot as (second_stage_in - first_stage_in):
# (first_stage, second_stage, suptitle_text, file_slug)
STAGE_TRANSITIONS: tuple[tuple[str, str, str, str], ...] = (
    ("LE2", "LE3", "LE3 Eintritt − LE2 Eintritt", "LE3_in_minus_LE2_in"),
    ("LE3", "LE4", "LE4 Eintritt − LE3 Eintritt", "LE4_in_minus_LE3_in"),
)

DEFAULT_RESULTS_DIR = Path("/home/jarc/Desktop/studienarbeit/Results")
DEFAULT_VBH_CASES = ("VBH_IP", "VBH_TH", "VBH_wCAV", "VBH_G")
DISPLAY_NAMES: dict[str, str] = {
    "VBH_IP": "VBH IP",
    "VBH_TH": "VBH k",
    "VBH_wCAV": "VBH mCAV",
    "VBH_G": "VBH G",
}
REF_LABEL = "Referenz"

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

CASE_STYLES: dict[str, tuple[str, str, str | None, int | None]] = {
    "LE2": ("#1E6BFF", "-", "D", 22),
    "LE3": ("#14B814", "--", "s", 22),
    "LE4": ("#D96B00", "-.", "^", 22),
    "LE2-LE3": ("#6A3D9A", ":", "o", 22),
    "LE2-LE4": ("#B8252A", "-", "v", 22),
    "LE3-LE4": ("#007A87", "--", "P", 22),
    "LE2-LE3-LE4": ("#8C6D1F", "-.", "X", 22),
}

FALLBACK_COLORS = (
    "#1E6BFF",
    "#14B814",
    "#D96B00",
    "#6A3D9A",
    "#B8252A",
    "#007A87",
    "#8C6D1F",
    "#A63A79",
)
FALLBACK_LINESTYLES = ("-", "--", "-.", ":")
FALLBACK_MARKERS = ("D", "s", "^", "o", "v", "P", "X", "d")

# Each entry: (metric_key, in_templates, delta_xlabel_template, scale_factor, max_xticks)
METRICS = [
    (
        "alpha",
        (
            "alpha_in_H2S_{tag}.csv",
            "alpha_in_{tag}.csv",
            "alpha_in_H2S_LE2.csv",
            "alpha_in_LE2.csv",
        ),
        r"$\Delta\alpha$ [°] ({second_stage} ein $-$ {first_stage} ein)",
        1.0,
        None,
    ),
    (
        "ma",
        (
            "Ma_in_H2S_{tag}.csv",
            "ma_in_H2S_{tag}.csv",
            "Ma_in_{tag}.csv",
            "Ma_in_H2S_LE2.csv",
            "ma_in_H2S_LE2.csv",
            "Ma_in_LE2.csv",
        ),
        r"$\Delta\mathrm{Ma}$ ({second_stage} ein $-$ {first_stage} ein)",
        1.0,
        None,
    ),
    (
        "ptot",
        (
            "Ptot_in_H2S_{tag}.csv",
            "ptot_in_H2S_{tag}.csv",
            "Ptot_in_{tag}.csv",
            "Ptot_in_H2S_LE2.csv",
            "ptot_in_H2S_LE2.csv",
            "Ptot_in_LE2.csv",
        ),
        r"$\Delta p_t$ [$10^5\ \mathrm{Pa}$] ({second_stage} ein $-$ {first_stage} ein)",
        1e5,
        3,
    ),
    (
        "tke",
        (
            "TurbKE_in_H2S_{tag}.csv",
            "tke_in_H2S_{tag}.csv",
            "TKE_in_H2S_{tag}.csv",
            "TurbKE_in_H2S_LE2.csv",
            "tke_in_H2S_LE2.csv",
            "TKE_in_H2S_LE2.csv",
        ),
        r"$\Delta\mathrm{TKE}$ [$\mathrm{m}^2/\mathrm{s}^2$] ({second_stage} ein $-$ {first_stage} ein)",
        1.0,
        3,
    ),
]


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
    default_input = ", ".join(available_keys)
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
        print("[Warning] No matching VBH designs selected; plotting all available designs.")
        return available_cases

    return filtered


def load_cfx_csv(filepath: Path) -> pd.DataFrame:
    """Load CFX chart CSV starting after the [Data] section header."""
    lines = filepath.read_text(encoding="utf-8", errors="replace").splitlines()
    data_idx = next(i for i, line in enumerate(lines) if line.strip().lower() == "[data]")
    df = pd.read_csv(filepath, skiprows=data_idx + 1, skipinitialspace=True)
    df.columns = [c.strip() for c in df.columns]
    return df


def extract_stage_tokens(name: str) -> list[str]:
    """Extract normalized stage tokens (e.g., LE2, LE3, LE4; normalizes L4 -> LE4)."""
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


def get_style_for_case(
    label: str, fallback_idx: int
) -> tuple[str, str, str | None, int | None]:
    """Return (color, linestyle, marker, markevery) with high contrast and clean geometry."""
    if label in CASE_STYLES:
        return CASE_STYLES[label]
    color = FALLBACK_COLORS[fallback_idx % len(FALLBACK_COLORS)]
    linestyle = FALLBACK_LINESTYLES[fallback_idx % len(FALLBACK_LINESTYLES)]
    marker = FALLBACK_MARKERS[fallback_idx % len(FALLBACK_MARKERS)]
    markevery = 22 if marker is not None else None
    return color, linestyle, marker, markevery


def candidate_tags_for_folder(stage_tag: str, folder_name: str) -> list[str]:
    """Build ordered station/config tags prioritizing stage_tag before LE2 fallback."""
    tags: list[str] = []

    def add_tag(val: str | None) -> None:
        if not val:
            return
        for variant in (val, val.upper(), val.lower()):
            if variant and variant not in tags:
                tags.append(variant)

    add_tag(stage_tag)
    add_tag(folder_name)
    add_tag(canonical_case_label(folder_name))
    for tok in re.findall(r"LE?\d+", folder_name, flags=re.IGNORECASE):
        add_tag(tok)
    add_tag("LE2")
    return tags


def resolve_metric_file(
    folder_dir: Path,
    prefix_key: str,
    templates: tuple[str, ...],
    stage_tag: str,
    context_name: str,
    station: str = "in",
) -> Path | None:
    """Find the matching metric CSV ('in' or 'out') inside folder_dir for stage_tag."""
    if not folder_dir.exists() or not folder_dir.is_dir():
        return None

    for tag in candidate_tags_for_folder(stage_tag, context_name):
        for tpl in templates:
            if "{tag}" in tpl:
                candidate = folder_dir / tpl.format(tag=tag)
                if candidate.exists():
                    return candidate

    for tpl in templates:
        if "{tag}" not in tpl:
            candidate = folder_dir / tpl
            if candidate.exists():
                return candidate

    csv_files = sorted(folder_dir.glob("*.csv"))
    station_low = station.lower()
    stage_low = stage_tag.strip().lower()

    def matches_metric_and_station(stem_low: str) -> bool:
        has_station = bool(
            re.search(rf"(?:^|[_-])({re.escape(station_low)})(?:$|[_-])", stem_low)
        )
        if not has_station:
            return False
        if prefix_key == "tke":
            return any(k in stem_low for k in ("turbke", "tke"))
        return stem_low.startswith(f"{prefix_key}_{station_low}")

    if stage_low:
        for csv_file in csv_files:
            stem_low = csv_file.stem.lower()
            if stage_low in stem_low and matches_metric_and_station(stem_low):
                return csv_file

    for csv_file in csv_files:
        stem_low = csv_file.stem.lower()
        if "le2" in stem_low and matches_metric_and_station(stem_low):
            return csv_file

    for csv_file in csv_files:
        stem_low = csv_file.stem.lower()
        if matches_metric_and_station(stem_low):
            return csv_file

    return None


def load_spanwise_series(
    folder_dir: Path,
    prefix_key: str,
    templates: tuple[str, ...],
    scale_factor: float,
    stage_tag: str,
    context_name: str,
    station: str = "in",
) -> tuple[pd.Series, pd.Series] | None:
    """Load and clean (x_scaled, span_normalized) from folder_dir for 'in' or 'out'."""
    csv_path = resolve_metric_file(
        folder_dir,
        prefix_key,
        templates,
        stage_tag=stage_tag,
        context_name=context_name,
        station=station,
    )
    if csv_path is None:
        return None

    df = load_cfx_csv(csv_path)
    span_col = next(
        (c for c in df.columns if c.strip().lower() == "span normalized"), None
    )
    if span_col is None:
        print(f"[Warning] 'Span Normalized' column not found in {csv_path}")
        return None

    val_cols = [c for c in df.columns if c != span_col]
    if not val_cols:
        print(f"[Warning] No value column found in {csv_path}")
        return None

    val_col = val_cols[0]
    df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
    df[span_col] = pd.to_numeric(df[span_col], errors="coerce")
    df = df.dropna(subset=[span_col, val_col]).sort_values(by=span_col)

    return df[val_col] / scale_factor, df[span_col]


def compute_diff_series(
    first_series: tuple[pd.Series, pd.Series] | None,
    second_series: tuple[pd.Series, pd.Series] | None,
) -> tuple[pd.Series, pd.Series] | None:
    """Interpolate two spanwise profiles onto a common span grid and return (first - second, span)."""
    if first_series is None or second_series is None:
        return None

    x1, s1 = first_series
    x2, s2 = second_series
    if x1.empty or x2.empty or s1.empty or s2.empty:
        return None

    df1 = (
        pd.DataFrame({"span": s1.to_numpy(dtype=float), "x": x1.to_numpy(dtype=float)})
        .groupby("span", as_index=False)["x"]
        .mean()
        .sort_values("span")
    )
    df2 = (
        pd.DataFrame({"span": s2.to_numpy(dtype=float), "x": x2.to_numpy(dtype=float)})
        .groupby("span", as_index=False)["x"]
        .mean()
        .sort_values("span")
    )

    low_span = max(float(df1["span"].min()), float(df2["span"].min()))
    high_span = min(float(df1["span"].max()), float(df2["span"].max()))
    if high_span <= low_span:
        return None

    combined_spans = np.unique(
        np.concatenate([df1["span"].to_numpy(), df2["span"].to_numpy()])
    )
    common_span = combined_spans[(combined_spans >= low_span) & (combined_spans <= high_span)]
    if len(common_span) < 2:
        common_span = np.linspace(low_span, high_span, 100)

    v1 = np.interp(common_span, df1["span"].to_numpy(), df1["x"].to_numpy())
    v2 = np.interp(common_span, df2["span"].to_numpy(), df2["x"].to_numpy())
    return pd.Series(v1 - v2), pd.Series(common_span)


def _find_ref_series(
    ref_dir: Path | None,
    sub_folders: list[tuple[str, str, Path]],
    prefix_key: str,
    templates: tuple[str, ...],
    scale_factor: float,
    stage_tag: str,
    station: str = "in",
) -> tuple[pd.Series, pd.Series] | None:
    """Locate matching reference data in matching case subfolders or root ref_dir."""
    if ref_dir is None:
        return None

    for _, raw_folder_name, _ in sub_folders:
        ref_subdir = ref_dir / raw_folder_name
        if ref_subdir.is_dir():
            series = load_spanwise_series(
                ref_subdir,
                prefix_key,
                templates,
                scale_factor,
                stage_tag=stage_tag,
                context_name=raw_folder_name,
                station=station,
            )
            if series is not None:
                return series

    return load_spanwise_series(
        ref_dir,
        prefix_key,
        templates,
        scale_factor,
        stage_tag=stage_tag,
        context_name="Reference_Setup",
        station=station,
    )


def _build_subfolders_by_row(
    vbh_cases: list[tuple[str, Path]],
) -> tuple[list[list[tuple[str, str, Path]]], list[str]]:
    all_case_labels: list[str] = []
    subfolders_by_row: list[list[tuple[str, str, Path]]] = []
    for _, case_dir in vbh_cases:
        subs: list[tuple[str, str, Path]] = []
        for p in sorted(case_dir.iterdir()):
            if p.is_dir():
                canon_label = canonical_case_label(p.name)
                subs.append((canon_label, p.name, p))
                if canon_label not in all_case_labels:
                    all_case_labels.append(canon_label)
        subs.sort(key=lambda item: sort_case_labels([item[0]]).index(item[0]))
        subfolders_by_row.append(subs)
    return subfolders_by_row, sort_case_labels(all_case_labels)


def _plot_series_on_ax(
    ax: plt.Axes,
    x_vals: pd.Series,
    y_vals: pd.Series,
    label: str,
    color: str,
    linestyle: str,
    marker: str | None,
    markevery: int | None,
    legend_entries: dict[str, object],
    is_ref: bool = False,
) -> None:
    """Plot a curve onto ax and register its legend handle if not already present."""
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
        (line,) = ax.plot(
            x_vals,
            y_vals,
            linestyle=linestyle,
            marker=marker,
            markevery=markevery,
            markersize=3.4 if marker else None,
            markerfacecolor=color if marker else None,
            markeredgecolor="#1A1A1A" if marker else None,
            markeredgewidth=0.5 if marker else None,
            linewidth=1.15,
            alpha=0.95,
            color=color,
            zorder=2,
            label=label,
        )
    legend_entries.setdefault(label, line)


def plot_inlet_transition_matrix(
    ref_dir: Path | None,
    vbh_cases: list[tuple[str, Path]],
    first_stage: str,
    second_stage: str,
    suptitle_text: str,
    include_ref: bool = True,
    save_path: Path | None = None,
    show_suptitle: bool = SHOW_SUPTITLE,
    precomputed_subfolders: tuple[list[list[tuple[str, str, Path]]], list[str]] | None = None,
) -> None:
    """Plot (second_stage inlet - first_stage inlet) across VBH designs (rows) and 4 metrics (cols)."""
    nrows = max(len(vbh_cases), 1)
    fig, axes = plt.subplots(
        nrows=nrows,
        ncols=4,
        sharex="col",
        sharey="row",
        figsize=(10.0, 3.75 * nrows),
        squeeze=False,
    )

    if precomputed_subfolders is None:
        subfolders_by_row, ordered_case_labels = _build_subfolders_by_row(vbh_cases)
    else:
        subfolders_by_row, ordered_case_labels = precomputed_subfolders

    case_style_map = {
        lbl: get_style_for_case(lbl, idx)
        for idx, lbl in enumerate(ordered_case_labels)
    }

    legend_entries: dict[str, object] = {}

    for row_idx, ((vbh_label, _), sub_folders) in enumerate(
        zip(vbh_cases, subfolders_by_row)
    ):
        disp_row_label = format_vbh_display_name(vbh_label)
        for col_idx, (
            prefix_key,
            in_templates,
            xlabel_tpl,
            scale_factor,
            max_xticks,
        ) in enumerate(METRICS):
            ax = axes[row_idx, col_idx]
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.axvline(0.0, color="#777777", linestyle="-", linewidth=0.75, zorder=1)

            for canon_label, raw_folder_name, sub_dir in sub_folders:
                s_first = load_spanwise_series(
                    sub_dir,
                    prefix_key,
                    in_templates,
                    scale_factor,
                    stage_tag=first_stage,
                    context_name=raw_folder_name,
                    station="in",
                )
                s_second = load_spanwise_series(
                    sub_dir,
                    prefix_key,
                    in_templates,
                    scale_factor,
                    stage_tag=second_stage,
                    context_name=raw_folder_name,
                    station="in",
                )
                diff_series = compute_diff_series(s_second, s_first)

                if diff_series is None:
                    print(
                        f"[Warning] Missing {prefix_key} ({second_stage}_in - {first_stage}_in) "
                        f"in '{vbh_label}/{raw_folder_name}'"
                    )
                    continue

                x_vals, y_vals = diff_series
                color, linestyle, marker, markevery = case_style_map[canon_label]
                _plot_series_on_ax(
                    ax,
                    x_vals,
                    y_vals,
                    label=canon_label,
                    color=color,
                    linestyle=linestyle,
                    marker=marker,
                    markevery=markevery,
                    legend_entries=legend_entries,
                    is_ref=False,
                )

            if include_ref:
                ref_first = _find_ref_series(
                    ref_dir,
                    sub_folders,
                    prefix_key,
                    in_templates,
                    scale_factor,
                    stage_tag=first_stage,
                    station="in",
                )
                ref_second = _find_ref_series(
                    ref_dir,
                    sub_folders,
                    prefix_key,
                    in_templates,
                    scale_factor,
                    stage_tag=second_stage,
                    station="in",
                )
                ref_diff = compute_diff_series(ref_second, ref_first)
                if ref_diff is not None:
                    rx, ry = ref_diff
                    _plot_series_on_ax(
                        ax,
                        rx,
                        ry,
                        label=REF_LABEL,
                        color="#111111",
                        linestyle=(0, (4, 2.5)),
                        marker=None,
                        markevery=None,
                        legend_entries=legend_entries,
                        is_ref=True,
                    )

            if row_idx == nrows - 1:
                xlabel_str = xlabel_tpl.replace(
                    "{first_stage}", first_stage
                ).replace("{second_stage}", second_stage)
                ax.set_xlabel(xlabel_str, labelpad=3)

            if col_idx == 0:
                ax.set_ylabel(
                    f"{disp_row_label}\nRelative Kanalhöhe [-]",
                    labelpad=4,
                )

            ax.set_ylim(0.0, 1.0)

            if max_xticks is not None:
                ax.xaxis.set_major_locator(ticker.MaxNLocator(nbins=max_xticks))

    if show_suptitle:
        fig.suptitle(suptitle_text, fontsize=11, y=0.992)
        legend_y = 0.968
        top_adjust = 0.918
    else:
        legend_y = 0.995
        top_adjust = 0.945

    sorted_legend_labels = sort_case_labels(list(legend_entries.keys()))
    sorted_legend_handles = [legend_entries[lbl] for lbl in sorted_legend_labels]

    fig.subplots_adjust(
        left=0.075,
        right=0.992,
        top=top_adjust,
        bottom=0.06,
        wspace=0.11,
        hspace=0.13,
    )

    if sorted_legend_handles:
        leg = fig.legend(
            sorted_legend_handles,
            sorted_legend_labels,
            loc="upper center",
            ncol=min(len(sorted_legend_labels), 8),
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


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    active_results = DEFAULT_RESULTS_DIR
    if not active_results.exists():
        picked = filedialog.askdirectory(
            title="Select Results Folder",
            initialdir=str(Path.home()),
        )
        if not picked:
            root.destroy()
            raise SystemExit(0)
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
        raise SystemExit(0)

    selected_cases = prompt_vbh_selection(root, available_cases)
    root.destroy()

    if not selected_cases:
        raise SystemExit(0)

    subfolders_info = _build_subfolders_by_row(selected_cases)

    for st_1, st_2, title_txt, slug in STAGE_TRANSITIONS:
        out_pdf = (
            DEFAULT_SAVE_DIR
            / f"matrix_{len(selected_cases)}x4_{slug}_all_cases.pdf"
        )
        plot_inlet_transition_matrix(
            ref_dir=ref_existing,
            vbh_cases=selected_cases,
            first_stage=st_1,
            second_stage=st_2,
            suptitle_text=title_txt,
            include_ref=True,
            save_path=out_pdf,
            show_suptitle=SHOW_SUPTITLE,
            precomputed_subfolders=subfolders_info,
        )

    plt.show()