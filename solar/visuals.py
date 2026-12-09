"""Newsroom-grade data graphics (NYT Upshot / Economist style) for PDF, SVG, and PNG exports."""
from pathlib import Path
from fractions import Fraction as Q
from calendar import month_abbr
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

# Pure white newsroom palette (zero AI cream/rust clichés)
PAPER = "#FFFFFF"
INK = "#111827"
NAVY = "#0B4F6C"
MUTED = "#4B5563"
RUST = "#C8102E"      # Crisp editorial crimson (kept as RUST for downstream compatibility)
GRID = "#E5E7EB"
HAIR = "#D1D5DB"
SHADE = "#F3F4F6"
GAP_BG = "#FCE8EC"
BANK = "#94A3B8"

SERIF = "Segoe UI"
SANS = "Segoe UI"
NUM = "Segoe UI"
SOURCE = "Source: Meralco 2025 published rate schedules & NASA POWER hourly irradiance (14.60°N, 120.98°E)."
IDENTITY = "github.com/Matt-xyl/benta-ba-ang-solar"


def style(paper=PAPER):
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Arial", "Helvetica"],
        "font.size": 9.5,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": HAIR,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.facecolor": paper,
        "figure.facecolor": paper,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "axes.axisbelow": True,
        "axes.unicode_minus": True,
        "figure.dpi": 200,
        "pdf.fonttype": 42,
        "pdf.use14corefonts": False,
        "svg.fonttype": "path",
        "svg.hashsalt": "benta-solar-newsroom-r03",
    })


def rule(f, x, y, to, fg=HAIR, lw=0.75):
    f.add_artist(Line2D([x, to], [y, y], transform=f.transFigure, color=fg, linewidth=lw, solid_capstyle="butt"))


def top_tag(f, x=0.075, y=0.965, to=0.925):
    """Crisp Economist/NYT editorial header accent: thin full hairline + short crimson bar."""
    rule(f, x, y, to, fg=INK, lw=0.9)
    f.add_artist(Rectangle((x, y - 0.011), 0.055, 0.011, transform=f.transFigure, facecolor=RUST, edgecolor="none"))


def tx(f, x, y, s, *, size=10, color=INK, font=SANS, weight="normal", align="left", **opts):
    return f.text(
        x, y, s, fontfamily=font, fontsize=size, color=color, fontweight=weight,
        ha=align, va="top", linespacing=1.32, **opts
    )


def amount(v):
    return f"\u20b1{float(v):,.2f}"


def scale(x, _):
    return f"\u20b1{x:,.0f}"


def axes(f, box):
    a = f.add_axes(box)
    a.tick_params(axis="both", length=0, pad=7, labelsize=9.0)
    return a


def range_chart(f, box, rows, *, portrait=False):
    a = axes(f, box)
    a.set_xlim(1000, 5350)
    a.set_ylim(11.7, -0.8)
    a.set_xticks([1000, 2000, 3000, 4000, 5000])
    a.xaxis.set_major_formatter(FuncFormatter(scale))
    a.set_yticks(range(12), [*month_abbr[1:]])
    a.set_xlabel("Modeled monthly cash bill reduction (PHP)", fontsize=9.5, labelpad=10, color=INK, fontweight="semibold")
    a.xaxis.grid(color=GRID, lw=0.8)
    a.axhspan(2.55, 3.45, color=GAP_BG, alpha=0.65, zorder=0)

    for i, row in enumerate(rows):
        low, high = (float(row[k]) for k in ("minimum_saving_PHP", "maximum_saving_PHP"))
        flat = float(row["flat_hourly_net_PHP"])
        c = RUST if i == 3 else NAVY
        a.hlines(i, low, high, color=c, lw=2.4 if i == 3 else 1.7, zorder=2)
        a.plot([low, high], [i, i], "o", ms=5.8 if i == 3 else 4.8, color=c, mfc=c, mew=0.8, zorder=3)
        a.plot(flat, i, "D", color=INK if i == 3 else "#1F2937", mfc=PAPER, mew=1.4, ms=5.0, zorder=4)

    a.get_yticklabels()[3].set_color(RUST)
    a.get_yticklabels()[3].set_weight("bold")
    if not portrait:
        r = rows[3]
        a.annotate(
            f"April: {amount(r['minimum_saving_PHP'])} – {amount(r['maximum_saving_PHP'])}",
            (float(r["maximum_saving_PHP"]), 3),
            xytext=(8, 0),
            textcoords="offset points",
            color=RUST,
            fontsize=8.6,
            fontweight="bold",
            ha="left",
            va="center",
        )
    return a


def april_values():
    from .tariff import load_tariffs
    from .model import Curve
    c = Curve(load_tariffs()["2025-04"], subsidy_kwh=450)
    l, g, s = Q(450), Q("326.472992"), Q(50)

    def sav(x):
        return c.bill(l) - c.bill(l - x) + c.v * (g - x)

    m, b = c.line(Q(401))
    lim = c.bill(l) - (m * 400 + b) + c.v * (g - s)
    return sav, lim, sav(s)


