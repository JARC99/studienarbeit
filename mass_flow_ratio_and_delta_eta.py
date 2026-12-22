import os
from pathlib import Path
import re
import tkinter as tk
from tkinter import filedialog, simpledialog
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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
        "axes.labelsize": 10.5,
        "xtick.labelsize": 10.5,
        "ytick.labelsize": 9.5,
        "legend.fontsize": 9.0,
        "axes.facecolor": "white",
        "axes.edgecolor": "#222222",
        "axes.linewidth": 1.1,
        "axes.grid": True,
        "grid.color": "#999999",
        "grid.linestyle": ":",
        "grid.linewidth": 0.65,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.major.size": 4.5,
        "ytick.major.size": 4.5,
        "ytick.minor.visible": True,
        "ytick.minor.size": 2.5,
    }
)

DEFAULT_RESULTS_DIR = Path("/home/jarc/Desktop/studienarbeit/Results")
DEFAULT_VBH_CASES = ("VBH_TH", "VBH_IP", "VBH_wCAV", "VBH_G")
DEFAULT_SAVE_DIR = (
    Path(
        r"C:\Users\PEY-YTF\Desktop\Studienarbeit\studienarbeit\halbzeit_besprechung\graphics"
    )
    if os.name == "nt"
    else Path("/home/jarc/Desktop/studienarbeit/Latex_Thesis_2026_revLW/graphics")
)

CONFIG_GROUPS = (
    "LE2",
    "LE3",
    "LE4",
    "LE2-LE3",
    "LE2-LE4",
    "LE3-LE4",
    "LE2-LE3-LE4",
)

# Display names by known folder key
DESIGN_LABELS: dict[str, str] = {
    "VBH_TH": "VBH k",
    "VBH_IP": "VBH IP",
    "VBH_wCAV": "VBH mCAV",
    "VBH_G": "VBH G",
}

# Positional palette: 1st = cyan, 2nd = magenta, 3rd = yellow, 4th = green
PALETTE_HEX: tuple[str, ...] = (
    "#00E5E5",  # 0: cyan
    "#E6007E",  # 1: magenta
    "#F5E600",  # 2: yellow
    "#00D800",  # 3: green
    "#3B82F6",  # 4+: blue
    "#FF7F0E",  # 5+: orange
)

# Positional markers for efficiency plot: 0 = circle, 1 = square, 2 = plus, 3 = diamond
PALETTE_MARKERS: tuple[str, ...] = (
    "o",  # 0: circle
    "s",  # 1: square
    "P",  # 2: plus
    "D",  # 3: diamond
    "^",  # 4+: triangle up
    "v",  # 5+: triangle down
)

# Shape denotes VBH2 (LE2), VBH3 (LE3), VBH4 (LE4) in the mass-flow / pressure-ratio matrices
VBH_STAGE_SHAPES: dict[str, tuple[str, str, float]] = {
    "VBH2": ("VBH2", "o", 46.0),
    "VBH3": ("VBH3", "s", 44.0),
    "VBH4": ("VBH4", "P", 50.0),
}

# Candidate variable names in table.csv for each VBH stage ratio
RATIO_KEYS_BY_STAGE: dict[str, tuple[str, ...]] = {
    "VBH2": (
        "ratioMassFlowCAV2 VBH LE2",
        "ratioMassFlowCAV2VBHLE2",
    ),
    "VBH3": (
        "ratioMassFlowCAV3 VBH LE3",
        "ratioMassFlowCAV3VBHLE3",
    ),
    "VBH4": (
        "ratioMassFlowCAV4 VBH LE4",
        "ratioMassFlowCAV4VBHLE4",
    ),
}

PRESSURE_RATIO_KEYS_BY_STAGE: dict[str, tuple[str, ...]] = {
    "VBH2": (
        "pressureRatioVBH2",
        "pressureRatio VBH2",
        "pressureRatioVBH LE2",
        "pressureRatio VBH LE2",
        "ratioPressureVBH2",
        "prVBH2",
        "pr_vbh2",
    ),
    "VBH3": (
        "pressureRatioVBH3",
        "pressureRatio VBH3",
        "pressureRatioVBH LE3",
        "pressureRatio VBH LE3",
        "ratioPressureVBH3",
        "prVBH3",
        "pr_vbh3",
    ),
    "VBH4": (
        "pressureRatioVBH4",
        "pressureRatio VBH4",
        "pressureRatioVBH LE4",
        "pressureRatio VBH LE4",
        "ratioPressureVBH4",
        "prVBH4",
        "pr_vbh4",
    ),
}


