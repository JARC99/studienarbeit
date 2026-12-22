import os
from pathlib import Path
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
        "axes.labelsize": 10.5,
        "xtick.labelsize": 10.0,
        "ytick.labelsize": 9.5,
        "legend.fontsize": 9.0,
        "axes.facecolor": "white",
        "axes.edgecolor": "#222222",
        "axes.linewidth": 1.05,
        "axes.grid": True,
        "grid.color": "#999999",
        "grid.linestyle": ":",
        "grid.linewidth": 0.65,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.major.size": 4.2,
        "ytick.major.size": 4.2,
        "xtick.major.width": 0.85,
        "ytick.major.width": 0.85,
        "ytick.minor.visible": True,
        "ytick.minor.size": 2.3,
    }
)

DEFAULT_SAVE_DIR = (
    Path(
        r"C:\Users\PEY-YTF\Desktop\Studienarbeit\studienarbeit\Latex_Thesis_2026_revLW\graphics"
    )
    if os.name == "nt"
    else Path("/home/jarc/Desktop/studienarbeit/Latex_Thesis_2026_revLW/graphics")
)

# Positional palette matching the entropy / mass-flow / blade-loading plots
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


def style_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def style_legend(fig: plt.Figure, handles, labels, ncol: int, bbox_y: float = 0.995) -> None:
    if not handles:
        return
    leg = fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=ncol,
        frameon=True,
        facecolor="white",
        edgecolor="#888888",
        framealpha=0.95,
        handlelength=2.0,
        handletextpad=0.45,
        columnspacing=1.1,
        borderpad=0.35,
        bbox_to_anchor=(0.54, bbox_y),
    )
    leg.get_frame().set_linewidth(0.75)


if __name__ == "__main__":
    meshconv_dir = Path(r"..\cluster_batches\Mesh_Convergence")

    subfolder_list = sorted(
        item.name for item in meshconv_dir.iterdir() if item.is_dir()
    )
    eta_s_f_list: list[float] = []
    mesh_bsize_list: list[float] = []
    curve_labels: list[str] = []

    fig, ax = plt.subplots(figsize=(5, 4))
    style_axes(ax)

    monitor_handles = []
    for idx, subfolder in enumerate(subfolder_list[1:]):
        csv_path = meshconv_dir / subfolder / f"{subfolder}_eta_s.csv"
        df = pd.read_csv(csv_path, skiprows=4)

        t_step_series = df["Accumulated Timestep"]
        eta_s_series = df["Total To Total Device Efficiency (Isentropic Expansion (%))"]

        color = PALETTE_HEX[idx % len(PALETTE_HEX)]
        linestyle = LINE_STYLES[idx % len(LINE_STYLES)]
        marker = PALETTE_MARKERS[idx % len(PALETTE_MARKERS)]

        mesh_bsize = (
            float(subfolder.split("S")[-1])
            * 10.0
            / (10.0 ** len(subfolder.split("S")[-1]))
        )
        label_str = f"{mesh_bsize:.2f}"

        (line,) = ax.plot(
            t_step_series,
            eta_s_series,
            color=color,
            linestyle=linestyle,
            marker=marker,
            markevery=max(len(t_step_series) // 12, 1),
            markersize=6.2,
            markerfacecolor=color,
            markeredgecolor="#1A1A1A",
            markeredgewidth=0.65,
            linewidth=1.2,
            alpha=0.95,
            label=label_str,
            zorder=3,
        )
        monitor_handles.append(line)
        curve_labels.append(label_str)

        mesh_bsize_list.append(mesh_bsize)
        eta_s_f_list.append(float(eta_s_series.iloc[-1]))

    mesh_bsize_array = np.array(mesh_bsize_list, dtype=float)
    eta_s_f_array = np.array(eta_s_f_list, dtype=float)

    ax.set_xlabel("Timestep", labelpad=3)
    ax.set_ylabel(r"$\eta_{s,tt}$ [%]")
    ax.set_xlim(left=0.0)
    ax.set_ylim(bottom=0.0)

    fig.subplots_adjust(left=0.105, right=0.988, top=0.84, bottom=0.12)
    style_legend(
        fig,
        monitor_handles,
        curve_labels,
        ncol=min(len(curve_labels), 4),
        bbox_y=0.995,
    )

    tol_val = 0.1  # %
    fig1, ax1 = plt.subplots(figsize=(5, 4))
    style_axes(ax1)

    err_container = ax1.errorbar(
        mesh_bsize_array,
        eta_s_f_array,
        yerr=eta_s_f_array * tol_val / 100.0,
        fmt="o",
        color="#1A1A1A",
        markerfacecolor=PALETTE_HEX[0],
        markeredgecolor="#1A1A1A",
        markeredgewidth=0.7,
        markersize=7.0,
        ecolor="#666666",
        elinewidth=1.3,
        capsize=4.0,
        capthick=1.1,
        label=rf"$\pm {tol_val}\ \%$",
        zorder=4,
    )

    ax1.set_xlabel("Mesh Body Sizing [mm]", labelpad=3)
    ax1.set_ylabel(r"$\eta_{s,tt}$ [%]")
    ax1.set_xticks(mesh_bsize_list)
    ax1.set_xticklabels([f"{val:.2f}" for val in mesh_bsize_list])

    fig1.subplots_adjust(left=0.105, right=0.988, top=0.88, bottom=0.12)
    leg1 = ax1.legend(
        loc="lower right",
        frameon=True,
        facecolor="white",
        edgecolor="#888888",
        framealpha=0.95,
    )
    leg1.get_frame().set_linewidth(0.75)

    DEFAULT_SAVE_DIR.mkdir(parents=True, exist_ok=True)
    monitor_out = DEFAULT_SAVE_DIR / "monitor_plot.pdf"
    conv_out = DEFAULT_SAVE_DIR / "mesh_convergence.pdf"

    fig.savefig(
        monitor_out, format="pdf", dpi=600, bbox_inches="tight", pad_inches=0.03
    )
    fig1.savefig(
        conv_out, format="pdf", dpi=600, bbox_inches="tight", pad_inches=0.03
    )
    print(f"Saved PDFs to: {monitor_out.resolve()} and {conv_out.resolve()}")

    plt.show()