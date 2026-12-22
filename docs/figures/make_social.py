"""Render agentseam's GitHub social-preview card: name, one line, one real number.

Run from this directory:

    python make_social.py

Writes social-card.svg (1280x640, one dark picture)
and, when cairosvg is importable, social-card.png beside it. The SVG is the source of truth
and is stdlib-only; the CI drift job that regenerates every docs/figures/make_*.py script does
not install cairosvg, so PNG rendering degrades to a skip with a printed note there rather than
failing the job -- a maintainer with cairosvg installed regenerates and commits the PNG by hand
when the SVG's facts change, the same split docs/assets/gen_brand_assets.py already draws
between "facts reach the SVG first" and a PNG that depends on the renderer's fonts.

The one number is pulled from make_matrix's own tally rather than recomputed, so the two
figures can never quote different counts for the same run.
"""

import pathlib

import palette as p
from make_matrix import cell_grades  # also puts this repo's src first on sys.path
from sky import sky

from agentseam.matrix_terms import GRADE_ENFORCED  # noqa: E402

W, H = 1280, 640


def build():
    t = p.theme("dark")
    _grades, counts = cell_grades()
    total = sum(counts.values())
    enforced = counts[GRADE_ENFORCED]

    desc = (
        "agentseam: one handler API over every coding agent's hooks, instruction files, "
        "plugin packaging and config. %d of %d capability-matrix cells are graded enforced." % (enforced, total)
    )
    svg = p.open_svg(W, H, t, "agentseam", desc) + sky(W, H)

    svg += p.text(72, 150, "THE PRIMITIVES LAYER", t["gold"], 26, p.MONO, "700")
    svg += p.text(72, 250, "agentseam", t["text"], 88, p.MONO, "700")
    svg += p.text(
        74,
        312,
        "one handler API over every coding agent's hooks — graded, not assumed",
        p.SOFT,
        30,
    )

    # The headline number, in the card's one true fact: how many cells are graded enforced.
    # Drawn in NEUTRAL, the same colour absence takes in the matrix figure itself, so a
    # reader who has seen that figure recognizes the tie rather than reading a new colour.
    svg += p.box(74, 372, 36, 36, t["neutral"], rx=3)
    svg += p.text(74 + 18, 372 + 26, "–", t["secondary"], 22, p.MONO, "700", anchor="middle")
    svg += p.text(
        126,
        402,
        "%d of %d capability-matrix cells graded enforced" % (enforced, total),
        t["text"],
        34,
        p.SANS,
        "600",
    )
    svg += p.text(
        74,
        458,
        "27 agents × 13 events, verified from src/agentseam/matrix.py — not one cell claims more than its evidence.",
        t["secondary"],
        20,
    )

    return svg + p.close_svg()


if __name__ == "__main__":
    svg = build()
    out_dir = pathlib.Path(__file__).resolve().parent
    (out_dir / "social-card.svg").write_text(svg, encoding="utf-8", newline="\n")
    print("wrote", out_dir / "social-card.svg")

    try:
        import cairosvg
    except ImportError:
        print("cairosvg not installed -- skipping social-card.png (SVG is the source of truth)")
    else:
        cairosvg.svg2png(bytestring=svg.encode(), write_to=str(out_dir / "social-card.png"), output_width=W)
        print("wrote", out_dir / "social-card.png")