def format_vbh_display_name(vbh_key: str) -> str:
    """Return thesis display label for a VBH folder key."""
    if vbh_key in DESIGN_LABELS:
        return DESIGN_LABELS[vbh_key]
    return re.sub(r"\bwCAV\b", "mCAV", vbh_key.replace("_", " "), flags=re.IGNORECASE)


def build_design_color_map(
    design_order: tuple[str, ...] | list[str],
) -> dict[str, str]:
    """Map each selected design dynamically by position: cyan, magenta, yellow, green, ..."""
    return {
        design_key: PALETTE_HEX[idx % len(PALETTE_HEX)]
        for idx, design_key in enumerate(design_order)
    }


def build_design_marker_map(
    design_order: tuple[str, ...] | list[str],
) -> dict[str, str]:
    """Map each selected design dynamically by position: circle, square, plus, diamond, ..."""
    return {
        design_key: PALETTE_MARKERS[idx % len(PALETTE_MARKERS)]
        for idx, design_key in enumerate(design_order)
    }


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
        f"Enter VBH designs to plot in desired order (0: circle/cyan, 1: square/magenta, 2: plus/yellow, 3: diamond/green):\n"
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
    selected_map = dict(available_cases)
    filtered: list[tuple[str, Path]] = []
    seen_keys: set[str] = set()

    for tok in requested_tokens:
        if tok in selected_map and tok not in seen_keys:
            filtered.append((tok, selected_map[tok]))
            seen_keys.add(tok)
        elif tok not in available_keys:
            print(f"[Warning] Requested VBH design '{tok}' not found in available folders.")

    if not filtered:
        print("[Warning] No matching VBH designs selected; plotting all available designs.")
        return available_cases

    return filtered


def extract_stage_tokens(name: str) -> list[str]:
    """Normalize stage tokens like L4 -> LE4."""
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
    """Map subfolder names to canonical labels like 'LE3-LE4'."""
    tokens = extract_stage_tokens(folder_name)
    return "-".join(tokens) if tokens else folder_name.strip()


def parse_table_csv(table_path: Path) -> dict[str, float]:
    """Read CFX table.csv (Variable, Value) and return numeric values (NaN on errors)."""
    df = pd.read_csv(table_path)
    df.columns = [c.strip().lower() for c in df.columns]
    var_col = "variable" if "variable" in df.columns else df.columns[0]
    val_col = "value" if "value" in df.columns else df.columns[1]

    parsed: dict[str, float] = {}
    for _, row in df.iterrows():
        key = str(row[var_col]).strip()
        raw_val = str(row[val_col]).strip()
        match = re.search(r"([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)", raw_val)
        if not match or "error" in raw_val.lower():
            parsed[key] = float("nan")
        else:
            parsed[key] = float(match.group(1))
    return parsed


def extract_ratio_value(vars_map: dict[str, float], stage_key: str) -> float:
    """Lookup numeric mass-flow ratio for VBH2, VBH3, or VBH4."""
    lower_map = {k.strip().lower(): v for k, v in vars_map.items()}
    for candidate in RATIO_KEYS_BY_STAGE.get(stage_key, ()):
        val = lower_map.get(candidate.strip().lower(), float("nan"))
        if np.isfinite(val):
            return float(val)
    return float("nan")


def extract_pressure_ratio_value(vars_map: dict[str, float], stage_key: str) -> float:
    """Lookup numeric pressure ratio for VBH2, VBH3, or VBH4."""
    lower_map = {k.strip().lower(): v for k, v in vars_map.items()}
    for candidate in PRESSURE_RATIO_KEYS_BY_STAGE.get(stage_key, ()):
        val = lower_map.get(candidate.strip().lower(), float("nan"))
        if np.isfinite(val):
            return float(val)

    stage_num = stage_key.replace("VBH", "")
    for key_low, val in lower_map.items():
        if not np.isfinite(val):
            continue
        if ("pressure" in key_low or "pr" in key_low) and (
            f"vbh{stage_num}" in key_low or f"le{stage_num}" in key_low
        ):
            return float(val)
    return float("nan")


def group_x_positions(
    n_points: int,
    center: float,
    span: float = 0.64,
    step: float | None = None,
) -> np.ndarray:
    """
    Spread n_points across a configuration group slot.
    If step is provided, adjacent markers are separated by `step` regardless of n_points.
    """
    if n_points <= 0:
        return np.array([], dtype=float)
    if n_points == 1:
        return np.array([center], dtype=float)
    effective_span = step * (n_points - 1) if step is not None else span
    return np.linspace(
        center - effective_span / 2.0, center + effective_span / 2.0, n_points
    )


