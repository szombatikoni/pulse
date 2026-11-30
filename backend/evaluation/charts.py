"""A kiértékelés ábrái (PNG, matplotlib): visszafogott, egy tengely, halk rács,
magyar feliratok, minden ábra alján a kötelező figyelmeztetéssel."""

import textwrap
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

DISCLAIMER = (
    "Demonstrációs rendszer, kizárólag mesterséges adat; nem orvostechnikai eszköz, "
    "nem klinikai validálás."
)

# A felületterv státuszszínei (docs/design/felulet_2026-10-30).
STATUS_COLORS = {
    "severe": "#cf2c55",
    "attention": "#b88300",
    "no_data": "#7a736b",
    "handled": "#3d74c2",
    "ok": "#2e8540",
    "jelzes": "#b88300",
    # Az alapvonal „nincs jelzés” állapota semleges: nem állítja, hogy a beteg rendben van.
    "nincs_jelzes": "#e2ded8",
}
STATUS_LABELS = {
    "severe": "Súlyos",
    "attention": "Figyelem",
    "no_data": "Adathiány",
    "handled": "Kezelve",
    "ok": "Rendben",
    "jelzes": "Jelzés (alapvonal)",
    "nincs_jelzes": "Nincs jelzés (alapvonal)",
}
# Kategória-színek rögzített sorrendben (a dataviz referencia-palettája).
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e2dd"


def _style(ax: Any) -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(INK_2)
    ax.tick_params(colors=INK_2, labelsize=9)


