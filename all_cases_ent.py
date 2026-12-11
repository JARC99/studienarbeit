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
CAVITY_LABELS = {
    "CAV2": "CAV2 (VBH2)",
    "CAV4": "CAV4 (VBH3)",
    "CAV6": "CAV6 (VBH4)",
}
EXPECTED_CASES = (
    "LE2",
    "LE2-LE3",
    "LE2-LE3-LE4",
    "LE2-LE4",
    "LE3",
    "LE3-L4",
    "LE4",
)
UNIT_LABEL = "J/(K s)"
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


def discover_case_subfolders(cases_parent: Path, ref_dir: Path | None) -> dict[str, Path]:
    """Map case folder names to paths (case-insensitive lookup against EXPECTED_CASES)."""
    found: dict[str, Path] = {}
    for p in cases_parent.iterdir():
        if not p.is_dir():
            continue
        if ref_dir is not None and p.resolve() == ref_dir.resolve():
            continue
        if p.name.lower() in {"reference", "reference_setup"}:
            continue
        if (p / "table.csv").exists():
            found[p.name] = p
            for exp in EXPECTED_CASES:
                if p.name.lower() == exp.lower():
                    found[exp] = p
    return found


def compute_cavity_entropy_with_fallback(
    case_vars: dict[str, float],
    cavity: str,
) -> tuple[float, str]:
    """
    Return (entropy_rate, source_mode) for `cavity`:
    1) Use totalDeltaEntropy <cavity> VBH ... when VBH data is present for that cavity.
    2) Otherwise fall back to massFlow<cavity> * deltaSpecEntropy <cavity>.
    """
    vbh_pattern = re.compile(rf"^totalDeltaEntropy\s+{cavity}\s+VBH(?:\s+.*)?$", re.IGNORECASE)
    for key, val in case_vars.items():
        if vbh_pattern.match(key) and np.isfinite(val):
            return float(val), "totalDeltaEntropy_VBH"

    mdot = case_vars.get(f"massFlow{cavity}", np.nan)
    d_spec = case_vars.get(f"deltaSpecEntropy {cavity}", np.nan)
    if np.isfinite(mdot) and np.isfinite(d_spec):
        return float(mdot * d_spec), "massFlow_x_deltaSpecEntropy"

    return np.nan, "missing"


def plot_all_7_cases_plus_reference(
    cases_parent: Path,
    ref_dir: Path | None = None,
    out_dir: Path = DEFAULT_OUT_DIR,
    show_plots: bool = True,
) -> pd.DataFrame:
    """Plot CAV2 (VBH2), CAV4 (VBH3), CAV6 (VBH4) across all 7 cases + Reference."""
    plt.style.use("bmh")
    plt.rcParams["font.family"] = "serif"

    ref_resolved = resolve_reference_folder(cases_parent, ref_dir or DEFAULT_REF_DIR)
    ref_vars = load_table_map(ref_resolved / "table.csv") if ref_resolved else {}

    case_lookup = discover_case_subfolders(cases_parent, ref_resolved)
    extra_cases = [
        name for name in sorted(case_lookup.keys(), key=str.lower)
        if name not in EXPECTED_CASES
    ]
    ordered_cases = list(EXPECTED_CASES) + extra_cases
    case_maps = {
        cname: load_table_map(case_lookup[cname] / "table.csv")
        for cname in ordered_cases
        if cname in case_lookup
    }

    series_names = ["Reference"] + ordered_cases
    prop_colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    series_colors = {
        sname: ("#222222" if sname == "Reference" else prop_colors[(i - 1) % len(prop_colors)])
        for i, sname in enumerate(series_names)
    }

    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    group_centers = np.arange(len(CAVITIES), dtype=float)
    n_bars = len(series_names)
    bar_width = min(0.095, 0.78 / max(n_bars, 1))

    all_plotted_vals: list[float] = []
    records: list[dict[str, object]] = []

    for g_idx, cav in enumerate(CAVITIES):
        ref_val = ref_vars.get(f"deltaEntropy {cav}", np.nan)
        if not np.isfinite(ref_val):
            ref_mdot = ref_vars.get(f"massFlow{cav}", np.nan)
            ref_dspec = ref_vars.get(f"deltaSpecEntropy {cav}", np.nan)
            if np.isfinite(ref_mdot) and np.isfinite(ref_dspec):
                ref_val = float(ref_mdot * ref_dspec)

        for j, sname in enumerate(series_names):
            if sname == "Reference":
                val = float(ref_val) if np.isfinite(ref_val) else np.nan
                mode = "deltaEntropy_ref" if np.isfinite(ref_val) else "missing"
            elif sname in case_maps:
                val, mode = compute_cavity_entropy_with_fallback(case_maps[sname], cav)
            else:
                val, mode = np.nan, "missing_folder"

            offset = (j - (n_bars - 1) / 2.0) * bar_width
            if np.isfinite(val):
                ax.bar(
                    group_centers[g_idx] + offset,
                    val,
                    width=bar_width * 0.90,
                    color=series_colors[sname],
                    edgecolor="none",
                )
                all_plotted_vals.append(val)

            records.append(
                {
                    "Cavity": CAVITY_LABELS[cav],
                    "Series": sname,
                    "Unit": UNIT_LABEL,
                    "Entropy_Change_Rate": val,
                    "Source_Method": mode,
                }
            )

    legend_handles = [
        plt.Rectangle(
            (0, 0), 1, 1, facecolor=series_colors[sname], edgecolor="none", label=sname
        )
        for sname in series_names
    ]

    if all_plotted_vals:
        y_min, y_max = float(np.min(all_plotted_vals)), float(np.max(all_plotted_vals))
        pad = max((y_max - y_min) * 0.15, 0.1)
        ax.set_ylim(max(0.0, y_min - pad), y_max + pad)

    ax.set_xticks(group_centers)
    ax.set_xticklabels([CAVITY_LABELS[c] for c in CAVITIES])
    ax.set_ylabel(f"Entropy Change Rate [{UNIT_LABEL}]")
    ax.set_title("Cavity Entropy Change Rate Across All Cases")
    ax.legend(
        handles=legend_handles,
        loc="best",
        frameon=True,
        ncol=2,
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
        plot_all_7_cases_plus_reference(
            cases_parent=parent_folder,
            ref_dir=DEFAULT_REF_DIR,
            out_dir=DEFAULT_OUT_DIR / parent_folder.name,
            show_plots=True,
        )