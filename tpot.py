import os
from pathlib import Path
import re
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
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

STAGE_GROUPS: dict[str, tuple[str, ...]] = {
    "LA": ("LA2", "LA3", "LA4"),
    "LE": ("LE2", "LE3", "LE4"),
}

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
    "LA1",
    "LA2",
    "LA3",
    "LA4",
    "LE2-LE3",
    "LE2-LE4",
    "LE3-LE4",
    "LE2-LE3-LE4",
)

# Positional palette matching the entropy / mass-flow plots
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
PRESSURE_SCALE_FACTOR: float = 1e5

BL_SPANS = [
    ("bl050", ("050", "50"), "50 % Relative Kanalhöhe", PRESSURE_SCALE_FACTOR),
    ("bl080", ("080", "80"), "80 % Relative Kanalhöhe", PRESSURE_SCALE_FACTOR),
    ("bl095", ("095", "95"), "95 % Relative Kanalhöhe", PRESSURE_SCALE_FACTOR),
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


def prompt_row_group_selection(parent: tk.Misc) -> str | None:
    """Prompt user to choose whether the rows plot LA or LE stages."""
    response = simpledialog.askstring(
        "Select Stage Group",
        "Plot LA or LE stages as rows?\n"
        "  - LA: LA2, LA3, LA4 (optional LA1)\n"
        "  - LE: LE2, LE3, LE4",
        initialvalue="LA",
        parent=parent,
    )
    if response is None:
        return None

    cleaned = response.strip().upper()
    if cleaned in STAGE_GROUPS:
        return cleaned

    print(f"[Warning] Unrecognized stage group '{response}'; defaulting to 'LA'.")
    return "LA"


def prompt_include_la1(parent: tk.Misc) -> bool:
    """Prompt user whether to include LA1 as an additional row (4x3 vs 3x3)."""
    return bool(
        messagebox.askyesno(
            "Include LA1?",
            "Include LA1 as an additional row (4x3 matrix instead of 3x3)?",
            default=messagebox.NO,
            parent=parent,
        )
    )


def load_cfx_csv(filepath: Path) -> pd.DataFrame:
    """Load CFX chart CSV starting after the [Data] section header (or line 0 if absent)."""
    lines = filepath.read_text(encoding="utf-8", errors="replace").splitlines()
    data_idx = next(
        (i for i, line in enumerate(lines) if line.strip().lower() == "[data]"),
        -1,
    )
    skiprows = data_idx + 1 if data_idx >= 0 else 0
    df = pd.read_csv(filepath, skiprows=skiprows, skipinitialspace=True)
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


def get_style_for_curve(curve_idx: int) -> tuple[str, str, str, int]:
    """Return (color, linestyle, marker, markevery) matching the entropy plot palette."""
    color = PALETTE_HEX[curve_idx % len(PALETTE_HEX)]
    marker = PALETTE_MARKERS[curve_idx % len(PALETTE_MARKERS)]
    linestyle = LINE_STYLES[curve_idx % len(LINE_STYLES)]
    return color, linestyle, marker, 22


def _span_matches(stem_low: str, span_tokens: tuple[str, ...]) -> bool:
    for tok in span_tokens:
        if tok.isdigit():
            num = int(tok)
            if re.search(rf"(?:bl|span)[_-]*0*{num}(?:$|[^0-9])", stem_low):
                return True
        if f"bl{tok.lower()}" in stem_low:
            return True
    return False


def _stage_matches(stem_low: str, stage_low: str) -> bool:
    return bool(
        re.search(rf"(?:^|[_-])({re.escape(stage_low)})(?:$|[_-])", stem_low)
        or stem_low.endswith(stage_low)
    )


def resolve_bl_file(
    folder_dir: Path,
    span_tokens: tuple[str, ...],
    stage_tag: str,
) -> Path | None:
    """Find total-pressure blade loading CSV (e.g., Ptot_BL080_LA2.csv)."""
    if not folder_dir.exists() or not folder_dir.is_dir():
        return None

    stage_clean = stage_tag.strip()
    stage_variants = {stage_clean, stage_clean.upper(), stage_clean.lower()}

    for tok in span_tokens:
        for stg in stage_variants:
            for candidate_name in (
                f"Ptot_BL{tok}_{stg}.csv",
                f"ptot_bl{tok}_{stg}.csv",
                f"Ptot_BL_{tok}_{stg}.csv",
                f"P_tot_BL{tok}_{stg}.csv",
                f"BL{tok}_{stg}.csv",
            ):
                candidate = folder_dir / candidate_name
                if candidate.exists():
                    return candidate

    csv_files = sorted(folder_dir.glob("*.csv"))
    if not csv_files:
        csv_files = sorted(folder_dir.rglob("*.csv"))

    stage_low = stage_clean.lower()
    ptot_matches: list[Path] = []
    fallback_matches: list[Path] = []
    for csv_file in csv_files:
        stem_low = csv_file.stem.lower()
        if _span_matches(stem_low, span_tokens) and _stage_matches(stem_low, stage_low):
            if "ptot" in stem_low or "p_tot" in stem_low or "pressure" in stem_low:
                ptot_matches.append(csv_file)
            elif not stem_low.startswith("cp"):
                fallback_matches.append(csv_file)

    if ptot_matches:
        return ptot_matches[0]
    return fallback_matches[0] if fallback_matches else None


def _select_pressure_column(val_cols: list[str]) -> str:
    """Pick total/absolute pressure column, avoiding pressure coefficient (Cp)."""
    for pattern in (
        r"\bp[\s_]*tot",
        r"total\s*pressure",
        r"pressure\s*in\s*stator",
        r"\bpressure\b",
        r"\bp\s*\[",
    ):
        for col in val_cols:
            col_low = col.strip().lower()
            if col_low.startswith("cp"):
                continue
            if re.search(pattern, col_low):
                return col

    non_cp = [c for c in val_cols if not c.strip().lower().startswith("cp")]
    return non_cp[0] if non_cp else val_cols[0]


def load_bl_series(
    folder_dir: Path,
    span_tokens: tuple[str, ...],
    stage_tag: str,
    scale_factor: float = PRESSURE_SCALE_FACTOR,
    debug_tag: str | None = None,
) -> tuple[pd.Series, pd.Series] | None:
    """Load (Streamwise, Total Pressure / scale_factor) in natural loop order."""
    csv_path = resolve_bl_file(folder_dir, span_tokens, stage_tag)
    if csv_path is None:
        return None

    try:
        df = load_cfx_csv(csv_path)
    except Exception as exc:
        print(f"[Warning] Failed reading '{csv_path}': {exc}")
        return None

    x_col = next(
        (c for c in df.columns if "streamwise" in c.strip().lower()),
        df.columns[0] if len(df.columns) > 0 else None,
    )
    val_cols = [c for c in df.columns if c != x_col]
    if x_col is None or not val_cols:
        print(f"[Warning] Unexpected columns {list(df.columns)} in '{csv_path}'")
        return None

    y_col = _select_pressure_column(val_cols)
    x_vals = pd.to_numeric(df[x_col], errors="coerce")
    y_vals = pd.to_numeric(df[y_col], errors="coerce")
    valid = x_vals.notna() & y_vals.notna()
    if not valid.any():
        print(f"[Warning] No numeric data rows found in '{csv_path}'")
        return None

    if debug_tag:
        print(f"[Plot] {debug_tag} -> {csv_path.resolve()} (col: {y_col})")

    return x_vals[valid].reset_index(drop=True), (
        y_vals[valid] / scale_factor
    ).reset_index(drop=True)


def resolve_results_and_designs(
    results_dir: Path = DEFAULT_RESULTS_DIR,
) -> tuple[Path, Path | None, list[tuple[str, Path]], tuple[str, ...]] | None:
    """Locate Results, Reference_Setup, selected VBH folders, and stage rows."""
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

    row_group = prompt_row_group_selection(root)
    if row_group is None:
        root.destroy()
        return None

    chosen_stages = STAGE_GROUPS[row_group]
    if row_group == "LA" and prompt_include_la1(root):
        chosen_stages = ("LA1",) + chosen_stages

    root.destroy()
    return active_results, ref_existing, selected_cases, chosen_stages


def plot_blade_loading_matrix_stages(
    ref_dir: Path | None,
    vbh_cases: list[tuple[str, Path]],
    stages: tuple[str, ...] = STAGE_GROUPS["LA"],
    include_ref: bool = True,
    allowed_cases_by_design: dict[str, set[str]] | None = ENTROPY_PLOTTED_CASES,
    save_path: Path | None = None,
) -> None:
    """Total-pressure blade loading matrix with shared x-axis and row-shared y-axis scales."""
    nrows = len(stages)
    fig, axes = plt.subplots(
        nrows=nrows,
        ncols=3,
        sharex=True,
        sharey="row",
        figsize=(9, 3.0 * nrows),
        squeeze=False,
    )

    curve_specs: list[tuple[str, str, str, Path, tuple[str, str, str, int]]] = []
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
    all_x_mins: list[float] = []
    all_x_maxs: list[float] = []

    for row_idx, stage_tag in enumerate(stages):
        for col_idx, (_, span_tokens, col_title, scale_factor) in enumerate(BL_SPANS):
            ax = axes[row_idx, col_idx]
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            for disp_design, canon_label, raw_folder_name, sub_dir, style in curve_specs:
                case_label = f"{disp_design} — {canon_label}"
                series = load_bl_series(
                    sub_dir,
                    span_tokens=span_tokens,
                    stage_tag=stage_tag,
                    scale_factor=scale_factor,
                    debug_tag=f"{stage_tag} | {col_title} | {case_label}",
                )
                if series is None:
                    avail = [f.name for f in sorted(sub_dir.glob("*.csv"))[:6]]
                    print(
                        f"[Warning] Missing {col_title} ({stage_tag}) in "
                        f"'{disp_design}/{raw_folder_name}' (sample CSVs: {avail})"
                    )
                    continue

                x_vals, y_vals = series
                all_x_mins.append(float(x_vals.min()))
                all_x_maxs.append(float(x_vals.max()))

                color, linestyle, marker, markevery = style
                (line,) = ax.plot(
                    x_vals,
                    y_vals,
                    linestyle=linestyle,
                    marker=marker,
                    markevery=markevery,
                    markersize=MASSFLOW_MARKER_SIZE,
                    markerfacecolor=color,
                    markeredgecolor="#1A1A1A",
                    markeredgewidth=0.65,
                    linewidth=1.15,
                    alpha=0.95,
                    color=color,
                    zorder=2,
                    label=case_label,
                )
                legend_entries.setdefault(case_label, line)

            if include_ref and ref_dir is not None:
                ref_series = None
                for _, _, raw_folder_name, _, _ in curve_specs:
                    ref_subdir = ref_dir / raw_folder_name
                    if ref_subdir.is_dir():
                        ref_series = load_bl_series(
                            ref_subdir,
                            span_tokens=span_tokens,
                            stage_tag=stage_tag,
                            scale_factor=scale_factor,
                            debug_tag=f"{stage_tag} | {col_title} | {REF_LABEL}",
                        )
                        if ref_series is not None:
                            break

                if ref_series is None:
                    ref_series = load_bl_series(
                        ref_dir,
                        span_tokens=span_tokens,
                        stage_tag=stage_tag,
                        scale_factor=scale_factor,
                        debug_tag=f"{stage_tag} | {col_title} | {REF_LABEL}",
                    )

                if ref_series is not None:
                    rx, ry = ref_series
                    all_x_mins.append(float(rx.min()))
                    all_x_maxs.append(float(rx.max()))

                    (ref_line,) = ax.plot(
                        rx,
                        ry,
                        linestyle=(0, (4, 2.5)),
                        linewidth=1.4,
                        color="#111111",
                        zorder=10,
                        label=REF_LABEL,
                    )
                    legend_entries.setdefault(REF_LABEL, ref_line)

            if row_idx == 0:
                ax.set_title(col_title, fontsize=10, pad=6)

            if row_idx == nrows - 1:
                ax.set_xlabel("Normierte Sehnenlänge [-]", labelpad=3)

            if col_idx == 0:
                ax.set_ylabel(
                    f"{stage_tag}\n" + r"$p_t$ [$10^5\ \mathrm{Pa}$]",
                    labelpad=4,
                )

    if all_x_mins and all_x_maxs:
        x_low = min(0.0, min(all_x_mins))
        x_high = max(1.0, max(all_x_maxs))
        axes[0, 0].set_xlim(x_low, x_high)

    labels = list(legend_entries.keys())
    if REF_LABEL in labels:
        labels = [REF_LABEL] + [lbl for lbl in labels if lbl != REF_LABEL]
    handles = [legend_entries[lbl] for lbl in labels]

    fig.subplots_adjust(
        left=0.095,
        right=0.99,
        top=0.91,
        bottom=0.06,
        wspace=0.18,
        hspace=0.18,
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
            bbox_to_anchor=(0.54, 0.995),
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
        _, ref_folder, vbh_folders, chosen_stages = resolved
        out_file = (
            DEFAULT_SAVE_DIR
            / f"blade_loading_ptot_{len(chosen_stages)}x3_{chosen_stages[0]}-{chosen_stages[-1]}_entropy_cases.pdf"
        )
        plot_blade_loading_matrix_stages(
            ref_dir=ref_folder,
            vbh_cases=vbh_folders,
            stages=chosen_stages,
            include_ref=True,
            allowed_cases_by_design=ENTROPY_PLOTTED_CASES,
            save_path=out_file,
        )