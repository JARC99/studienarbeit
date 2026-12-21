import os
from pathlib import Path
import re
import tkinter as tk
from tkinter import filedialog, simpledialog
import matplotlib.pyplot as plt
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
    "LA2",
    "LA3",
    "LA4",
    "LE2-LE3",
    "LE2-LE4",
    "LE3-LE4",
    "LE2-LE3-LE4",
)

CASE_STYLES: dict[str, tuple[str, str, str | None, int | None]] = {
    "LE2": ("#1E6BFF", "-", "D", 22),
    "LE3": ("#14B814", "--", "s", 22),
    "LE4": ("#D96B00", "-.", "^", 22),
    "LA2": ("#1E6BFF", "-", "D", 22),
    "LA3": ("#14B814", "--", "s", 22),
    "LA4": ("#D96B00", "-.", "^", 22),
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

BL_SPANS = [
    ("bl050", ("050", "50"), "50 % Relative Kanalhöhe", 1e5),
    ("bl080", ("080", "80"), "80 % Relative Kanalhöhe", 1e5),
    ("bl095", ("095", "95"), "95 % Relative Kanalhöhe", 1e5),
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
    """Extract normalized stage tokens like LE2, LE3, LE4, LA2, LA3, LA4."""
    tokens: list[str] = []
    for raw in re.findall(r"L[AE]?\d+|E\d+", name, flags=re.IGNORECASE):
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
    """Return (color, linestyle, marker, markevery) with original high-contrast styling."""
    if label in CASE_STYLES:
        return CASE_STYLES[label]
    color = FALLBACK_COLORS[fallback_idx % len(FALLBACK_COLORS)]
    linestyle = FALLBACK_LINESTYLES[fallback_idx % len(FALLBACK_LINESTYLES)]
    marker = FALLBACK_MARKERS[fallback_idx % len(FALLBACK_MARKERS)]
    markevery = 22 if marker is not None else None
    return color, linestyle, marker, markevery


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
    """Find blade loading CSV (e.g., Ptot_BL050_LA4.csv) for span and LE/LA stage."""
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
                f"BL{tok}_{stg}.csv",
            ):
                candidate = folder_dir / candidate_name
                if candidate.exists():
                    return candidate

    csv_files = sorted(folder_dir.glob("*.csv"))
    if not csv_files:
        csv_files = sorted(folder_dir.rglob("*.csv"))

    stage_low = stage_clean.lower()
    for csv_file in csv_files:
        stem_low = csv_file.stem.lower()
        if _span_matches(stem_low, span_tokens) and _stage_matches(stem_low, stage_low):
            return csv_file

    return None


def load_bl_series(
    folder_dir: Path,
    span_tokens: tuple[str, ...],
    stage_tag: str,
    scale_factor: float = 1e5,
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

    y_col = val_cols[0]
    x_vals = pd.to_numeric(df[x_col], errors="coerce")
    y_vals = pd.to_numeric(df[y_col], errors="coerce")
    valid = x_vals.notna() & y_vals.notna()
    if not valid.any():
        print(f"[Warning] No numeric data rows found in '{csv_path}'")
        return None

    return x_vals[valid].reset_index(drop=True), (
        y_vals[valid] / scale_factor
    ).reset_index(drop=True)


def resolve_results_and_stage_tag(
    results_dir: Path = DEFAULT_RESULTS_DIR,
) -> tuple[Path, Path | None, list[tuple[str, Path]], str] | None:
    """Locate Results, Reference_Setup, selected VBH folders, and prompt for LE/LA stage."""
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

    discovered_stages: list[str] = []
    for _, case_path in selected_cases:
        for sub in sorted(case_path.iterdir()):
            if not sub.is_dir():
                continue
            for tok in extract_stage_tokens(sub.name):
                if tok not in discovered_stages:
                    discovered_stages.append(tok)
            for csv_file in sorted(sub.rglob("*.csv")):
                m = re.search(
                    r"_(L[AE]\d+)(?:_|$)", csv_file.stem, flags=re.IGNORECASE
                )
                if m:
                    st = m.group(1).upper()
                    if st not in discovered_stages:
                        discovered_stages.append(st)

    discovered_stages = sort_case_labels(discovered_stages)
    default_stage = (
        "LA4"
        if "LA4" in discovered_stages
        else (
            "LE2"
            if "LE2" in discovered_stages
            else (discovered_stages[0] if discovered_stages else "LA4")
        )
    )
    stage_options_str = (
        ", ".join(discovered_stages)
        if discovered_stages
        else "LE2, LE3, LE4, LA2, LA3, LA4"
    )

    selected_stage = simpledialog.askstring(
        "Select LE or LA Stage",
        f"Enter the LE or LA stage to plot blade loading for:\n"
        f"Detected stages: {stage_options_str}",
        initialvalue=default_stage,
        parent=root,
    )
    root.destroy()

    if selected_stage is None:
        return None

    stage_label = selected_stage.strip().upper() or default_stage
    return active_results, ref_existing, selected_cases, stage_label


def plot_blade_loading_matrix(
    ref_dir: Path | None,
    vbh_cases: list[tuple[str, Path]],
    stage_tag: str = "LA4",
    include_ref: bool = True,
    save_path: Path | None = None,
) -> None:
    """Blade loading matrix: rows = selected VBH designs, columns = 0.50, 0.80, 0.95 span."""
    nrows = max(len(vbh_cases), 1)
    fig, axes = plt.subplots(
        nrows=nrows,
        ncols=3,
        sharex="col",
        sharey="row",
        figsize=(10.5, 3.0 * nrows),
        squeeze=False,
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
        for col_idx, (_, span_tokens, col_title, scale_factor) in enumerate(BL_SPANS):
            ax = axes[row_idx, col_idx]
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            for canon_label, raw_folder_name, sub_dir in sub_folders:
                series = load_bl_series(
                    sub_dir,
                    span_tokens=span_tokens,
                    stage_tag=stage_tag,
                    scale_factor=scale_factor,
                )
                if series is None:
                    avail = [f.name for f in sorted(sub_dir.glob("*.csv"))[:6]]
                    print(
                        f"[Warning] Missing {col_title} ({stage_tag}) in "
                        f"'{vbh_label}/{raw_folder_name}' (sample CSVs: {avail})"
                    )
                    continue

                x_vals, y_vals = series
                color, linestyle, marker, markevery = case_style_map[canon_label]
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
                    label=canon_label,
                )
                legend_entries.setdefault(canon_label, line)

            if include_ref and ref_dir is not None:
                ref_series = None
                for _, raw_folder_name, _ in sub_folders:
                    ref_subdir = ref_dir / raw_folder_name
                    if ref_subdir.is_dir():
                        ref_series = load_bl_series(
                            ref_subdir,
                            span_tokens=span_tokens,
                            stage_tag=stage_tag,
                            scale_factor=scale_factor,
                        )
                        if ref_series is not None:
                            break

                if ref_series is None:
                    ref_series = load_bl_series(
                        ref_dir,
                        span_tokens=span_tokens,
                        stage_tag=stage_tag,
                        scale_factor=scale_factor,
                    )

                if ref_series is not None:
                    rx, ry = ref_series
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
                    f"{disp_row_label}\n" + r"$p_t$ [$10^5\ \mathrm{Pa}$]",
                    labelpad=4,
                )

    sorted_legend_labels = sort_case_labels(list(legend_entries.keys()))
    sorted_legend_handles = [legend_entries[lbl] for lbl in sorted_legend_labels]

    fig.subplots_adjust(
        left=0.095,
        right=0.99,
        top=0.91,
        bottom=0.06,
        wspace=0.14,
        hspace=0.15,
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
    resolved = resolve_results_and_stage_tag(DEFAULT_RESULTS_DIR)
    if resolved is not None:
        _, ref_folder, vbh_folders, chosen_stage = resolved
        safe_stage = re.sub(r"[^A-Za-z0-9_-]+", "_", chosen_stage)
        out_file = (
            DEFAULT_SAVE_DIR
            / f"blade_loading_{len(vbh_folders)}x3_{safe_stage}_all_cases.pdf"
        )
        plot_blade_loading_matrix(
            ref_dir=ref_folder,
            vbh_cases=vbh_folders,
            stage_tag=chosen_stage,
            include_ref=True,
            save_path=out_file,
        )