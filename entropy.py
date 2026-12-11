from pathlib import Path
import re
import tkinter as tk
from tkinter import filedialog, messagebox
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DEFAULT_RESULTS_DIR = Path.home() / "Desktop" / "Studienarbeit" / "results"
DEFAULT_REF_DIR = DEFAULT_RESULTS_DIR / "Reference_Setup"
DEFAULT_OUT_DIR = Path.home() / "Desktop" / "Studienarbeit" / "results_graphics"

CAVITIES = ("CAV2", "CAV4", "CAV6")
UNIT_LABEL = "J/(K cfxs)"
NUM_RE = re.compile(r"^([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)")


def parse_numeric_value(raw_val: object) -> float:
    """Extract leading float from a CFX table value string."""
    if raw_val is None or (isinstance(raw_val, float) and np.isnan(raw_val)):
        return np.nan
    match = NUM_RE.match(str(raw_val).strip())
    return float(match.group(1)) if match else np.nan


def load_table_map(table_path: Path) -> dict[str, float]:
    """Load a CFX Variable,Value CSV into a {variable_name: float_value} dict."""
    df = pd.read_csv(table_path, skipinitialspace=True)
    if "Variable" not in df.columns or "Value" not in df.columns:
        raise ValueError(f"Expected 'Variable' and 'Value' columns in {table_path}")

    mapping: dict[str, float] = {}
    for _, row in df.iterrows():
        var_name = str(row["Variable"]).strip()
        if not var_name or var_name.lower() == "nan":
            continue
        mapping[var_name] = parse_numeric_value(row["Value"])
    return mapping


def select_parent_cases_folder(initial_dir: Path) -> Path | None:
    """Prompt user to select the folder containing all case subfolders."""
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    init_path = str(initial_dir if initial_dir.exists() else Path.home())
    selected = filedialog.askdirectory(
        title="Select Folder Containing All Cases",
        initialdir=init_path,
    )
    root.destroy()

    if not selected:
        return None

    folder = Path(selected)
    if not folder.exists():
        messagebox.showerror("Error", f"Folder does not exist:\n{folder}")
        return None
    return folder


def resolve_reference_folder(cases_parent: Path, default_ref: Path) -> Path | None:
    """Locate reference table.csv inside cases_parent, default_ref, or via folder dialog."""
    for candidate in (cases_parent / "Reference_Setup", cases_parent / "Reference", default_ref):
        if candidate.exists() and (candidate / "table.csv").exists():
            return candidate

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    selected = filedialog.askdirectory(
        title="Select Reference Folder Containing table.csv",
        initialdir=str(cases_parent),
    )
    root.destroy()

    if selected and (Path(selected) / "table.csv").exists():
        return Path(selected)
    return None


def discover_case_subfolders(cases_parent: Path, ref_dir: Path | None) -> list[tuple[str, Path]]:
    """Return sorted [(case_name, case_path), ...] for subfolders with a table.csv."""
    found: list[tuple[str, Path]] = []
    for p in sorted(cases_parent.iterdir(), key=lambda x: x.name.lower()):
        if not p.is_dir():
            continue
        if ref_dir is not None and p.resolve() == ref_dir.resolve():
            continue
        if p.name.lower() in {"reference", "reference_setup"}:
            continue
        if (p / "table.csv").exists():
            found.append((p.name, p))
    return found


def get_vbh_cavity_total_entropy(case_vars: dict[str, float], cavity: str) -> float:
    """Return totalDeltaEntropy <cavity> VBH ... value if present in case_vars."""
    pattern = re.compile(rf"^totalDeltaEntropy\s+{cavity}\s+VBH(?:\s+.*)?$", re.IGNORECASE)
    for key, val in case_vars.items():
        if pattern.match(key) and np.isfinite(val):
            return float(val)
    return np.nan


