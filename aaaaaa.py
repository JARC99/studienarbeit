import os
from pathlib import Path
import re
import tkinter as tk
from tkinter import filedialog, simpledialog
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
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

DEFAULT_RESULTS_DIR = Path("/home/jarc/Desktop/studienarbeit/Results")
DEFAULT_VBH_CASES = ("VBH_IP", "VBH_TH", "VBH_wCAV")
DISPLAY_NAMES: dict[str, str] = {
    "VBH_IP": "VBH IP",
    "VBH_TH": "VBH TH",
    "VBH_wCAV": "VBH mCAV",
}
REF_LABEL = "Referenz"

DEFAULT_SAVE_DIR = (
    Path(
        r"C:\Users\PEY-YTF\Desktop\Studienarbeit\studienarbeit\halbzeit_besprechung\graphics"
    )
    if os.name == "nt"
    else Path("/home/jarc/Desktop/studienarbeit/Latex_Thesis_2026_revLW./graphics")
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

# Each entry: (metric_key, out_templates, in_templates, xlabel, scale_factor, max_xticks)
METRICS = [
    (
        "alpha",
        (
            "alpha_out_H2S_LE2.csv",
            "alpha_out_LE2.csv",
            "alpha_out_H2S_{tag}.csv",
            "alpha_out_{tag}.csv",
        ),
        (
            "alpha_in_H2S_LE2.csv",
            "alpha_in_LE2.csv",
            "alpha_in_H2S_{tag}.csv",
            "alpha_in_{tag}.csv",
        ),
        r"$\alpha$ [°]",
        1.0,
        None,
    ),
    (
        "ma",
        (
            "Ma_out_H2S_LE2.csv",
            "ma_out_H2S_LE2.csv",
            "Ma_out_LE2.csv",
            "Ma_out_H2S_{tag}.csv",
            "ma_out_H2S_{tag}.csv",
            "Ma_out_{tag}.csv",
        ),
        (
            "Ma_in_H2S_LE2.csv",
            "ma_in_H2S_LE2.csv",
            "Ma_in_LE2.csv",
            "Ma_in_H2S_{tag}.csv",
            "ma_in_H2S_{tag}.csv",
            "Ma_in_{tag}.csv",
        ),
        r"$\mathrm{Ma}$",
        1.0,
        None,
    ),
    (
        "ptot",
        (
            "Ptot_out_H2S_LE2.csv",
            "ptot_out_H2S_LE2.csv",
            "Ptot_out_LE2.csv",
            "Ptot_out_H2S_{tag}.csv",
            "ptot_out_H2S_{tag}.csv",
            "Ptot_out_{tag}.csv",
        ),
        (
            "Ptot_in_H2S_LE2.csv",
            "ptot_in_H2S_LE2.csv",
            "Ptot_in_LE2.csv",
            "Ptot_in_H2S_{tag}.csv",
            "ptot_in_H2S_{tag}.csv",
            "Ptot_in_{tag}.csv",
        ),
        r"$p_t$ [$10^5\ \mathrm{Pa}$]",
        1e5,
        3,
    ),
    (
        "tke",
        (
            "TurbKE_out_H2S_LE2.csv",
            "tke_out_H2S_LE2.csv",
            "TKE_out_H2S_LE2.csv",
            "TurbKE_out_H2S_{tag}.csv",
            "tke_out_H2S_{tag}.csv",
            "TKE_out_H2S_{tag}.csv",
        ),
        (
            "TurbKE_in_H2S_LE2.csv",
            "tke_in_H2S_LE2.csv",
            "TKE_in_H2S_LE2.csv",
            "TurbKE_in_H2S_{tag}.csv",
            "tke_in_H2S_{tag}.csv",
            "TKE_in_H2S_{tag}.csv",
        ),
        r"$\mathrm{TKE}$ [$\mathrm{m}^2/\mathrm{s}^2$]",
        1.0,
        3,
    ),
]


def format_vbh_display_name(vbh_key: str) -> str:
    """Return thesis display label for a VBH folder key (e.g., VBH_wCAV -> VBH mCAV)."""
    if vbh_key in DISPLAY_NAMES:
        return DISPLAY_NAMES[vbh_key]
    return re.sub(r"\bwCAV\b", "mCAV", vbh_key.replace("_", " "), flags=re.IGNORECASE)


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


def candidate_tags_for_folder(folder_name: str) -> list[str]:
    """Build ordered station/config tags for fallback after LE2 templates."""
    tags: list[str] = []

    def add_tag(val: str | None) -> None:
        if not val:
            return
        for variant in (val, val.upper(), val.lower()):
            if variant and variant not in tags:
                tags.append(variant)

    add_tag("LE2")
    add_tag(folder_name)
    add_tag(canonical_case_label(folder_name))
    for tok in re.findall(r"LE?\d+", folder_name, flags=re.IGNORECASE):
        add_tag(tok)
    return tags


def resolve_metric_file(
    folder_dir: Path,
    prefix_key: str,
    templates: tuple[str, ...],
    context_name: str,
    station: str = "out",
) -> Path | None:
    """Find the matching metric CSV ('in' or 'out') inside folder_dir."""
    if not folder_dir.exists() or not folder_dir.is_dir():
        return None

    for tpl in templates:
        if "{tag}" not in tpl:
            candidate = folder_dir / tpl
            if candidate.exists():
                return candidate

    for tag in candidate_tags_for_folder(context_name):
        for tpl in templates:
            if "{tag}" in tpl:
                candidate = folder_dir / tpl.format(tag=tag)
                if candidate.exists():
                    return candidate

    csv_files = sorted(folder_dir.glob("*.csv"))
    station_low = station.lower()

    def matches_metric_and_station(stem_low: str) -> bool:
        has_station = bool(re.search(rf"(?:^|[_-])({re.escape(station_low)})(?:$|[_-])", stem_low))
        if not has_station:
            return False
        if prefix_key == "tke":
            return any(k in stem_low for k in ("turbke", "tke"))
        return stem_low.startswith(f"{prefix_key}_{station_low}")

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
    context_name: str,
    station: str = "out",
) -> tuple[pd.Series, pd.Series] | None:
    """Load and clean (x_scaled, span_normalized) from folder_dir for 'in' or 'out'."""
    csv_path = resolve_metric_file(
        folder_dir, prefix_key, templates, context_name, station=station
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


def resolve_results_and_stage_tag(
    results_dir: Path = DEFAULT_RESULTS_DIR,
) -> tuple[Path, Path | None, list[tuple[str, Path]], str] | None:
    """Locate Results, Reference_Setup, the 3 VBH folders, and prompt for stage label."""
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

    vbh_cases: list[tuple[str, Path]] = []
    for name in DEFAULT_VBH_CASES:
        p = active_results / name
        if p.is_dir():
            vbh_cases.append((name, p))

    if len(vbh_cases) < 3:
        for p in sorted(active_results.iterdir()):
            if (
                p.is_dir()
                and p.name != "Reference_Setup"
                and (p.name, p) not in vbh_cases
            ):
                vbh_cases.append((p.name, p))
            if len(vbh_cases) == 3:
                break

    if len(vbh_cases) < 3:
        root.destroy()
        print(
            f"[Error] Expected 3 VBH folders in {active_results}, found {len(vbh_cases)}."
        )
        return None

    discovered_cases: list[str] = []
    discovered_stages: list[str] = []
    for _, case_path in vbh_cases[:3]:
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
        f"Select LE stage tag for filename (all cases will still be plotted):\n"
        f"Stages: {stage_options_str}\n"
        f"All cases: {cases_hint_str}",
        initialvalue=default_stage,
        parent=root,
    )
    root.destroy()

    if selected_stage is None:
        return None

    stage_label = selected_stage.strip() or default_stage
    return active_results, ref_existing, vbh_cases[:3], stage_label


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
        context_name="Reference_Setup",
        station=station,
    )