def cliff_chart(f, box):
    a = axes(f, box)
    sav, before, after = april_values()
    a.set_xlim(35, 65)
    a.set_ylim(2730, 3270)
    a.set_xticks([35, 40, 45, 50, 55, 60, 65])
    a.set_yticks([2800, 2900, 3000, 3100, 3200])
    a.yaxis.set_major_formatter(FuncFormatter(scale))
    a.yaxis.grid(lw=0.8, color=GRID)
    a.spines["bottom"].set_visible(True)
    a.spines["bottom"].set_color(INK)
    a.spines["bottom"].set_linewidth(0.9)

    a.axhspan(float(before), float(after), color=GAP_BG, alpha=0.85, zorder=0)

    xs1 = [Q(35) + Q(i, 2) for i in range(30)]
    a.plot([*map(float, xs1), 50], [*[float(sav(x)) for x in xs1], float(before)], color=NAVY, lw=2.6, zorder=3)
    xs2 = [Q(50) + Q(i, 2) for i in range(31)]
    a.plot(list(map(float, xs2)), [float(sav(x)) for x in xs2], color=NAVY, lw=2.6, zorder=3)

    a.plot(50, float(before), "o", color=NAVY, mfc=PAPER, ms=7.8, mew=2.0, zorder=5)
    a.plot(50, float(after), "o", color=NAVY, ms=7.2, zorder=5)

    a.axhline(3000, color=RUST, lw=1.4, ls=(0, (5, 3)), zorder=2)
    a.axvline(50, color="#9CA3AF", lw=1.0, ls=(0, (3, 3)), zorder=1)

    a.annotate(
        "\u20b13,000  —  unattainable gap",
        (35.6, 3000),
        xytext=(0, 7),
        textcoords="offset points",
        fontsize=9.2,
        fontweight="bold",
        color=RUST,
    )
    a.annotate(
        f"{amount(before)}  (open limit, not attained)",
        (50, float(before)),
        xytext=(10, -2),
        textcoords="offset points",
        fontsize=8.8,
        color=INK,
        va="center",
    )
    a.annotate(
        f"{amount(after)}  attained",
        (50, float(after)),
        xytext=(-10, 7),
        textcoords="offset points",
        fontsize=8.8,
        fontweight="bold",
        ha="right",
        color=INK,
    )
    a.annotate(
        "400 kWh grid imports\n(450 kWh bill \u2212 50 kWh solar)\nAll-units distribution cliff",
        (50, 3245),
        xytext=(10, 0),
        textcoords="offset points",
        fontsize=8.5,
        color=MUTED,
        va="top",
        linespacing=1.3,
    )
    a.set_xlabel("Solar electricity used on site in April (kWh)", fontsize=9.5, labelpad=10, color=INK, fontweight="semibold")
    return a


def bank_chart(f, box, z):
    records = z["annual"]["carryover_stress_4kw_80_650"]["minimum"]["ledger_exact_PHP"]
    cash = [float(Q(r["cash_due"])) for r in records]
    credit = [float(Q(r["closing"])) for r in records]
    a = axes(f, box)
    a.set_xlim(-0.65, 11.65)
    a.set_ylim(-4400, 5100)
    a.set_xticks(range(12), month_abbr[1:])
    a.set_yticks([-4000, -2000, 0, 2000, 4000])
    a.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"\u20b1{abs(x):,.0f}"))
    a.yaxis.grid(color=GRID, lw=0.8)

    a.bar(range(12), cash, width=0.56, color=NAVY, edgecolor="none", zorder=2)
    a.bar(range(12), [-v for v in credit], width=0.56, color=BANK, edgecolor="none", zorder=2)
    a.axhline(0, color=INK, lw=1.1, zorder=3)

    a.text(0.01, 0.96, "Cash paid to utility (above zero)", fontsize=9.0, fontweight="bold", color=NAVY, va="top", transform=a.transAxes)
    a.text(0.01, 0.04, "Unused export credit carried forward (below zero)", fontsize=9.0, fontweight="bold", color="#475569", va="bottom", transform=a.transAxes)
    return a


def plate(title, sub):
    f = plt.figure(figsize=(11.5, 7.2))
    f.patch.set_facecolor(PAPER)
    top_tag(f, 0.075, 0.955, 0.925)
    tx(f, 0.075, 0.922, title, size=22, font=SANS, weight="bold", color=INK)
    tx(f, 0.075, 0.855, sub, size=10.5, color=MUTED)
    return f


def plate_note(f, line):
    rule(f, 0.075, 0.108, 0.925, fg=HAIR, lw=0.75)
    tx(f, 0.075, 0.088, line, size=8.4, color=MUTED)
    tx(f, 0.925, 0.088, IDENTITY, size=8.4, color=MUTED, align="right")


def save(f, out, n, pdf=None):
    if pdf is not None:
        pdf.savefig(f)
    for s in ("png", "svg"):
        f.savefig(
            Path(out) / (n + "." + s),
            dpi=220,
            facecolor=PAPER,
            metadata={"Creator": "Benta ba ang Solar?", "Date": "2026-12-10"},
        )
    plt.close(f)


def draw(out, rows, z, pdf=None):
    style()

    f = plate(
        "What a 450 kWh monthly bill leaves unknown across 2025",
        "Manila · 2 kWp solar · 4 kW max load · Solid dots mark attainable extremes; diamonds mark flat hourly netting",
    )
    range_chart(f, [0.105, 0.215, 0.725, 0.565], rows)
    plate_note(f, SOURCE)
    save(f, out, "figure-01-savings-envelope", pdf)

    f = plate(
        "Why \u20b13,000 in monthly savings is impossible on a 450 kWh bill",
        "April 2025 Meralco residential tariff · Dropping grid imports to 400 kWh shifts every imported kWh to a lower tier",
    )
    cliff_chart(f, [0.115, 0.225, 0.805, 0.555])
    plate_note(f, SOURCE)
    save(f, out, "figure-02-tariff-cliff", pdf)

    f = plate(
        "Exported solar credits carry forward, but they are not cash",
        "Stress test: 80 / 650 kWh alternating monthly demand · 4 kWp array · Least-saving feasible load path",
    )
    bank_chart(f, [0.115, 0.195, 0.805, 0.585], z)
    plate_note(f, SOURCE)
    save(f, out, "figure-03-credit-bank", pdf)