def add_case_separators(ax: plt.Axes, n_groups: int) -> None:
    """Add subtle alternating column shading and vertical dividers between case columns."""
    for idx in range(n_groups):
        left_x = idx - 0.5
        right_x = idx + 0.5
        if idx % 2 == 1:
            ax.axvspan(left_x, right_x, color="#F2F4F7", alpha=0.85, zorder=0)
        if idx > 0:
            ax.axvline(
                left_x, color="#B8B8B8", linestyle="-", linewidth=0.85, zorder=1
            )


def collect_metrics(
    results_dir: Path,
    selected_designs: tuple[str, ...] | list[str] = DEFAULT_VBH_CASES,
) -> tuple[
    dict[str, dict[str, list[float]]],
    dict[str, dict[str, dict[str, list[float]]]],
    dict[str, dict[str, dict[str, list[float]]]],
]:
    """
    Collect:
    1. eff_data[design][config] = list of delta isentropic efficiency [%]
    2. mf_ratio_data[design][config][vbh_stage] = list of mass flow ratios for VBH2 / VBH3 / VBH4
    3. pr_ratio_data[design][config][vbh_stage] = list of pressure ratios for VBH2 / VBH3 / VBH4
    """
    ref_dir = results_dir / "Reference_Setup"
    ref_table_path = ref_dir / "table.csv"
    ref_vars = parse_table_csv(ref_table_path) if ref_table_path.exists() else {}
    ref_eff = ref_vars.get("isentropicEfficiency", float("nan"))

    designs_tuple = tuple(selected_designs)
    eff_data: dict[str, dict[str, list[float]]] = {d: {} for d in designs_tuple}
    mf_ratio_data: dict[str, dict[str, dict[str, list[float]]]] = {
        d: {} for d in designs_tuple
    }
    pr_ratio_data: dict[str, dict[str, dict[str, list[float]]]] = {
        d: {} for d in designs_tuple
    }

    for design in designs_tuple:
        case_dir = results_dir / design
        if not case_dir.is_dir():
            continue

        for sub in sorted(case_dir.iterdir()):
            if not sub.is_dir():
                continue
            t_path = sub / "table.csv"
            if not t_path.exists():
                continue

            cfg_label = canonical_case_label(sub.name)
            vars_map = parse_table_csv(t_path)

            eta_val = vars_map.get("isentropicEfficiency", float("nan"))
            if np.isfinite(eta_val) and np.isfinite(ref_eff):
                eff_data.setdefault(design, {}).setdefault(cfg_label, []).append(
                    (eta_val - ref_eff) * 100.0
                )

            for stage_key in ("VBH2", "VBH3", "VBH4"):
                r_val = extract_ratio_value(vars_map, stage_key)
                if np.isfinite(r_val):
                    mf_ratio_data.setdefault(design, {}).setdefault(
                        cfg_label, {}
                    ).setdefault(stage_key, []).append(r_val)

                pr_val = extract_pressure_ratio_value(vars_map, stage_key)
                if np.isfinite(pr_val):
                    pr_ratio_data.setdefault(design, {}).setdefault(
                        cfg_label, {}
                    ).setdefault(stage_key, []).append(pr_val)

    return eff_data, mf_ratio_data, pr_ratio_data