def plot_all_cavities_single_chart(
    cases_parent: Path,
    ref_dir: Path | None = None,
    out_dir: Path = DEFAULT_OUT_DIR,
    show_plots: bool = True,
) -> pd.DataFrame:
    """Plot CAV2, CAV4, CAV6 on the x-axis with Reference first, no gaps, and J/(K*s) unit."""
    plt.style.use("bmh")
    plt.rcParams["font.family"] = "serif"

    ref_resolved = resolve_reference_folder(cases_parent, ref_dir or DEFAULT_REF_DIR)
    ref_vars = load_table_map(ref_resolved / "table.csv") if ref_resolved else {}

    cases = discover_case_subfolders(cases_parent, ref_resolved)
    if not cases:
        print(f"[Info] No case subfolders with table.csv found in '{cases_parent}'.")
        return pd.DataFrame()

    case_names = [name for name, _ in cases]
    case_maps = {name: load_table_map(cpath / "table.csv") for name, cpath in cases}

    series_names = ["Reference"] + case_names
    prop_colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    series_colors = {
        sname: ("#222222" if sname == "Reference" else prop_colors[(i - 1) % len(prop_colors)])
        for i, sname in enumerate(series_names)
    }

    fig, ax = plt.subplots(figsize=(8.8, 5.0))
    group_centers = np.arange(len(CAVITIES), dtype=float)
    bar_width = min(0.11, 0.72 / max(len(series_names), 1))

    all_plotted_vals: list[float] = []
    records: list[dict[str, object]] = []

    for g_idx, cav in enumerate(CAVITIES):
        ref_val = ref_vars.get(f"deltaEntropy {cav}", np.nan)

        present_bars: list[tuple[str, float]] = []
        if np.isfinite(ref_val):
            present_bars.append(("Reference", float(ref_val)))

        for cname in case_names:
            v_val = get_vbh_cavity_total_entropy(case_maps[cname], cav)
            records.append(
                {
                    "Cavity": cav,
                    "Case": cname,
                    "Unit": UNIT_LABEL,
                    "Reference_deltaEntropy": ref_val,
                    "VBH_totalDeltaEntropy": v_val,
                    "Diff": (
                        v_val - ref_val
                        if np.isfinite(v_val) and np.isfinite(ref_val)
                        else np.nan
                    ),
                }
            )
            if np.isfinite(v_val):
                present_bars.append((cname, v_val))

        n_present = len(present_bars)
        for j, (sname, val) in enumerate(present_bars):
            offset = (j - (n_present - 1) / 2.0) * bar_width
            ax.bar(
                group_centers[g_idx] + offset,
                val,
                width=bar_width * 0.92,
                color=series_colors[sname],
                edgecolor="none",
            )
            all_plotted_vals.append(val)

    legend_handles = [
        plt.Rectangle(
            (0, 0), 1, 1, facecolor=series_colors[sname], edgecolor="none", label=sname
        )
        for sname in series_names
    ]

    if all_plotted_vals:
        y_min, y_max = float(np.min(all_plotted_vals)), float(np.max(all_plotted_vals))
        pad = max((y_max - y_min) * 0.20, 0.1)
        ax.set_ylim(max(0.0, y_min - pad), y_max + pad)

    ax.set_xticks(group_centers)
    ax.set_xticklabels(CAVITIES)
    ax.set_ylabel(f"Entropy Change Rate [{UNIT_LABEL}]")
    ax.set_title("Cavity Entropy Change Across Cases")
    ax.legend(
        handles=legend_handles,
        loc="best",
        frameon=True,
        ncol=2 if len(series_names) > 4 else 1,
        title=f"Unit: {UNIT_LABEL}",
    )

    fig.tight_layout()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_pdf = out_dir / "cavity_entropy_all_cavities.pdf"
    fig.savefig(out_pdf, format="pdf", bbox_inches="tight")
    print(f"Saved: {out_pdf.resolve()}")
    if show_plots:
        plt.show()
    plt.close(fig)

    comp_df = pd.DataFrame(records)
    csv_path = out_dir / "cavity_entropy_all_cases.csv"
    comp_df.to_csv(csv_path, index=False)
    print(f"Saved table: {csv_path.resolve()}")
    return comp_df


if __name__ == "__main__":
    parent_folder = select_parent_cases_folder(DEFAULT_RESULTS_DIR)
    if parent_folder:
        plot_all_cavities_single_chart(
            cases_parent=parent_folder,
            ref_dir=DEFAULT_REF_DIR,
            out_dir=DEFAULT_OUT_DIR / parent_folder.name,
            show_plots=True,
        )