def _save(fig: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.text(0.01, 0.01, DISCLAIMER, fontsize=7, color=INK_2, ha="left", va="bottom")
    # A metaadat (dátum, szoftververzió) kimarad, így az ismételt futás ugyanazt a fájlt adja.
    fig.savefig(path, dpi=150, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def _strip(ax: Any, y: float, statuses: list[str]) -> None:
    for i, status in enumerate(statuses):
        ax.barh(
            y,
            0.92,
            left=i + 1 - 0.46,
            height=0.6,
            color=STATUS_COLORS[status],
            edgecolor="white",
            linewidth=0,
        )


def _timeline_rows(result: dict[str, Any]) -> tuple[list[str], list[str]]:
    base = [s["statusz"] for s in result["alapvonal"]["statusz_naponta"]]
    engine = [s["statusz"] for s in result["szabalymotor"]["statusz_naponta"]]
    return base, engine


def _day_axis(ax: Any) -> None:
    ax.set_xlim(0.4, 30.6)
    ax.set_xticks([1, 5, 10, 15, 20, 25, 30])
    ax.set_xlabel("nap (2026. szeptember, státusz 23:00-kor)", fontsize=9, color=INK_2)


def _onset_day(result: dict[str, Any]) -> float | None:
    from datetime import datetime

    onset = result["kezdopont"]
    if onset is None:
        return None
    at = datetime.fromisoformat(onset)
    return at.day + at.hour / 24 - 0.5


def _legend(fig: Any, keys: list[str], y: float) -> None:
    # Az alapvonal jelzése a Figyelem színét kapja: egy jelmagyarázat-elem.
    merged = {"jelzes": "attention"}
    keys = list(dict.fromkeys(merged.get(k, k) for k in keys))
    labels = {**STATUS_LABELS, "attention": "Figyelem; alapvonal: jelzés"}
    order = list(STATUS_COLORS)
    keys.sort(key=order.index)
    handles = [Patch(color=STATUS_COLORS[k], label=labels[k]) for k in keys]
    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=len(handles),
        fontsize=8,
        frameon=False,
        bbox_to_anchor=(0.5, y),
    )


def timeline_chart(result: dict[str, Any], path: Path) -> None:
    base, engine = _timeline_rows(result)
    fig, ax = plt.subplots(figsize=(9, 2.6))
    fig.subplots_adjust(left=0.14, right=0.98, top=0.82, bottom=0.42)
    _strip(ax, 1, engine)
    _strip(ax, 0, base)
    ax.set_yticks([1, 0], ["Szabálymotor", "Alapvonal"], fontsize=9)
    ax.set_ylim(-0.6, 1.6)
    _day_axis(ax)
    _style(ax)
    ax.spines["left"].set_visible(False)
    onset = _onset_day(result)
    if onset is not None:
        ax.axvline(onset, color=INK, linestyle="--", linewidth=1)
        ax.text(onset, 1.45, " kezdőpont", fontsize=8, color=INK, va="center")
    ax.set_title(
        f"{result['forgatokonyv']}. {result['nev']}: státusz naponta",
        fontsize=11,
        color=INK,
        loc="left",
    )
    used = [k for k in STATUS_COLORS if k in set(base) | set(engine)]
    _legend(fig, used, 0.07)
    _save(fig, path)


def all_timelines_chart(results: list[dict[str, Any]], path: Path) -> None:
    fig, axes = plt.subplots(len(results), 1, figsize=(9, 1.25 * len(results) + 1.2), sharex=True)
    fig.subplots_adjust(left=0.14, right=0.98, top=0.95, bottom=0.14, hspace=0.75)
    used: set[str] = set()
    for ax, result in zip(axes, results, strict=True):
        base, engine = _timeline_rows(result)
        used |= set(base) | set(engine)
        _strip(ax, 1, engine)
        _strip(ax, 0, base)
        ax.set_yticks([1, 0], ["Motor", "Alapvonal"], fontsize=8)
        ax.set_ylim(-0.5, 1.5)
        _style(ax)
        ax.spines["left"].set_visible(False)
        onset = _onset_day(result)
        if onset is not None:
            ax.axvline(onset, color=INK, linestyle="--", linewidth=1)
            ax.text(onset, 1.55, " kezdőpont", fontsize=7, color=INK, va="bottom")
        ax.set_title(f"{result['forgatokonyv']}. {result['nev']}", fontsize=9, loc="left")
    _day_axis(axes[-1])
    _legend(fig, [k for k in STATUS_COLORS if k in used], 0.035)
    _save(fig, path)


def signals_chart(results: list[dict[str, Any]], path: Path) -> None:
    series = [
        ("Alapvonal: jelzés", [r["alapvonal"]["jelzesek_szama"] for r in results]),
        ("Szabálymotor: riasztás", [r["szabalymotor"]["riasztasok_szama"] for r in results]),
        (
            "Szabálymotor: ismételt aktiválódás",
            [r["szabalymotor"]["ismetelt_aktivalodasok_szama"] for r in results],
        ),
    ]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    fig.subplots_adjust(left=0.08, right=0.98, top=0.86, bottom=0.3)
    width = 0.26
    for s, (label, values) in enumerate(series):
        xs = [i + (s - 1) * width for i in range(len(results))]
        ax.bar(xs, values, width=width - 0.03, color=SERIES[s], label=label, zorder=2)
        for x, v in zip(xs, values, strict=True):
            ax.text(x, v + 0.2, str(v), ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(
        range(len(results)),
        [textwrap.fill(f"{r['forgatokonyv']}. {r['nev']}", 20) for r in results],
        fontsize=8,
    )
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylabel("darab (30 nap)", fontsize=9, color=INK_2)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    _style(ax)
    ax.set_title("Jelzések forgatókönyvenként", fontsize=11, color=INK, loc="left")
    ax.legend(fontsize=8, frameon=False, loc="upper left", ncol=3, bbox_to_anchor=(0, 1.0))
    ax.set_ylim(0, max(max(v) for _, v in series) * 1.25 + 1)
    _save(fig, path)


def scenario_charts(results: list[dict[str, Any]], folder: Path) -> None:
    for result in results:
        timeline_chart(result, folder / f"statusz_{result['forgatokonyv']}_{result['kulcs']}.png")
    all_timelines_chart(results, folder / "statusz_osszes.png")
    signals_chart(results, folder / "jelzesek_forgatokonyvenkent.png")


def line_chart(
    path: Path,
    title: str,
    xlabel: str,
    ylabel: str,
    xs: list[int],
    lines: list[tuple[str, list[float | None]]],
    log_y: bool = False,
    log_x: bool = True,
) -> None:
    """Teljesítmény-ábra: egy tengely, alapból logaritmikus x (nagyságrendi lépcsők)."""
    fig, ax = plt.subplots(figsize=(8, 4.6))
    fig.subplots_adjust(left=0.1, right=0.72, top=0.9, bottom=0.17)
    for i, (label, ys) in enumerate(lines):
        points = [(x, y) for x, y in zip(xs, ys, strict=True) if y is not None]
        if not points:
            continue
        px, py = zip(*points, strict=True)
        ax.plot(
            px,
            py,
            color=SERIES[i % len(SERIES)],
            linewidth=2,
            marker="o",
            markersize=5,
            label=label,
        )
        ax.annotate(
            label,
            (px[-1], py[-1]),
            xytext=(6, 0),
            textcoords="offset points",
            fontsize=8,
            color=INK,
            va="center",
            annotation_clip=False,
        )
    if log_x:
        ax.set_xscale("log")
    if log_y:
        ax.set_yscale("log")
    else:
        ax.set_ylim(bottom=0)
    if log_x:
        ax.set_xticks(xs, [f"{x:,}".replace(",", " ") for x in xs])
        ax.minorticks_off()
    else:
        ax.set_xlim(left=0)
    ax.set_xlabel(xlabel, fontsize=9, color=INK_2)
    ax.set_ylabel(ylabel, fontsize=9, color=INK_2)
    ax.grid(color=GRID, linewidth=0.8)
    _style(ax)
    ax.set_title(title, fontsize=11, color=INK, loc="left")
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    _save(fig, path)
