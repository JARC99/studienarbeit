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

# Use identical x-axis limits across 'in' and 'out' matrices for each metric,
# except for the flow angle ("alpha").
SHARED_X_SCALE_IN_OUT = True
SHARED_X_EXCLUDED_METRICS = {"alpha"}

# Also generate an 'out - in' (Austritt - Eintritt) matrix alongside 'out' and 'in'
PLOT_OUT_MINUS_IN = True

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

# Each entry: (metric_key, out_templates, in_templates, xlabel, delta_xlabel, scale_factor, max_xticks)
# Templates with "{tag}" are tried first with the user-selected stage_tag.
METRICS = [
    (
        "alpha",
        (
            "alpha_out_H2S_{tag}.csv",
            "alpha_out_{tag}.csv",
            "alpha_out_H2S_LE2.csv",
            "alpha_out_LE2.csv",
        ),
        (
            "alpha_in_H2S_{tag}.csv",
            "alpha_in_{tag}.csv",
            "alpha_in_H2S_LE2.csv",
            "alpha_in_LE2.csv",
        ),
        r"$\alpha$ [°]",
        r"$\Delta\alpha_{\mathrm{out}-\mathrm{in}}$ [°]",
        1.0,
        None,
    ),
    (
        "ma",
        (
            "Ma_out_H2S_{tag}.csv",
            "ma_out_H2S_{tag}.csv",
            "Ma_out_{tag}.csv",
            "Ma_out_H2S_LE2.csv",
            "ma_out_H2S_LE2.csv",
            "Ma_out_LE2.csv",
        ),
        (
            "Ma_in_H2S_{tag}.csv",
            "ma_in_H2S_{tag}.csv",
            "Ma_in_{tag}.csv",
            "Ma_in_H2S_LE2.csv",
            "ma_in_H2S_LE2.csv",
            "Ma_in_LE2.csv",
        ),
        r"$\mathrm{Ma}$",
        r"$\Delta\mathrm{Ma}_{\mathrm{out}-\mathrm{in}}$",
        1.0,
        None,
    ),
    (
        "ptot",
        (
            "Ptot_out_H2S_{tag}.csv",
            "ptot_out_H2S_{tag}.csv",
            "Ptot_out_{tag}.csv",
            "Ptot_out_H2S_LE2.csv",
            "ptot_out_H2S_LE2.csv",
            "Ptot_out_LE2.csv",
        ),
        (
            "Ptot_in_H2S_{tag}.csv",
            "ptot_in_H2S_{tag}.csv",
            "Ptot_in_{tag}.csv",
            "Ptot_in_H2S_LE2.csv",
            "ptot_in_H2S_LE2.csv",
            "Ptot_in_LE2.csv",
        ),
        r"$p_t$ [$10^5\ \mathrm{Pa}$]",
        r"$\Delta p_{t,\mathrm{out}-\mathrm{in}}$ [$10^5\ \mathrm{Pa}$]",
        1e5,
        3,
    ),
    (
        "tke",
        (
            "TurbKE_out_H2S_{tag}.csv",
            "tke_out_H2S_{tag}.csv",
            "TKE_out_H2S_{tag}.csv",
            "TurbKE_out_H2S_LE2.csv",
            "tke_out_H2S_LE2.csv",
            "TKE_out_H2S_LE2.csv",
        ),
        (
            "TurbKE_in_H2S_{tag}.csv",
            "tke_in_H2S_{tag}.csv",
            "TKE_in_H2S_{tag}.csv",
            "TurbKE_in_H2S_LE2.csv",
            "tke_in_H2S_LE2.csv",
            "TKE_in_H2S_LE2.csv",
        ),
        r"$\mathrm{TKE}$ [$\mathrm{m}^2/\mathrm{s}^2$]",
        r"$\Delta\mathrm{TKE}_{\mathrm{out}-\mathrm{in}}$ [$\mathrm{m}^2/\mathrm{s}^2$]",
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
    station: str = "out",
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
    station: str = "out",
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


def compute_out_minus_in_series(
    out_series: tuple[pd.Series, pd.Series] | None,
    in_series: tuple[pd.Series, pd.Series] | None,
) -> tuple[pd.Series, pd.Series] | None:
    """Interpolate 'out' and 'in' onto a common span grid and return (delta_x, span_grid)."""
    if out_series is None or in_series is None:
        return None

    out_x, out_span = out_series
    in_x, in_span = in_series
    if out_x.empty or in_x.empty or out_span.empty or in_span.empty:
        return None

    out_df = (
        pd.DataFrame({"span": out_span.to_numpy(dtype=float), "x": out_x.to_numpy(dtype=float)})
        .groupby("span", as_index=False)["x"]
        .mean()
        .sort_values("span")
    )
    in_df = (
        pd.DataFrame({"span": in_span.to_numpy(dtype=float), "x": in_x.to_numpy(dtype=float)})
        .groupby("span", as_index=False)["x"]
        .mean()
        .sort_values("span")
    )

    low_span = max(float(out_df["span"].min()), float(in_df["span"].min()))
    high_span = min(float(out_df["span"].max()), float(in_df["span"].max()))
    if high_span <= low_span:
        return None

    # Combine unique span points within the overlap for high resolution
    combined_spans = np.unique(
        np.concatenate([out_df["span"].to_numpy(), in_df["span"].to_numpy()])
    )
    common_span = combined_spans[(combined_spans >= low_span) & (combined_spans <= high_span)]
    if len(common_span) < 2:
        common_span = np.linspace(low_span, high_span, 100)

    out_interp = np.interp(common_span, out_df["span"].to_numpy(), out_df["x"].to_numpy())
    in_interp = np.interp(common_span, in_df["span"].to_numpy(), in_df["x"].to_numpy())
    delta_x = out_interp - in_interp

    return pd.Series(delta_x), pd.Series(common_span)


def resolve_results_and_stage_tag(
    results_dir: Path = DEFAULT_RESULTS_DIR,
) -> tuple[Path, Path | None, list[tuple[str, Path]], str] | None:
    """Locate Results, Reference_Setup, selected VBH folders, and prompt for stage label."""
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
    if selected_cases is None:
        root.destroy()
        return None

    discovered_cases: list[str] = []
    discovered_stages: list[str] = []
    for _, case_path in selected_cases:
        for sub in sorted(case_path.iterdir()):
            if sub.is_dir():
                canon = canonical_case_label(sub.name)
                if canon not in discovered_cases:
                    discovered_cases.append(canon)
                for tok in extract_stage_tokens(sub.name):
                    if tok not in discovered_stages:
                        discovered_stages.append(tok)

    discovered_cases = sort_case_labels(discovered_cases)
    discovered_stages = sort_case_labels(discovered_stages)

    default_stage = (
        "LE2"
        if "LE2" in discovered_stages
        else (discovered_stages[0] if discovered_stages else "LE2")
    )
    stage_options_str = (
        ", ".join(discovered_stages) if discovered_stages else "LE2, LE3, LE4"
    )
    cases_hint_str = ", ".join(discovered_cases) if discovered_cases else "none"

    selected_stage = simpledialog.askstring(
        "Select LE Stage Tag",
        f"Select LE stage tag to plot:\n"
        f"Stages: {stage_options_str}\n"
        f"All cases: {cases_hint_str}",
        initialvalue=default_stage,
        parent=root,
    )
    root.destroy()

    if selected_stage is None:
        return None

    stage_label = selected_stage.strip() or default_stage
    return active_results, ref_existing, selected_cases, stage_label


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


def _find_ref_series(
    ref_dir: Path | None,
    sub_folders: list[tuple[str, str, Path]],
    prefix_key: str,
    templates: tuple[str, ...],
    scale_factor: float,
    stage_tag: str,
    station: str,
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


def compute_shared_x_limits_for_metric(
    ref_dir: Path | None,
    subfolders_by_row: list[list[tuple[str, str, Path]]],
    prefix_key: str,
    out_templates: tuple[str, ...],
    in_templates: tuple[str, ...],
    scale_factor: float,
    stage_tag: str,
    include_ref: bool = True,
) -> tuple[float, float] | None:
    """Compute common (xmin, xmax) across both 'in' and 'out' data for a given metric."""
    x_min_val: float | None = None
    x_max_val: float | None = None

    for station, templates in (("out", out_templates), ("in", in_templates)):
        for sub_folders in subfolders_by_row:
            for _, raw_folder_name, sub_dir in sub_folders:
                series = load_spanwise_series(
                    sub_dir,
                    prefix_key,
                    templates,
                    scale_factor,
                    stage_tag=stage_tag,
                    context_name=raw_folder_name,
                    station=station,
                )
                if series is None:
                    continue
                x_vals, _ = series
                if not x_vals.empty:
                    cur_min = float(x_vals.min())
                    cur_max = float(x_vals.max())
                    x_min_val = cur_min if x_min_val is None else min(x_min_val, cur_min)
                    x_max_val = cur_max if x_max_val is None else max(x_max_val, cur_max)

            if include_ref:
                ref_series = _find_ref_series(
                    ref_dir,
                    sub_folders,
                    prefix_key,
                    templates,
                    scale_factor,
                    stage_tag=stage_tag,
                    station=station,
                )
                if ref_series is not None:
                    rx, _ = ref_series
                    if not rx.empty:
                        cur_min = float(rx.min())
                        cur_max = float(rx.max())
                        x_min_val = cur_min if x_min_val is None else min(x_min_val, cur_min)
                        x_max_val = cur_max if x_max_val is None else max(x_max_val, cur_max)

    if x_min_val is None or x_max_val is None:
        return None

    if x_max_val == x_min_val:
        pad = max(abs(x_min_val) * 0.05, 1e-3)
        return x_min_val - pad, x_max_val + pad

    pad = 0.02 * (x_max_val - x_min_val)
    return x_min_val - pad, x_max_val + pad


def plot_all_cases_matrix(
    ref_dir: Path | None,
    vbh_cases: list[tuple[str, Path]],
    stage_tag: str = "LE2",
    include_ref: bool = True,
    save_path: Path | None = None,
    station: str = "out",
    show_suptitle: bool = SHOW_SUPTITLE,
    shared_x_limits_by_metric: dict[str, tuple[float, float]] | None = None,
    precomputed_subfolders: tuple[list[list[tuple[str, str, Path]]], list[str]] | None = None,
) -> None:
    """Hub-to-shroud matrix (rows = selected VBH designs, cols = 4 metrics) for 'out', 'in', or 'out_minus_in'."""
    station_norm = station.lower()
    is_delta = station_norm in {"out_minus_in", "delta", "out-in"}

    nrows = max(len(vbh_cases), 1)
    fig, axes = plt.subplots(
        nrows=nrows,
        ncols=4,
        sharex="col",
        sharey="row",
        figsize=(9, 3 * nrows),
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
            out_templates,
            in_templates,
            xlabel,
            delta_xlabel,
            scale_factor,
            max_xticks,
        ) in enumerate(METRICS):
            ax = axes[row_idx, col_idx]
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            if is_delta:
                ax.axvline(0.0, color="#777777", linestyle="-", linewidth=0.75, zorder=1)

            for canon_label, raw_folder_name, sub_dir in sub_folders:
                if is_delta:
                    out_s = load_spanwise_series(
                        sub_dir,
                        prefix_key,
                        out_templates,
                        scale_factor,
                        stage_tag=stage_tag,
                        context_name=raw_folder_name,
                        station="out",
                    )
                    in_s = load_spanwise_series(
                        sub_dir,
                        prefix_key,
                        in_templates,
                        scale_factor,
                        stage_tag=stage_tag,
                        context_name=raw_folder_name,
                        station="in",
                    )
                    series = compute_out_minus_in_series(out_s, in_s)
                else:
                    templates = in_templates if station_norm == "in" else out_templates
                    series = load_spanwise_series(
                        sub_dir,
                        prefix_key,
                        templates,
                        scale_factor,
                        stage_tag=stage_tag,
                        context_name=raw_folder_name,
                        station=station_norm,
                    )

                if series is None:
                    print(
                        f"[Warning] Missing {prefix_key}_{station_norm} ({stage_tag}) in '{vbh_label}/{raw_folder_name}'"
                    )
                    continue

                x_vals, y_vals = series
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
                if is_delta:
                    ref_out = _find_ref_series(
                        ref_dir,
                        sub_folders,
                        prefix_key,
                        out_templates,
                        scale_factor,
                        stage_tag=stage_tag,
                        station="out",
                    )
                    ref_in = _find_ref_series(
                        ref_dir,
                        sub_folders,
                        prefix_key,
                        in_templates,
                        scale_factor,
                        stage_tag=stage_tag,
                        station="in",
                    )
                    ref_series = compute_out_minus_in_series(ref_out, ref_in)
                else:
                    templates = in_templates if station_norm == "in" else out_templates
                    ref_series = _find_ref_series(
                        ref_dir,
                        sub_folders,
                        prefix_key,
                        templates,
                        scale_factor,
                        stage_tag=stage_tag,
                        station=station_norm,
                    )

                if ref_series is not None:
                    rx, ry = ref_series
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
                ax.set_xlabel(delta_xlabel if is_delta else xlabel, labelpad=3)

            if col_idx == 0:
                ax.set_ylabel(
                    f"{disp_row_label}\nRelative Kanalhöhe [-]",
                    labelpad=4,
                )

            ax.set_ylim(0.0, 1.0)

            if (
                not is_delta
                and shared_x_limits_by_metric
                and prefix_key in shared_x_limits_by_metric
                and prefix_key.lower() not in {m.lower() for m in SHARED_X_EXCLUDED_METRICS}
            ):
                ax.set_xlim(shared_x_limits_by_metric[prefix_key])

            if max_xticks is not None:
                ax.xaxis.set_major_locator(ticker.MaxNLocator(nbins=max_xticks))

    if show_suptitle:
        if is_delta:
            station_label = f"{stage_tag} Austritt − Eintritt"
        elif station_norm == "in":
            station_label = f"{stage_tag} Eintritt"
        else:
            station_label = f"{stage_tag} Austritt"
        fig.suptitle(station_label, fontsize=11, y=0.992)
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
    resolved = resolve_results_and_stage_tag(DEFAULT_RESULTS_DIR)
    if resolved is not None:
        _, ref_folder, vbh_folders, chosen_stage = resolved
        safe_stage = re.sub(r"[^A-Za-z0-9_-]+", "_", chosen_stage)

        subfolders_info = _build_subfolders_by_row(vbh_folders)
        shared_x_limits: dict[str, tuple[float, float]] = {}
        if SHARED_X_SCALE_IN_OUT:
            excluded_low = {m.lower() for m in SHARED_X_EXCLUDED_METRICS}
            for (
                prefix_key,
                out_templates,
                in_templates,
                _,
                _,
                scale_factor,
                _,
            ) in METRICS:
                if prefix_key.lower() in excluded_low:
                    continue
                xlim = compute_shared_x_limits_for_metric(
                    ref_dir=ref_folder,
                    subfolders_by_row=subfolders_info[0],
                    prefix_key=prefix_key,
                    out_templates=out_templates,
                    in_templates=in_templates,
                    scale_factor=scale_factor,
                    stage_tag=chosen_stage,
                    include_ref=True,
                )
                if xlim is not None:
                    shared_x_limits[prefix_key] = xlim

        out_file = (
            DEFAULT_SAVE_DIR / f"matrix_{len(vbh_folders)}x4_out_{safe_stage}_all_cases.pdf"
        )
        plot_all_cases_matrix(
            ref_dir=ref_folder,
            vbh_cases=vbh_folders,
            stage_tag=chosen_stage,
            include_ref=True,
            save_path=out_file,
            station="out",
            show_suptitle=SHOW_SUPTITLE,
            shared_x_limits_by_metric=shared_x_limits if SHARED_X_SCALE_IN_OUT else None,
            precomputed_subfolders=subfolders_info,
        )

        in_file = (
            DEFAULT_SAVE_DIR / f"matrix_{len(vbh_folders)}x4_in_{safe_stage}_all_cases.pdf"
        )
        plot_all_cases_matrix(
            ref_dir=ref_folder,
            vbh_cases=vbh_folders,
            stage_tag=chosen_stage,
            include_ref=True,
            save_path=in_file,
            station="in",
            show_suptitle=SHOW_SUPTITLE,
            shared_x_limits_by_metric=shared_x_limits if SHARED_X_SCALE_IN_OUT else None,
            precomputed_subfolders=subfolders_info,
        )

        if PLOT_OUT_MINUS_IN:
            delta_file = (
                DEFAULT_SAVE_DIR
                / f"matrix_{len(vbh_folders)}x4_out_minus_in_{safe_stage}_all_cases.pdf"
            )
            plot_all_cases_matrix(
                ref_dir=ref_folder,
                vbh_cases=vbh_folders,
                stage_tag=chosen_stage,
                include_ref=True,
                save_path=delta_file,
                station="out_minus_in",
                show_suptitle=SHOW_SUPTITLE,
                shared_x_limits_by_metric=None,
                precomputed_subfolders=subfolders_info,
            )

        plt.show()