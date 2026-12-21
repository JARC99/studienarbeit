import os
from pathlib import Path
import re
import tkinter as tk
from tkinter import filedialog, simpledialog
import matplotlib.pyplot as plt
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

ENTROPY_FILENAME = "entropy_inlet_to_outlet.csv"
DEFAULT_RESULTS_DIR = Path("/home/jarc/Desktop/studienarbeit/Results")
DEFAULT_VBH_CASES = ("VBH_TH", "VBH_wCAV", "VBH_G")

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

# Positional palette matching mass-flow ratio plot: cyan, magenta, yellow, green, blue, orange
PALETTE_HEX: tuple[str, ...] = (
    "#00E5E5",  # 0: cyan
    "#E6007E",  # 1: magenta
    "#F5E600",  # 2: yellow
    "#00D800",  # 3: green
    "#3B82F6",  # 4+: blue
    "#FF7F0E",  # 5+: orange
)

# Positional markers matching mass-flow ratio plot: circle, square, plus, diamond, ...
PALETTE_MARKERS: tuple[str, ...] = (
    "o",  # 0: circle
    "s",  # 1: square
    "P",  # 2: plus
    "D",  # 3: diamond
    "^",  # 4+: triangle up
    "v",  # 5+: triangle down
)

# Scatter area (46.0 pt^2) converted to equivalent plot markersize (points)
MASSFLOW_MARKER_SIZE: float = float(np.sqrt(46.0))

LINE_STYLES: tuple[str, ...] = ("-", "--", "-.", ":")

SECTION_RANGES: tuple[tuple[float, float, str], ...] = (
    (0.0, 1.0, "Eintritt"),
    (1.0, 2.0, "LE1"),
    (2.0, 3.0, "LA1"),
    (3.0, 4.0, "LE2"),
    (4.0, 5.0, "LA2"),
    (5.0, 6.0, "LE3"),
    (6.0, 7.0, "LA3"),
    (7.0, 8.0, "LE4"),
    (8.0, 9.0, "LA4"),
    (9.0, 11.0, "Austritt"),
)

SECTION_SHADE_COLOR = "#DCE8F5"
SECTION_SHADE_ALPHA = 0.35

ENTROPY_SCALE_FACTOR = 1.0
ENTROPY_YLABEL = r"$\Delta s$ $\left[\frac{\mathrm{J}}{\mathrm{kg}\cdot \mathrm{K}}\right]$"


def format_vbh_display_name(vbh_key: str) -> str:
    """Return thesis display label for a VBH folder key."""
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


def get_style_for_curve(
    curve_idx: int,
) -> tuple[str, str, str | None, int | None]:
    """Return (color, linestyle, marker, markevery) matching the mass-flow plot palette."""
    color = PALETTE_HEX[curve_idx % len(PALETTE_HEX)]
    marker = PALETTE_MARKERS[curve_idx % len(PALETTE_MARKERS)]
    linestyle = LINE_STYLES[curve_idx % len(LINE_STYLES)]
    return color, linestyle, marker, 22