def plot_efficiency_grouped(
    eff_data: dict[str, dict[str, list[float]]],
    design_order: tuple[str, ...] | list[str] = DEFAULT_VBH_CASES,
    save_path: Path | None = None,
) -> None:
    """Plot efficiency difference [%] grouped by configuration with a top-center legend."""
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    color_map = build_design_color_map(design_order)
    marker_map = build_design_marker_map(design_order)
    group_centers = np.arange(len(CONFIG_GROUPS), dtype=float)
    add_case_separators(ax, len(CONFIG_GROUPS))

    ax.axhline(
        0.0,
        color="#777777",
        linestyle="-",
        linewidth=0.75,
        zorder=2,
    )

    legend_handles: list[Line2D] = []
    legend_labels: list[str] = []
    plotted_designs: set[str] = set()

    for idx, cfg in enumerate(CONFIG_GROUPS):
        group_points: list[tuple[str, float]] = []
        for design_key in design_order:
            for val in eff_data.get(design_key, {}).get(cfg, []):
                group_points.append((design_key, val))

        if not group_points:
            continue

        xs = group_x_positions(len(group_points), group_centers[idx], step=0.32)
        for x_pos, (design_key, val) in zip(xs, group_points):
            color = color_map[design_key]
            marker = marker_map[design_key]
            ax.scatter(
                [x_pos],
                [val],
                s=44.0,
                marker=marker,
                facecolor=color,
                edgecolor="#1A1A1A",
                linewidth=0.65,
                zorder=4,
            )
            plotted_designs.add(design_key)

    for design_key in design_order:
        if design_key in plotted_designs:
            disp_name = format_vbh_display_name(design_key)
            color = color_map[design_key]
            marker = marker_map[design_key]
            legend_labels.append(disp_name)
            legend_handles.append(
                Line2D(
                    [0],
                    [0],
                    marker=marker,
                    color="none",
                    label=disp_name,
                    markerfacecolor=color,
                    markeredgecolor="#1A1A1A",
                    markeredgewidth=0.65,
                    markersize=6.8,
                )
            )

    ax.set_xticks(group_centers)
    ax.set_xticklabels(CONFIG_GROUPS)
    ax.set_xlim(-0.5, len(CONFIG_GROUPS) - 0.5)
    ax.set_ylabel(r"$\Delta\eta_{s,tt}$ [%]")

    if legend_handles:
        leg = fig.legend(
            legend_handles,
            legend_labels,
            loc="upper center",
            ncol=len(legend_handles),
            frameon=True,
            facecolor="white",
            edgecolor="#888888",
            framealpha=0.95,
            borderpad=0.35,
            columnspacing=1.2,
            handletextpad=0.45,
            bbox_to_anchor=(0.54, 0.995),
        )
        leg.get_frame().set_linewidth(0.75)

    fig.subplots_adjust(
        left=0.105,
        right=0.988,
        top=0.87,
        bottom=0.11,
    )

    if save_path:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(
            save_path, format="pdf", dpi=600, bbox_inches="tight", pad_inches=0.03
        )
        print(f"Saved PDF to: {save_path.resolve()}")


def _plot_vbh_stage_matrix(
    ratio_data: dict[str, dict[str, dict[str, list[float]]]],
    ylabel_formula: str,
    design_order: tuple[str, ...] | list[str] = DEFAULT_VBH_CASES,
    save_path: Path | None = None,
    ylim: tuple[float, float] | None = None,
) -> None:
    """Shared matrix helper for VBH stage ratios (mass flow or pressure ratio)."""
    nrows = max(len(design_order), 1)
    fig, axes = plt.subplots(
        nrows=nrows,
        ncols=1,
        sharex=True,
        sharey=True,
        figsize=(8, 4 / nrows * nrows),
        squeeze=False,
    )

    color_map = build_design_color_map(design_order)
    group_centers = np.arange(len(CONFIG_GROUPS), dtype=float)
    used_stages: set[str] = set()
    all_vals: list[float] = []

    for row_idx, design_key in enumerate(design_order):
        ax = axes[row_idx, 0]
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        add_case_separators(ax, len(CONFIG_GROUPS))

        disp_name = format_vbh_display_name(design_key)
        color = color_map[design_key]

        for col_idx, cfg in enumerate(CONFIG_GROUPS):
            stage_map = ratio_data.get(design_key, {}).get(cfg, {})
            stage_points: list[tuple[str, float]] = []
            for stage_key in ("VBH2", "VBH3", "VBH4"):
                for val in stage_map.get(stage_key, []):
                    stage_points.append((stage_key, val))

            if not stage_points:
                continue

            xs = group_x_positions(len(stage_points), group_centers[col_idx], step=0.32)
            for x_pos, (stage_key, val) in zip(xs, stage_points):
                _, marker, size = VBH_STAGE_SHAPES[stage_key]
                ax.scatter(
                    [x_pos],
                    [val],
                    s=size,
                    marker=marker,
                    facecolor=color,
                    edgecolor="#1A1A1A",
                    linewidth=0.7,
                    zorder=4,
                )
                used_stages.add(stage_key)
                all_vals.append(float(val))

        ax.set_ylabel(f"{disp_name}\n" + ylabel_formula)

    if ylim is not None:
        axes[-1, 0].set_ylim(*ylim)
    elif all_vals:
        vmin, vmax = min(all_vals), max(all_vals)
        span = max(vmax - vmin, 0.04)
        pad = 0.25 * span
        axes[-1, 0].set_ylim(vmin - pad, vmax + pad)
    else:
        axes[-1, 0].set_ylim(bottom=0.0)

    axes[-1, 0].yaxis.set_major_locator(plt.MaxNLocator(nbins=4))
    axes[-1, 0].set_xticks(group_centers)
    axes[-1, 0].set_xticklabels(CONFIG_GROUPS)
    axes[-1, 0].set_xlim(-0.5, len(CONFIG_GROUPS) - 0.5)

    stage_handles: list[Line2D] = []
    stage_labels: list[str] = []
    for stage_key in ("VBH2", "VBH3", "VBH4"):
        if stage_key in used_stages:
            stage_label, marker, _ = VBH_STAGE_SHAPES[stage_key]
            stage_labels.append(stage_label)
            stage_handles.append(
                Line2D(
                    [0],
                    [0],
                    marker=marker,
                    color="none",
                    markerfacecolor="#E5E5E5",
                    markeredgecolor="#1A1A1A",
                    markeredgewidth=0.7,
                    markersize=7.0,
                )
            )

    if stage_handles:
        leg = fig.legend(
            stage_handles,
            stage_labels,
            loc="upper center",
            ncol=len(stage_handles),
            frameon=True,
            facecolor="white",
            edgecolor="#888888",
            framealpha=0.95,
            borderpad=0.35,
            columnspacing=1.2,
            handletextpad=0.45,
            bbox_to_anchor=(0.54, 0.995),
        )
        leg.get_frame().set_linewidth(0.75)

    fig.subplots_adjust(
        left=0.12,
        right=0.988,
        top=0.88,
        bottom=0.09,
        hspace=0.18,
    )

    if save_path:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(
            save_path, format="pdf", dpi=600, bbox_inches="tight", pad_inches=0.03
        )
        print(f"Saved PDF to: {save_path.resolve()}")


