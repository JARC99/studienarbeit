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

OP_CANDIDATE_FILENAMES = (
    "table_wOP.csv.csv",
    "table_wop.csv.csv",
    "table_wOPpoint.csv",
    "table_OPpoint.csv",
    "table_woppoint.csv",
    "table_oppoint.csv",
    "table_wOP.csv",
    "table_wop.csv",
    "table_wOP",
    "table_wop",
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

DEFAULT_SAVE_DIR = (
    Path(
        r"C:\Users\PEY-YTF\Desktop\Studienarbeit\studienarbeit\halbzeit_besprechung\graphics"
    )
    if os.name == "nt"
    else Path("/home/jarc/Desktop/studienarbeit/Latex_Thesis_2026_revLW/graphics")
)

PALETTE_HEX: tuple[str, ...] = (
    "#00E5E5",  # cyan
    "#E6007E",  # magenta
    "#F5E600",  # yellow
    "#00D800",  # green
    "#3B82F6",  # blue
    "#FF7F0E",  # orange
)

PRESSURE_RATIO_KEYS: tuple[tuple[str, str], ...] = (
    ("total2staticPressureRatio-LE2", "LE2"),
    ("total2staticPressureRatio-machine-LE3", "Maschine-LE3"),
    ("total2staticPressureRatio-machine-LE4", "Maschine-LE4"),
    ("total2staticPressureRatio-machine", "Maschine"),
)

MACHINE_PR_KEY = "total2staticPressureRatio-machine"
MASSFLOW_KEY = "machine_massflow"


def format_vbh_display_name(key: str) -> str:
    if key == REF_LABEL:
        return REF_LABEL
    if key in DISPLAY_NAMES:
        return DISPLAY_NAMES[key]
    return re.sub(r"\bwCAV\b", "mCAV", key.replace("_", " "), flags=re.IGNORECASE)


def _normalize_vbh_token(raw: str) -> str:
    cleaned = raw.strip()
    if not cleaned:
        return ""
    lowered = cleaned.lower().replace("-", "_").replace(" ", "_")
    alias_map = {
        "vbh_ip": "VBH_IP",
        "vbh_th": "VBH_TH",
        "vbh_k": "VBH_TH",
        "th": "VBH_TH",
        "k": "VBH_TH",
        "vbh_wcav": "VBH_wCAV",
        "vbh_mcav": "VBH_wCAV",
        "wcav": "VBH_wCAV",
        "mcav": "VBH_wCAV",
        "vbh_g": "VBH_G",
        "g": "VBH_G",
    }
    return alias_map.get(lowered, cleaned)


def _parse_numeric_cell(raw: str) -> float | None:
    text = str(raw).strip()
    if not text or "error" in text.lower() or "nan" in text.lower():
        return None
    # Strip trailing unit expressions such as "[kg s^-1]"
    text = re.sub(r"\[[^\]]*\]", "", text).strip()
    match = re.search(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", text)
    if not match:
        return None
    try:
        val = float(match.group(0))
        return val if np.isfinite(val) else None
    except ValueError:
        return None


def find_op_table(folder: Path) -> Path | None:
    if not folder.is_dir():
        return None
    for name in OP_CANDIDATE_FILENAMES:
        cand = folder / name
        if cand.is_file():
            return cand
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        name_low = p.name.lower()
        stem_low = p.stem.lower()
        if (
            "oppoint" in stem_low
            or name_low == "table_wop.csv.csv"
            or name_low == "table_wop.csv"
            or stem_low == "table_wop"
        ):
            return p
    return None


def load_op_metrics(csv_path: Path) -> dict[str, float]:
    """Parse key-value CFX operating point CSV into {metric_key: float_value}."""
    metrics: dict[str, float] = {}
    lines = csv_path.read_text(encoding="utf-8", errors="replace").splitlines()

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.lower().startswith("["):
            continue
        sep = ";" if stripped.count(";") > stripped.count(",") else ","
        parts = [p.strip() for p in stripped.split(sep, 1)]
        if len(parts) < 2:
            continue
        key, raw_val = parts[0], parts[1]
        val = _parse_numeric_cell(raw_val)
        if val is not None:
            metrics[key] = val

    return metrics


def prompt_vbh_selection(
    parent: tk.Misc,
    available_cases: list[tuple[str, Path]],
) -> list[tuple[str, Path]] | None:
    available_keys = [name for name, _ in available_cases]
    default_keys = [k for k in DEFAULT_VBH_CASES if k in available_keys] or available_keys
    options_lines = "\n".join(
        f"  - {name} ({format_vbh_display_name(name)})" for name, _ in available_cases
    )
    response = simpledialog.askstring(
        "Select VBH Designs",
        f"Enter VBH designs to compare vs '{REF_LABEL}' (comma-separated, or 'all'):\n"
        f"Available:\n{options_lines}",
        initialvalue=", ".join(default_keys),
        parent=parent,
    )
    if response is None:
        return None
    text = response.strip()
    if not text or text.lower() in {"all", "*"}:
        return available_cases
    requested = [
        _normalize_vbh_token(tok) for tok in re.split(r"[,\s;]+", text) if tok.strip()
    ]
    selected = [(n, p) for n, p in available_cases if n in set(requested)]
    return selected or [item for item in available_cases if item[0] in default_keys]


def collect_case_op_data(
    results_dir: Path,
    selected_cases: list[tuple[str, Path]],
) -> dict[str, dict[str, float]]:
    """Collect operating-point metrics for Reference_Setup and selected VBH cases."""
    data: dict[str, dict[str, float]] = {}

    ref_folder = results_dir / "Reference_Setup"
    ref_csv = find_op_table(ref_folder)
    if ref_csv is not None:
        data[REF_LABEL] = load_op_metrics(ref_csv)
        print(f"[OP] {REF_LABEL} -> {ref_csv.resolve()}")
    else:
        print(f"[Warning] No OP table found in {ref_folder}")

    for key, case_dir in selected_cases:
        op_csv = find_op_table(case_dir)
        if op_csv is None:
            for sub in sorted(case_dir.iterdir()):
                if sub.is_dir():
                    op_csv = find_op_table(sub)
                    if op_csv is not None:
                        break
        if op_csv is not None:
            data[key] = load_op_metrics(op_csv)
            print(f"[OP] {format_vbh_display_name(key)} -> {op_csv.resolve()}")
        else:
            print(f"[Warning] No OP table found for {key} in {case_dir}")

    return data


def print_and_save_summary(
    data: dict[str, dict[str, float]],
    save_csv_path: Path | None = None,
) -> pd.DataFrame:
    keys_to_report = [k for k, _ in PRESSURE_RATIO_KEYS] + [MASSFLOW_KEY]
    rows = []
    ref_metrics = data.get(REF_LABEL, {})

    for case_key, metrics in data.items():
        row = {"Case": format_vbh_display_name(case_key)}
        for m_key in keys_to_report:
            val = metrics.get(m_key, np.nan)
            row[m_key] = val
            ref_val = ref_metrics.get(m_key, np.nan)
            if case_key != REF_LABEL and np.isfinite(val) and np.isfinite(ref_val) and ref_val != 0:
                row[f"{m_key}_diff_pct"] = 100.0 * (val - ref_val) / ref_val
            else:
                row[f"{m_key}_diff_pct"] = 0.0 if case_key == REF_LABEL else np.nan
        rows.append(row)

    df = pd.DataFrame(rows)
    print("\n=== Operating Point Comparison Summary ===")
    print(df.to_string(index=False))

    if save_csv_path is not None:
        save_csv_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(save_csv_path, index=False)
        print(f"Saved summary CSV to: {save_csv_path.resolve()}")

    return df


def plot_op_comparison(
    data: dict[str, dict[str, float]],
    save_pdf_path: Path | None = None,
) -> None:
    case_keys = [k for k in data.keys() if k == REF_LABEL] + [
        k for k in data.keys() if k != REF_LABEL
    ]
    if not case_keys:
        print("[Warning] No operating point data available to plot.")
        return

    fig, (ax_stages, ax_mdot, ax_pr) = plt.subplots(
        nrows=1,
        ncols=3,
        figsize=(12.0, 4.0),
        gridspec_kw={"width_ratios": [2.2, 1.0, 1.0]},
    )

    for ax in (ax_stages, ax_mdot, ax_pr):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    n_cases = len(case_keys)
    bar_width = min(0.8 / max(n_cases, 1), 0.22)
    x_stage = np.arange(len(PRESSURE_RATIO_KEYS))

    legend_handles = []
    legend_labels = []

    for idx, case_key in enumerate(case_keys):
        disp_label = format_vbh_display_name(case_key)
        metrics = data[case_key]
        is_ref = case_key == REF_LABEL
        color = "#333333" if is_ref else PALETTE_HEX[(idx - 1) % len(PALETTE_HEX)]
        hatch = "//" if is_ref else None
        offset = (idx - 0.5 * (n_cases - 1)) * bar_width

        stage_vals = [metrics.get(m_key, np.nan) for m_key, _ in PRESSURE_RATIO_KEYS]
        bars_s = ax_stages.bar(
            x_stage + offset,
            stage_vals,
            width=bar_width,
            color=color,
            edgecolor="#1A1A1A",
            linewidth=0.7,
            hatch=hatch,
            alpha=0.92,
            label=disp_label,
        )
        legend_handles.append(bars_s[0])
        legend_labels.append(disp_label)

        mdot_val = metrics.get(MASSFLOW_KEY, np.nan)
        ax_mdot.bar(
            [idx],
            [mdot_val],
            width=0.68,
            color=color,
            edgecolor="#1A1A1A",
            linewidth=0.7,
            hatch=hatch,
            alpha=0.92,
        )

        pr_val = metrics.get(MACHINE_PR_KEY, np.nan)
        ax_pr.bar(
            [idx],
            [pr_val],
            width=0.68,
            color=color,
            edgecolor="#1A1A1A",
            linewidth=0.7,
            hatch=hatch,
            alpha=0.92,
        )

    ax_stages.set_xticks(x_stage)
    ax_stages.set_xticklabels([lbl for _, lbl in PRESSURE_RATIO_KEYS])
    ax_stages.set_ylabel(r"Druckverhältnis $\Pi$ [-]")
    ax_stages.set_title("Stufen- & Maschinendruckverhältnisse", pad=8)

    short_labels = [format_vbh_display_name(k) for k in case_keys]
    ax_mdot.set_xticks(np.arange(n_cases))
    ax_mdot.set_xticklabels(short_labels, rotation=20, ha="right")
    ax_mdot.set_ylabel(r"Massenstrom $\dot{m}$ [kg/s]")
    ax_mdot.set_title("Gesamt-Massenstrom", pad=8)

    ax_pr.set_xticks(np.arange(n_cases))
    ax_pr.set_xticklabels(short_labels, rotation=20, ha="right")
    ax_pr.set_ylabel(r"$\Pi_{\mathrm{machine}}$ [-]")
    ax_pr.set_title("Gesamt-Druckverhältnis", pad=8)

    fig.subplots_adjust(
        left=0.065,
        right=0.99,
        top=0.78,
        bottom=0.18,
        wspace=0.30,
    )

    leg = fig.legend(
        legend_handles,
        legend_labels,
        loc="upper center",
        ncol=min(len(legend_labels), 4),
        frameon=True,
        facecolor="white",
        edgecolor="#888888",
        framealpha=0.95,
        bbox_to_anchor=(0.53, 0.995),
    )
    leg.get_frame().set_linewidth(0.75)

    if save_pdf_path is not None:
        save_pdf_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(
            save_pdf_path,
            format="pdf",
            dpi=600,
            bbox_inches="tight",
            pad_inches=0.03,
        )
        print(f"Saved high-resolution PDF to: {save_pdf_path.resolve()}")

    plt.show()


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    results_dir = DEFAULT_RESULTS_DIR
    if not results_dir.exists():
        picked = filedialog.askdirectory(
            title="Select Results Folder",
            initialdir=str(Path.home()),
        )
        if not picked:
            root.destroy()
            raise SystemExit(0)
        results_dir = Path(picked)

    available = []
    for name in DEFAULT_VBH_CASES:
        p = results_dir / name
        if p.is_dir():
            available.append((name, p))
    for p in sorted(results_dir.iterdir()):
        if p.is_dir() and p.name != "Reference_Setup" and (p.name, p) not in available:
            available.append((p.name, p))

    selected = prompt_vbh_selection(root, available)
    root.destroy()
    if not selected:
        raise SystemExit(0)

    op_data = collect_case_op_data(results_dir, selected)
    summary_csv = DEFAULT_SAVE_DIR / "op_point_comparison.csv"
    out_pdf = DEFAULT_SAVE_DIR / "op_point_pressure_ratios_massflow.pdf"

    print_and_save_summary(op_data, save_csv_path=summary_csv)
    plot_op_comparison(op_data, save_pdf_path=out_pdf)