def prompt_vbh_selection(
    parent: tk.Misc,
    available_cases: list[tuple[str, Path]],
) -> list[tuple[str, Path]] | None:
    """Prompt user to pick which VBH designs to plot (comma-separated or 'all')."""
    if not available_cases:
        return None

    available_keys = [name for name, _ in available_cases]
    default_keys = available_keys[:3] if len(available_keys) > 3 else available_keys
    default_input = ", ".join(default_keys)
    options_lines = "\n".join(
        f"  - {name} ({format_vbh_display_name(name)})" for name, _ in available_cases
    )

    response = simpledialog.askstring(
        "Select VBH Designs",
        f"Enter VBH designs to plot vs '{REF_LABEL}' (comma-separated, or 'all'):\n"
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
    """Load CFX chart CSV starting after the [Data] section header (or standard CSV)."""
    lines = filepath.read_text(encoding="utf-8", errors="replace").splitlines()
    data_idx = next(
        (i for i, line in enumerate(lines) if line.strip().lower() == "[data]"),
        None,
    )
    if data_idx is not None:
        df = pd.read_csv(filepath, skiprows=data_idx + 1, skipinitialspace=True)
    else:
        df = pd.read_csv(filepath, skipinitialspace=True)
    df.columns = [c.strip() for c in df.columns]
    return df


def load_entropy_profile(csv_path: Path) -> tuple[pd.Series, pd.Series, str] | None:
    """
    Load (x_adj, delta_s, x_col_name) sorted ascending by first column,
    adjusted (+9 for x < 2.00001, -2 for x >= 2.00001), re-sorted ascending by
    adjusted x, and shifted so the first value equals 0 (s - s[0]).
    """
    if not csv_path.exists() or not csv_path.is_file():
        return None

    df = load_cfx_csv(csv_path)
    if df.empty or len(df.columns) < 2:
        print(f"[Warning] Unexpected column structure in {csv_path}")
        return None

    x_col = df.columns[0]
    entropy_col = next(
        (
            c
            for c in df.columns
            if c != x_col
            and any(k in c.lower() for k in ("entropy", "entropie", "s [", "s_"))
        ),
        df.columns[-1],
    )

    x_num = pd.to_numeric(df[x_col], errors="coerce")
    y_num = pd.to_numeric(df[entropy_col], errors="coerce")
    sorted_valid = (
        pd.DataFrame({"x": x_num, "y": y_num})
        .dropna()
        .sort_values(by="x", ascending=True)
        .reset_index(drop=True)
    )
    if sorted_valid.empty:
        print(f"[Warning] No valid numeric data in {csv_path}")
        return None

    x_adj = sorted_valid["x"].copy()
    mask_lt2 = x_adj < 2.00001
    mask_ge2 = x_adj >= 2.00001
    x_adj[mask_lt2] = x_adj[mask_lt2] + 9.0
    x_adj[mask_ge2] = x_adj[mask_ge2] - 2.0

    y_scaled = sorted_valid["y"] / ENTROPY_SCALE_FACTOR
    resorted = (
        pd.DataFrame({"x_adj": x_adj, "y": y_scaled})
        .sort_values(by="x_adj", ascending=True)
        .reset_index(drop=True)
    )
    delta_s = resorted["y"] - resorted["y"].iloc[0]

    return resorted["x_adj"], delta_s, x_col


def _find_ref_entropy_for_sub(
    ref_dir: Path | None,
    raw_sub_name: str,
) -> tuple[pd.Series, pd.Series, str, Path] | None:
    """Look up reference entropy_inlet_to_outlet.csv and return (x, delta_s, x_col, csv_path)."""
    if ref_dir is None or not ref_dir.is_dir():
        return None

    candidates = [
        ref_dir / raw_sub_name / ENTROPY_FILENAME,
        ref_dir / ENTROPY_FILENAME,
    ]
    for cand in candidates:
        prof = load_entropy_profile(cand)
        if prof is not None:
            return (*prof, cand)

    target_canon = canonical_case_label(raw_sub_name)
    for sub in sorted(ref_dir.iterdir()):
        if sub.is_dir() and canonical_case_label(sub.name) == target_canon:
            cand = sub / ENTROPY_FILENAME
            prof = load_entropy_profile(cand)
            if prof is not None:
                return (*prof, cand)

    return None


def _plot_curve(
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
            markersize=MASSFLOW_MARKER_SIZE if marker else None,
            markerfacecolor=color if marker else None,
            markeredgecolor="#1A1A1A" if marker else None,
            markeredgewidth=0.7 if marker else None,
            linewidth=1.2,
            alpha=0.95,
            color=color,
            zorder=3,
            label=label,
        )
    legend_entries.setdefault(label, line)


def _apply_section_xaxis(ax: plt.Axes, max_data_x: float) -> None:
    """Set x-axis left limit to 0.0, shade alternating sections, and label sections horizontally."""
    max_sec_x = max(end for _, end, _ in SECTION_RANGES)
    ax.set_xlim(left=0.0, right=max(max_sec_x, max_data_x))
    ax.set_ylim(0)
    for idx, (start, end, _) in enumerate(SECTION_RANGES):
        if idx % 2 == 1:
            ax.axvspan(
                start,
                end,
                color=SECTION_SHADE_COLOR,
                alpha=SECTION_SHADE_ALPHA,
                zorder=0,
            )

    centers = [0.5 * (start + end) for start, end, _ in SECTION_RANGES]
    labels = [name for _, _, name in SECTION_RANGES]
    ax.set_xticks(centers)
    ax.set_xticklabels(labels, rotation=0, ha="center")

    for start, _, _ in SECTION_RANGES:
        if start > 0.0:
            ax.axvline(start, color="#BBBBBB", linestyle="--", linewidth=0.6, zorder=1)


def plot_entropy_inlet_to_outlet(
    ref_dir: Path | None,
    selected_cases: list[tuple[str, Path]],
    save_path: Path | None = None,
) -> None:
    """
    Plot all selected VBH designs and configuration subfolders together on a
    single 1x1 axis, comparing against Referenz, and print each plotted file.
    """
    if not selected_cases:
        return

    fig, ax = plt.subplots(nrows=1, ncols=1, figsize=(7, 4))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    legend_entries: dict[str, object] = {}
    curve_idx = 0
    plotted_any = False
    max_data_x = 0.0

    for vbh_key, case_dir in selected_cases:
        disp_design = format_vbh_display_name(vbh_key)
        subs: list[tuple[str, str, Path]] = []
        for p in sorted(case_dir.iterdir()):
            if p.is_dir() and (p / ENTROPY_FILENAME).exists():
                canon = canonical_case_label(p.name)
                subs.append((canon, p.name, p))
        subs.sort(key=lambda item: sort_case_labels([item[0]]).index(item[0]))

        for cfg_label, raw_name, sub_dir in subs:
            csv_file = sub_dir / ENTROPY_FILENAME
            prof = load_entropy_profile(csv_file)
            if prof is None:
                continue

            print(f"[Plot] {csv_file.resolve()} ({disp_design} — {cfg_label})")
            x_vals, y_vals, _ = prof
            max_data_x = max(max_data_x, float(x_vals.max()))
            color, ls, marker, markevery = get_style_for_curve(curve_idx)
            curve_idx += 1
            plotted_any = True

            curve_label = f"{disp_design} — {cfg_label}"
            _plot_curve(
                ax,
                x_vals,
                y_vals,
                label=curve_label,
                color=color,
                linestyle=ls,
                marker=marker,
                markevery=markevery,
                legend_entries=legend_entries,
                is_ref=False,
            )

            ref_prof = _find_ref_entropy_for_sub(ref_dir, raw_name)
            if ref_prof is not None:
                rx, ry, _, ref_csv = ref_prof
                max_data_x = max(max_data_x, float(rx.max()))
                print(f"[Plot] {ref_csv.resolve()} ({REF_LABEL} — {cfg_label})")
                _plot_curve(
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

    if not plotted_any:
        plt.close(fig)
        print(f"[Warning] No '{ENTROPY_FILENAME}' files found in selected designs.")
        return

    _apply_section_xaxis(ax, max_data_x=max_data_x)
    ax.set_xlabel("Section", labelpad=4)
    ax.set_ylabel(ENTROPY_YLABEL, labelpad=4)

    fig.subplots_adjust(
        left=0.13,
        right=0.99,
        top=0.86,
        bottom=0.14,
    )

    if legend_entries:
        labels = list(legend_entries.keys())
        if REF_LABEL in labels:
            labels = [REF_LABEL] + [lbl for lbl in labels if lbl != REF_LABEL]
        handles = [legend_entries[lbl] for lbl in labels]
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

    out_pdf = (
        DEFAULT_SAVE_DIR
        / f"entropy_inlet_to_outlet_{len(selected_cases)}_designs_vs_ref.pdf"
    )
    plot_entropy_inlet_to_outlet(
        ref_dir=ref_existing,
        selected_cases=selected_cases,
        save_path=out_pdf,
    )

    plt.show()