def plot_massflow_ratio_matrix(
    mf_ratio_data: dict[str, dict[str, dict[str, list[float]]]],
    design_order: tuple[str, ...] | list[str] = DEFAULT_VBH_CASES,
    save_path: Path | None = None,
) -> None:
    """
    Matrix with shared y-axis scale starting at 0,
    colored dynamically by selection order (cyan, magenta, yellow, green),
    and shaped by VBH2 (circle), VBH3 (square), VBH4 (plus).
    """
    _plot_vbh_stage_matrix(
        ratio_data=mf_ratio_data,
        ylabel_formula=r"$\dot{m}_{\mathrm{VBH}} / \dot{m}_{\mathrm{CAV}}$",
        design_order=design_order,
        save_path=save_path,
        ylim=None,
    )


def plot_pressure_ratio_matrix(
    pr_ratio_data: dict[str, dict[str, dict[str, list[float]]]],
    design_order: tuple[str, ...] | list[str] = DEFAULT_VBH_CASES,
    save_path: Path | None = None,
) -> None:
    """
    Matrix for VBH pressure ratios zoomed around ~1.0 so small differences are visible,
    colored dynamically by selection order (cyan, magenta, yellow, green),
    and shaped by VBH2 (circle), VBH3 (square), VBH4 (plus).
    """
    _plot_vbh_stage_matrix(
        ratio_data=pr_ratio_data,
        ylabel_formula=r"$\pi_{\mathrm{t,VBH}}$ [-]",
        design_order=design_order,
        save_path=save_path,
        ylim=(0.90, 1.12),
    )


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    results_path = DEFAULT_RESULTS_DIR
    if not results_path.exists():
        picked = filedialog.askdirectory(
            title="Select Results Folder",
            initialdir=str(Path.home()),
        )
        if not picked:
            root.destroy()
            raise SystemExit(0)
        results_path = Path(picked)

    available_cases: list[tuple[str, Path]] = []
    for name in DEFAULT_VBH_CASES:
        p = results_path / name
        if p.is_dir():
            available_cases.append((name, p))
    for p in sorted(results_path.iterdir()):
        if (
            p.is_dir()
            and p.name != "Reference_Setup"
            and (p.name, p) not in available_cases
        ):
            available_cases.append((p.name, p))

    selected_cases = prompt_vbh_selection(root, available_cases)
    root.destroy()

    if not selected_cases:
        raise SystemExit(0)

    selected_keys = tuple(name for name, _ in selected_cases)
    eff_map, mf_ratio_map, pr_ratio_map = collect_metrics(
        results_path, selected_designs=selected_keys
    )

    plot_efficiency_grouped(
        eff_map,
        design_order=selected_keys,
        save_path=DEFAULT_SAVE_DIR / "grouped_efficiency_delta.pdf",
    )

    plot_massflow_ratio_matrix(
        mf_ratio_map,
        design_order=selected_keys,
        save_path=DEFAULT_SAVE_DIR / f"grouped_massflow_ratio_{len(selected_keys)}x1.pdf",
    )

    plot_pressure_ratio_matrix(
        pr_ratio_map,
        design_order=selected_keys,
        save_path=DEFAULT_SAVE_DIR / f"grouped_pressure_ratio_{len(selected_keys)}x1.pdf",
    )

    plt.show()