def plot_all_cases_3x4(
    ref_dir: Path | None,
    vbh_cases: list[tuple[str, Path]],
    stage_tag: str = "LE2",
    include_ref: bool = True,
    save_path: Path | None = None,
    station: str = "out",
) -> None:
    """Compact 3x4 hub-to-shroud matrix for a given station ('out' or 'in')."""
    fig, axes = plt.subplots(
        nrows=3,
        ncols=4,
        sharex="col",
        sharey="row",
        figsize=(10.0, 12),
    )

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

    ordered_case_labels = sort_case_labels(all_case_labels)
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
            scale_factor,
            max_xticks,
        ) in enumerate(METRICS):
            templates = in_templates if station.lower() == "in" else out_templates
            ax = axes[row_idx, col_idx]
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            for canon_label, raw_folder_name, sub_dir in sub_folders:
                series = load_spanwise_series(
                    sub_dir,
                    prefix_key,
                    templates,
                    scale_factor,
                    context_name=raw_folder_name,
                    station=station,
                )
                if series is None:
                    print(
                        f"[Warning] Missing {prefix_key}_{station} in '{vbh_label}/{raw_folder_name}'"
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
                ref_series = _find_ref_series(
                    ref_dir,
                    sub_folders,
                    prefix_key,
                    templates,
                    scale_factor,
                    station=station,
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

            if row_idx == 2:
                ax.set_xlabel(xlabel, labelpad=3)

            if col_idx == 0:
                ax.set_ylabel(
                    f"{disp_row_label}\nRelative Kanalhöhe [-]",
                    labelpad=4,
                )

            ax.set_ylim(0.0, 1.0)

            if max_xticks is not None:
                ax.xaxis.set_major_locator(ticker.MaxNLocator(nbins=max_xticks))

    sorted_legend_labels = sort_case_labels(list(legend_entries.keys()))
    sorted_legend_handles = [legend_entries[lbl] for lbl in sorted_legend_labels]

    fig.subplots_adjust(
        left=0.075,
        right=0.992,
        top=0.945,
        bottom=0.07,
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
            bbox_to_anchor=(0.53, 0.995),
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

        out_file = DEFAULT_SAVE_DIR / f"matrix_3x4_out_{safe_stage}_all_cases.pdf"
        plot_all_cases_3x4(
            ref_dir=ref_folder,
            vbh_cases=vbh_folders,
            stage_tag=chosen_stage,
            include_ref=True,
            save_path=out_file,
            station="out",
        )

        in_file = DEFAULT_SAVE_DIR / f"matrix_3x4_in_{safe_stage}_all_cases.pdf"
        plot_all_cases_3x4(
            ref_dir=ref_folder,
            vbh_cases=vbh_folders,
            stage_tag=chosen_stage,
            include_ref=True,
            save_path=in_file,
            station="in",
        )

        plt.show()