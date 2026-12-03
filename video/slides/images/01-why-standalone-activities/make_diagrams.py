#!/usr/bin/env python3
"""Draws the diagram frames for slides/01-why-standalone-activities.md.

Run from the repo root:

    python3 slides/images/01-why-standalone-activities/make_diagrams.py

Every frame is 3840 x 2160, uses Temporal's palette (see "Drawing diagrams" in
slides/README.md), and follows the style of slides/images/examples/: shapes
filled with a top-to-bottom gradient of a palette color, edged with a lighter
line just inside, and given a soft glow in the same color.

Frames in one morph sequence share their layer names. A layer that isn't in a
frame yet is drawn at opacity 0.01, so the svg-morph plugin has something to
match and fade. The screenshot frames place the Web UI screenshots in this
folder and draw callouts over them; their image paths are relative to
slides/index.html, because the plugin inlines each SVG into the page.
"""

from pathlib import Path

OUT = Path(__file__).parent
W, H = 3840, 2160
HIDDEN = 0.01
FONT = "Inter, 'Source Sans Pro', system-ui, sans-serif"
MONO = "'Fira Code', Menlo, Consolas, monospace"
FG = "#fbfbfa"
SOFT = "#aebed9"     # secondary text, a lighter step of neutral
LINE = "#8a9bbb"     # arrows and connectors, a lighter step of neutral

# Temporal's palette: (quiet, mid, loud) for each role.
PAL = {
    "brand": ("#1c0db2", "#6169ed", "#444ce7"),
    "info": ("#113264", "#0d74ce", "#0090ff"),
    "accent": ("#402060", "#8145b5", "#8e4ec6"),
    "success": ("#193b2d", "#218358", "#30a46c"),
    "danger": ("#641723", "#ce2c31", "#e5484d"),
    "warning": ("#663300", "#ab6900", "#ffa800"),
    "pink": ("#6d003b", "#c4347c", "#ff46a2"),
    "neutral": ("#243349", "#667ca1", "#465a78"),
}
STICKY = "#ffc34d"        # a lighter step of warning
STICKY_TEXT = "#663300"   # warning quiet
CALLOUT = PAL["pink"][2]


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def defs():
    parts = []
    for role, (quiet, mid, loud) in PAL.items():
        parts.append(
            f'<linearGradient id="g-{role}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{mid}"/><stop offset="1" stop-color="{quiet}"/></linearGradient>'
        )
        parts.append(
            f'<filter id="glow-{role}" x="-40%" y="-40%" width="180%" height="180%" color-interpolation-filters="sRGB">'
            f'<feGaussianBlur in="SourceAlpha" stdDeviation="26" result="blur"/>'
            f'<feFlood flood-color="{loud}" flood-opacity="0.55"/>'
            f'<feComposite in2="blur" operator="in" result="glow"/>'
            f'<feMerge><feMergeNode in="glow"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        )
    parts.append(
        '<filter id="glow-callout" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB">'
        '<feGaussianBlur in="SourceAlpha" stdDeviation="14" result="blur"/>'
        f'<feFlood flood-color="{CALLOUT}" flood-opacity="0.8"/>'
        '<feComposite in2="blur" operator="in" result="glow"/>'
        '<feMerge><feMergeNode in="glow"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    )
    parts.append(
        '<filter id="shadow" x="-20%" y="-20%" width="140%" height="160%" color-interpolation-filters="sRGB">'
        '<feDropShadow dx="0" dy="18" stdDeviation="18" flood-color="#000" flood-opacity="0.45"/></filter>'
    )
    parts.append(
        f'<marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
        f'<path d="M0 0 L10 5 L0 10 Z" fill="{LINE}"/></marker>'
    )
    return "<defs>" + "".join(parts) + "</defs>"


def svg(root, body):
    return (
        f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg" '
        f'xmlns:xlink="http://www.w3.org/1999/xlink">{defs()}<g id="{root}">{body}</g></svg>\n'
    )


def text(name, x, y, content, size=64, fill=FG, weight=500, anchor="middle", opacity=1.0, font=FONT):
    ident = f' id="{name}"' if name else ""
    return (
        f'<text{ident} x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}" opacity="{opacity}">{esc(content)}</text>'
    )


def box(name, x, y, w, h, role, label, opacity=1.0, size=64, label2=None, show2=False, font=FONT, rx=40):
    """A glowing box. With label2, the box holds two labels in the same spot
    and shows one, so a frame can swap them with a fade."""
    quiet, mid, loud = PAL[role]
    cx, cy = x + w / 2, y + h / 2 + size * 0.35
    labels = text(f"{name}-label", cx, cy, label, size=size, opacity=HIDDEN if show2 else 1, font=font)
    if label2 is not None:
        labels += text(f"{name}-label2", cx, cy, label2, size=size, opacity=1 if show2 else HIDDEN, font=font)
    return (
        f'<g id="{name}" opacity="{opacity}">'
        f'<rect id="{name}-fill" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#g-{role})" filter="url(#glow-{role})"/>'
        f'<rect id="{name}-edge" x="{x + 4}" y="{y + 4}" width="{w - 8}" height="{h - 8}" rx="{rx - 4}" stroke="{loud}" stroke-width="6"/>'
        f'<rect id="{name}-shine" x="{x + 36}" y="{y + 14}" width="{w - 72}" height="8" rx="4" fill="white" opacity="0.22"/>'
        f"{labels}</g>"
    )


def sticky(name, x, y, lines, rotate, opacity=1.0, w=390, h=210):
    cx, cy = x + w / 2, y + h / 2
    first = cy - (len(lines) - 1) * 30 + 16
    words = "".join(
        text(None, cx, first + i * 60, line, size=46, fill=STICKY_TEXT, weight=600) for i, line in enumerate(lines)
    )
    return (
        f'<g id="{name}" opacity="{opacity}" transform="rotate({rotate} {cx} {cy})">'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{STICKY}" filter="url(#shadow)"/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="26" rx="10" fill="#e6a530" opacity="0.6"/>'
        f"{words}</g>"
    )


def arrow(name, x1, y1, x2, y2, opacity=1.0, dashed=False, head=True):
    dash = ' stroke-dasharray="26 20"' if dashed else ""
    marker = ' marker-end="url(#arrow)"' if head else ""
    return (
        f'<line id="{name}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="10" '
        f'stroke-linecap="round" opacity="{opacity}"{dash}{marker}/>'
    )


def show(flag):
    return 1.0 if flag else HIDDEN


# --- The sprawl: a background job grows into a pile of systems ---------------

# Columns and rows of the sprawl's grid.
C1, C2, C3, C4 = 550, 1450, 2350, 3250
BW = 500
TOP, MID, BOT = (470, 220), (900, 260), (1380, 220)

# Which row of Temporal each add-on box folds into. The boxes keep their
# labels, so the fold has nothing new to read.
ROWS = {"Queue": 0, "Retry": 1, "Scheduler": 2, "Status": 3, "DLQ": 4, "Dashboard": 5}
T_X, T_Y, T_W, T_H = 1050, 400, 1700, 1360
ROW_X, ROW_W, ROW_H, ROW_Y0, ROW_GAP = 1120, 1560, 150, 640, 30


def grid(col, row):
    y, h = row
    return col - BW / 2, y, BW, h


# The order the narration names the add-ons in, one per frame.
ADDED_ORDER = ["Retry", "Status", "Scheduler", "DLQ", "Dashboard"]
SPRAWL_FOLDED = len(ADDED_ORDER) + 2
SPRAWL_ACTIVITY = SPRAWL_FOLDED + 1
SPRAWL_DEFINED = SPRAWL_FOLDED + 2


def sprawl(stage):
    """stage 1 is the simple setup. Stages 2 to 6 each add one box, in the
    order the narration names them, with the question that added it. The last
    stage (SPRAWL_FOLDED) folds the pile into Temporal. The next two add
    definitions as the narration gives them: an Activity along the bottom
    (SPRAWL_ACTIVITY), then a Standalone Activity along the top (SPRAWL_DEFINED)."""
    collapsed = stage >= SPRAWL_FOLDED
    added = set(ADDED_ORDER) if collapsed else set(ADDED_ORDER[:stage - 1])
    parts = []

    # Titles
    parts.append(
        f'<text id="definition" x="{W / 2}" y="190" font-family="{FONT}" font-size="96" fill="{FG}" text-anchor="middle" '
        f'opacity="{show(stage == SPRAWL_DEFINED)}">'
        '<tspan font-weight="600">Standalone Activity:</tspan>'
        '<tspan font-weight="300"> an Activity started directly from your app</tspan></text>'
    )
    parts.append(
        f'<text id="activity-definition" x="{W / 2}" y="1920" font-family="{FONT}" font-size="84" fill="{FG}" '
        f'text-anchor="middle" opacity="{show(stage >= SPRAWL_ACTIVITY)}">'
        '<tspan font-weight="600">Activity:</tspan>'
        '<tspan font-weight="300"> a function that might fail, so Temporal retries it</tspan></text>'
    )
    parts.append(text("title-1", 300, 300, "Send an email… later", size=120, weight=300, anchor="start",
                      opacity=show(not collapsed)))

    # The counter, top right
    count = 3 + len(added)
    parts.append(text("count-label", 3200, 300, "Things we run:", size=64, fill=SOFT, weight=400, anchor="end",
                      opacity=show(not collapsed)))
    for n in range(3, 9):
        parts.append(text(f"count-{n}", 3260, 304, str(n), size=110, weight=600, anchor="start",
                          opacity=show(not collapsed and count == n)))

    # Temporal, behind everything that folds into it
    parts.append(
        f'<g id="Temporal" opacity="{show(collapsed)}">'
        f'<rect x="{T_X}" y="{T_Y}" width="{T_W}" height="{T_H}" rx="56" fill="#16161f" stroke="{PAL["brand"][2]}" '
        f'stroke-width="8" filter="url(#glow-brand)"/>'
        + text(None, T_X + 70, T_Y + 120, "Temporal", size=76, weight=600, anchor="start")
        + text(None, T_X + T_W - 70, T_Y + 118, "reset-email-u_1046", size=52, fill=SOFT, weight=400, anchor="end",
               font=MONO)
        + "</g>"
    )

    # Connectors from the add-ons to the core
    connectors = {
        "c-retry": ("Retry", (C3, BOT[0]), (C3, MID[0] + MID[1])),
        "c-scheduler": ("Scheduler", (C2, TOP[0] + TOP[1]), (C2, MID[0])),
        "c-dlq": ("DLQ", (C2, MID[0] + MID[1]), (C2, BOT[0])),
        "c-status": ("Status", (C3, MID[0]), (C3, TOP[0] + TOP[1])),
        "c-dashboard": ("Dashboard", (C1, TOP[0] + TOP[1]), (C1, MID[0])),
    }
    for name, (addon, (x1, y1), (x2, y2)) in connectors.items():
        opacity = show(addon in added and not collapsed)
        parts.append(arrow(name, x1, y1, x2, y2, opacity=opacity, dashed=True, head=False))

    # The core path
    my = MID[0] + MID[1] / 2
    if collapsed:
        parts.append(arrow("a-app-queue", C1 + BW / 2 + 10, my, T_X - 20, my))
        parts.append(arrow("a-queue-worker", T_X + T_W + 20, my, 2930, my))
        parts.append(arrow("a-worker-partner", 3450, my, 3500, my, opacity=HIDDEN))
    else:
        parts.append(arrow("a-app-queue", C1 + BW / 2 + 20, my, C2 - BW / 2 - 30, my))
        parts.append(arrow("a-queue-worker", C2 + BW / 2 + 20, my, C3 - BW / 2 - 30, my))
        parts.append(arrow("a-worker-partner", C3 + BW / 2 + 20, my, C4 - BW / 2 - 30, my))

    parts.append(box("App", *grid(C1, MID), "brand", "Your app"))
    if collapsed:
        parts.append(box("Worker", 2950, MID[0], BW, MID[1], "accent", "Worker"))
        parts.append(box("Partner", 3600, MID[0], BW, MID[1], "neutral", "Email provider", size=50, opacity=HIDDEN))
    else:
        parts.append(box("Worker", *grid(C3, MID), "accent", "Worker"))
        parts.append(box("Partner", *grid(C4, MID), "neutral", "Email provider", size=50))

    # The add-ons, and the queue, which all fold into Temporal
    addons = {
        "Queue": (grid(C2, MID), "info", "Queue", True),
        "Retry": (grid(C3, BOT), "warning", "Retry logic", False),
        "Scheduler": (grid(C2, TOP), "pink", "Scheduler", False),
        "DLQ": (grid(C2, BOT), "danger", "Dead-letter queue", False),
        "Status": (grid(C3, TOP), "success", "Status table", False),
        "Dashboard": (grid(C1, TOP), "neutral", "Dashboard", False),
    }
    for name, ((x, y, w, h), role, label, always) in addons.items():
        row = ROWS[name]
        size = 50 if label == "Dead-letter queue" else 64
        if collapsed:
            y_row = ROW_Y0 + row * (ROW_H + ROW_GAP)
            parts.append(box(name, ROW_X, y_row, ROW_W, ROW_H, role, label, size=56))
        else:
            opacity = show(always or name in added)
            parts.append(box(name, x, y, w, h, role, label, size=size, opacity=opacity))

    # The questions that added each box
    stickies = [
        ("q-retry", "Retry", 2650, 1395, ["Email provider", "is down?"], 3),
        ("q-scheduler", "Scheduler", 1700, 300, ["Send it an", "hour later?"], -3),
        ("q-dlq", "DLQ", 805, 1395, ["Failed 5 times.", "Now what?"], -2),
        ("q-status", "Status", 2650, 470, ["Did it actually", "send?"], 2),
        ("q-dashboard", "Dashboard", 805, 470, ["Is anything", "stuck?"], -3),
    ]
    for name, addon, x, y, lines, rot in stickies:
        parts.append(sticky(name, x, y, lines, rot, opacity=show(addon in added and not collapsed)))

    return svg("sprawl", '<g id="scene" transform="translate(0 90)">' + "".join(parts) + "</g>")


# --- The mailbox and the tracked package -------------------------------------

ANALOGY_FRAMES = 5


def analogy(stage):
    """One frame per line of narration. 1: the letter over the mailbox.
    2: it drops through the slot, and we can't ask where it is. 3: the mailbox
    dims and the package and its tracking number come in. 4: the status row.
    5: the attempt count and the next try."""
    parts = []
    wq, wm, wl = PAL["warning"]
    dropped = stage >= 2
    left_dim = 0.35 if stage >= 3 else 1.0

    # Left: the mailbox, drawn like the Task Queue mailboxes in the getting-started
    # videos (edu-getting-started, 01-temporal-workers/mismatch-1.svg), scaled up.
    k, tx, ty = 1.5, 814, 930
    parts.append(
        f'<g id="Mailbox" opacity="{left_dim}">'
        '<defs>'
        '<linearGradient id="mb-post" x1="1661" y1="0" x2="1710" y2="0" gradientUnits="userSpaceOnUse">'
        '<stop stop-color="#33415A"/><stop offset="1" stop-color="#62759A"/></linearGradient>'
        '<linearGradient id="mb-body" x1="0" y1="760" x2="0" y2="1026" gradientUnits="userSpaceOnUse">'
        '<stop stop-color="#2B5DBA"/><stop offset="1" stop-color="#163A80"/></linearGradient>'
        '<linearGradient id="mb-flag" x1="0" y1="760" x2="0" y2="1026" gradientUnits="userSpaceOnUse">'
        '<stop stop-color="#FFC24A"/><stop offset="1" stop-color="#E08600"/></linearGradient>'
        '<linearGradient id="mb-door" x1="0" y1="760" x2="0" y2="1026" gradientUnits="userSpaceOnUse">'
        '<stop stop-color="#3A7BE0"/><stop offset="1" stop-color="#1D4BA6"/></linearGradient>'
        '<filter id="mb-glow" x="1404.8" y="734.8" width="498.4" height="316.4" filterUnits="userSpaceOnUse" '
        'color-interpolation-filters="sRGB"><feGaussianBlur in="SourceAlpha" stdDeviation="12.6"/>'
        '<feColorMatrix values="0 0 0 0 0 0 0 0 0 0.5647 0 0 0 0 1 0 0 0 0.3 0"/>'
        '<feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '</defs>'
        f'<g id="mb-shape" transform="translate({tx} {ty}) scale({k}) translate(-1430 -760)">'
        '<rect id="mb-post" x="1661" y="1026" width="49" height="154" fill="url(#mb-post)"/>'
        '<rect id="mb-post-shade" opacity="0.6" x="1661" y="1026" width="49" height="18.2" fill="#1B2438"/>'
        '<path id="mb-body" filter="url(#mb-glow)" d="M1514 760H1780A98 98 0 0 1 1878 858V1009.2A16.8 16.8 0 0 1 '
        '1861.2 1026H1514Z" fill="url(#mb-body)" stroke="#4F7FD6" stroke-width="2.8" stroke-linejoin="round"/>'
        '<path id="mb-shine" opacity="0.18" d="M1549 769.8H1773A86.8 86.8 0 0 1 1858.4 837" stroke="#FBFBFA" '
        'stroke-width="4.2" stroke-linecap="round"/>'
        '<path id="mb-flag-shadow" opacity="0.55" d="M1648.4 874.8H1875.2V963H1830.4V898.6H1648.4Z" fill="#0F2A63"/>'
        '<path id="mb-flag" d="M1640 858H1866.8V943.4A7 7 0 0 1 1859.8 950.4H1827.6A7 7 0 0 1 1820.6 943.4V881.8'
        'H1640A11.9 11.9 0 0 1 1640 858Z" fill="url(#mb-flag)"/>'
        '<circle id="mb-rivet" cx="1641.4" cy="869.9" r="7.7" fill="#C9D1DE" stroke="#6B7790" stroke-width="2.1"/>'
        '<path id="mb-door" d="M1430 1009.2V844A84 84 0 0 1 1598 844V1009.2A16.8 16.8 0 0 1 1581.2 1026H1446.8'
        'A16.8 16.8 0 0 1 1430 1009.2Z" fill="url(#mb-door)" stroke="#8EC2FF" stroke-width="7" '
        'stroke-linejoin="round"/>'
        '<rect id="mb-slot" x="1465" y="865" width="98" height="18.2" rx="4.2" fill="#0E2A66"/>'
        '</g>'
        + text("mb-label", tx + (1738 - 1430) * k, ty + (991 - 760) * k + 22, "queue", size=67, weight=500, font=MONO)
        + "</g>"
    )
    # The letter starts above the slot, and drops into it (fading) in frame 2.
    slot_x = tx + (1514 - 1430) * k
    letter_y = 1000 if dropped else 650
    parts.append(
        f'<g id="Letter" opacity="{show(not dropped)}">'
        '<defs><linearGradient id="chip" x1="0" y1="0" x2="0" y2="1" gradientUnits="objectBoundingBox">'
        '<stop stop-color="#FFC971"/><stop offset="1" stop-color="#F0A01B"/></linearGradient></defs>'
        f'<rect id="letter-chip" x="{slot_x - 190}" y="{letter_y}" width="380" height="110" rx="22" fill="url(#chip)" '
        'filter="url(#glow-warning)"/>'
        + text("letter-label", slot_x, letter_y + 72, "Reset email", size=52, fill="#1E1D1B", weight=600)
        + "</g>"
    )
    parts.append(arrow("drop", slot_x, 790, slot_x, ty - 20, dashed=True, opacity=show(not dropped)))
    x, y, words = 540, 1060, "Where is it?"
    width = len(words) * 30 + 90
    parts.append(
        f'<g id="ask-where" opacity="{show(dropped) * left_dim}">'
        f'<rect x="{x - width / 2}" y="{y - 62}" width="{width}" height="104" rx="52" fill="#1d2433" '
        f'stroke="{PAL["neutral"][1]}" stroke-width="5"/>'
        + text(None, x, y + 6, words, size=48, fill=SOFT, weight=500)
        + "</g>"
    )
    parts.append(text("caption-left", 1100, 1720, "Dropping a job on a queue", size=68, weight=400,
                      opacity=left_dim))

    # Right: the package and its tracking page
    right = show(stage >= 3)
    px, py, s = 2300, 1060, 230
    top = f"M{px} {py - s} L{px + s * 1.1} {py - s * 0.5} L{px} {py} L{px - s * 1.1} {py - s * 0.5} Z"
    left = f"M{px - s * 1.1} {py - s * 0.5} L{px} {py} L{px} {py + s * 1.2} L{px - s * 1.1} {py + s * 0.7} Z"
    face = f"M{px + s * 1.1} {py - s * 0.5} L{px} {py} L{px} {py + s * 1.2} L{px + s * 1.1} {py + s * 0.7} Z"
    parts.append(
        f'<g id="Package" opacity="{right}" filter="url(#glow-warning)">'
        f'<path d="{top}" fill="#d08a1c" stroke="{wl}" stroke-width="5" stroke-linejoin="round"/>'
        f'<path d="{left}" fill="{wm}" stroke="{wl}" stroke-width="5" stroke-linejoin="round"/>'
        f'<path d="{face}" fill="#7a4300" stroke="{wl}" stroke-width="5" stroke-linejoin="round"/>'
        f'<path d="M{px - s * 0.55} {py - s * 0.75} L{px + s * 0.55} {py - s * 0.25}" stroke="#f3c26b" stroke-width="22" opacity="0.8"/>'
        "</g>"
    )
    cx, cy, cw, ch = 2660, 680, 900, 720
    # Each row comes in as the narration gets to it, and the card grows to fit.
    rows = [
        ("track", "TRACKING", "reset-email-u_1046", FG, MONO, 3),
        ("status", "STATUS", "Delivery attempted", PAL["warning"][2], FONT, 4),
        ("attempt", "ATTEMPT", "6", FG, FONT, 5),
        ("next", "NEXT TRY", "in 32 seconds", FG, FONT, 5),
    ]
    shown = sum(1 for row in rows if stage >= row[-1]) or 1
    ch = 80 + 160 * shown
    card = (
        f'<rect id="card" x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="36" fill="#15151c" '
        f'stroke="{PAL["brand"][2]}" stroke-width="6" filter="url(#glow-brand)"/>'
    )
    for i, (name, label, value, color, font, first) in enumerate(rows):
        y = cy + 150 + i * 160
        o = show(stage >= first)
        card += text(f"{name}-label", cx + 60, y - 50, label, size=34, fill=SOFT, weight=600, anchor="start",
                     opacity=o)
        card += text(f"{name}-value", cx + 60, y + 14, value, size=58, fill=color, weight=500, anchor="start",
                     font=font, opacity=o)
    parts.append(f'<g id="Tracking" opacity="{right}">{card}</g>')
    parts.append(text("caption-right", 2900, 1720, "Starting a Standalone Activity", size=68, weight=400,
                      opacity=right))

    scene = '<g id="scene" transform="translate(1920 1150) scale(1.12) translate(-1920 -1150)">'
    return svg("analogy", scene + "".join(parts) + "</g>")


# --- One Activity, two callers -----------------------------------------------

def callers(stage):
    parts = []
    on = show(stage >= 2)
    parts.append(text("title", 300, 260, "The same Activity, called two ways", size=110, weight=300, anchor="start"))

    parts.append(text("job-caption", 800, 560, "A background job", size=64, fill=SOFT, weight=400))
    parts.append(box("Client", 300, 610, 1000, 230, "brand", "Temporal Client", size=64))
    parts.append(box("Activity", 1420, 1300, 1000, 240, "accent", "send_email()", size=66, font=MONO))
    parts.append(text("worker-caption", 1920, 1650, "Registered on the Worker once", size=60, fill=SOFT,
                      weight=400))
    parts.append(arrow("a-client", 900, 860, 1440, 1290))

    parts.append(text("wf-caption", 2850, 450, "A step in a Workflow", size=64, fill=SOFT, weight=400, opacity=on))
    parts.append(
        f'<g id="Workflow" opacity="{on}">'
        f'<rect x="2100" y="500" width="1500" height="420" rx="48" fill="#121a2b" stroke="{PAL["info"][2]}" '
        f'stroke-width="7" filter="url(#glow-info)"/>'
        + text(None, 2160, 590, "Workflow", size=50, fill=SOFT, weight=600, anchor="start")
        + "</g>"
    )
    parts.append(box("step-charge", 2150, 650, 420, 180, "neutral", "check_activity", size=44, font=MONO, opacity=on, rx=30))
    parts.append(box("step-deliver", 2640, 650, 420, 180, "accent", "send_email", size=44, font=MONO, opacity=on,
                     rx=30))
    parts.append(box("step-receipt", 3130, 650, 420, 180, "neutral", "lock_account", size=44, font=MONO, opacity=on,
                     rx=30))
    parts.append(arrow("a-step-1", 2575, 740, 2630, 740, opacity=on))
    parts.append(arrow("a-step-2", 3065, 740, 3120, 740, opacity=on))
    parts.append(arrow("a-same", 2850, 850, 2300, 1285, opacity=on, dashed=True))
    parts.append(text("same-caption", 2700, 1110, "same function", size=60, fill=SOFT, weight=500, anchor="start",
                      opacity=on))
    return svg("callers", "".join(parts))


# --- Starting a job: what we hand Temporal ------------------------------------

JOB_CARD = (1320, 520, 2220, 1200, 280)   # x, y, width, height, row height


def job_card(glow=True):
    """The card listing what a start call gives Temporal."""
    cx, cy, cw, ch, row_h = JOB_CARD
    glow_attr = ' filter="url(#glow-brand)"' if glow else ""
    parts = [
        f'<rect id="Card" x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="40" fill="#15151c" '
        f'stroke="{PAL["brand"][2]}" stroke-width="6"{glow_attr}/>'
    ]
    rows = [
        ("ACTIVITY", "send_email", ("INPUT", "amy@example.com, password_reset")),
        ("ID", "reset-email-u_1046", None),
        ("TASK QUEUE", "email", None),
        ("TIMEOUT", "10 seconds per attempt", None),
    ]
    for i, (label, value, extra) in enumerate(rows):
        y = cy + 60 + i * row_h
        parts.append(text(f"row-{i + 1}-label", cx + 100, y + 70, label, size=40, fill=SOFT, weight=600, anchor="start"))
        font = MONO if i < 3 else FONT
        parts.append(text(f"row-{i + 1}-value", cx + 100, y + 170, value, size=72, weight=500, anchor="start", font=font))
        if extra:
            parts.append(text("row-1-extra-label", cx + 1100, y + 70, extra[0], size=40, fill=SOFT, weight=600, anchor="start"))
            parts.append(text("row-1-extra-value", cx + 1100, y + 170, extra[1], size=52, weight=500, anchor="start", font=MONO))
    return "".join(parts)


def job():
    """The card with the app that starts the job; the base the rings stack on."""
    cx, cy, cw, ch, row_h = JOB_CARD
    parts = [text("title", 300, 300, "Starting a Standalone Activity", size=110, weight=300, anchor="start")]
    parts.append(box("App", 300, 990, 600, 260, "brand", "Your app"))
    parts.append(arrow("a-start", 930, 1120, 1270, 1120))
    parts.append(job_card())
    parts.append(text("caption", cx + cw / 2, 1880, "One call on the Temporal Client, the same in every SDK", size=60, fill=SOFT,
                      weight=400))
    return svg("job", "".join(parts))


def job_ring(row):
    """An overlay for job.svg: a copy of the card, without its outer glow, with
    one row ringed. The deck stacks these on job.svg as fragments, one per
    narrated item, and each covers the one before, so one ring shows at a time.
    The ring stays inside the card, so nothing of an earlier ring shows."""
    cx, cy, cw, ch, row_h = JOB_CARD
    y = cy + 60 + (row - 1) * row_h
    return svg(f"job-ring-{row}", job_card(glow=False) + callout("ring", cx + 50, y + 10, cw - 100, row_h - 40))


# --- The double click: two starts, one job ------------------------------------

def dedup(stage):
    on = show(stage >= 2)
    parts = [text("title", 300, 300, "Clicking twice starts one job", size=110, weight=300, anchor="start")]
    parts.append(box("Click-1", 300, 650, 720, 230, "brand", "Click 1"))
    parts.append(box("Click-2", 300, 1360, 720, 230, "brand", "Click 2", opacity=on))
    parts.append(text("id-1", 660, 960, "id: reset-email-u_1046", size=44, fill=SOFT, weight=500, font=MONO))
    parts.append(text("id-2", 660, 1670, "id: reset-email-u_1046", size=44, fill=SOFT, weight=500, font=MONO, opacity=on))
    parts.append(box("Job", 1500, 960, 1000, 260, "accent", "reset-email-u_1046", size=54, font=MONO))
    parts.append(text("job-caption", 2000, 900, "One job in Temporal", size=56, fill=SOFT, weight=400))
    parts.append(arrow("a-click-1", 1040, 800, 1480, 1040))
    parts.append(arrow("a-click-2", 1040, 1440, 1480, 1150, opacity=on))
    parts.append(text("same-caption", 1300, 1420, "Same ID, so no second job", size=52, fill=SOFT, weight=500, anchor="start",
                      opacity=on))
    parts.append(box("Inbox", 2950, 960, 620, 260, "success", "One reset link", size=56))
    parts.append(text("inbox-caption", 3260, 1300, "to amy@example.com", size=48, fill=SOFT, weight=400, font=MONO))
    parts.append(arrow("a-send", 2520, 1090, 2930, 1090))
    return svg("dedup", "".join(parts))


# --- Web UI screenshots with callouts -------------------------------------------

IMAGES = "images/01-why-standalone-activities"


def callout(name, x, y, w, h, opacity=1.0, pad=16):
    return (
        f'<rect id="{name}" x="{x - pad}" y="{y - pad}" width="{w + 2 * pad}" height="{h + 2 * pad}" rx="18" '
        f'stroke="{CALLOUT}" stroke-width="10" filter="url(#glow-callout)" opacity="{opacity}"/>'
    )


def zoom(region):
    """The transform that fills the frame with region (x, y, width), 16:9."""
    if region is None:
        return "translate(0 0) scale(1)"
    x, y, w = region
    s = W / w
    return f"translate({-x * s:.1f} {-y * s:.1f}) scale({s:.4f})"


def screenshot(root, image, region, callouts, masks=()):
    """masks are (x, y, w, h) boxes painted in the page's background color, to
    hide parts of the screenshot, such as the SDK name, that the video leaves out."""
    body = f'<g id="shot" transform="{zoom(region)}">'
    body += f'<image id="ui" href="{IMAGES}/{image}" x="0" y="0" width="{W}" height="{H}"/>'
    body += "".join(f'<rect id="mask-{i}" x="{x}" y="{y}" width="{w}" height="{h}" fill="#111111"/>'
                    for i, (x, y, w, h) in enumerate(masks, 1))
    body += "".join(callout(*c) for c in callouts)
    body += "</g>"
    return svg(root, body)


# Callout boxes, in screenshot pixels, measured from the Web UI's layout.
ATTEMPT = (732, 1435, 450, 58)
FAILURE = (2290, 1443, 1440, 70)
ATTEMPT_AND_RETRY = (732, 1435, 1160, 345)   # Attempt down through the retry times
SDK_ROW = (2840, 470, 800, 85)   # "Workflow SDK  Python 1.37.0"; the video is SDK agnostic
LEFT = (640, 1077, 1600)     # Current State and Retry State
RIGHT = (2170, 1077, 1600)   # Last Failure


COMPLETED_BADGE = (691, 311, 211, 50)
RESULT = (2246, 893, 1517, 102)       # the Result panel, "200"


def retry(stage):
    regions = {1: None, 2: LEFT, 3: RIGHT}
    boxes = {1: ATTEMPT_AND_RETRY, 2: ATTEMPT_AND_RETRY, 3: FAILURE}
    return screenshot("retry", "ui-retrying.png", regions[stage], [("hl", *boxes[stage], show(stage >= 2))],
                      masks=[SDK_ROW])


def main():
    frames = {
        **{f"sprawl-{n}.svg": sprawl(n) for n in range(1, SPRAWL_DEFINED + 1)},
        **{f"analogy-{n}.svg": analogy(n) for n in range(1, ANALOGY_FRAMES + 1)},
        "job.svg": job(),
        **{f"job-ring-{n}.svg": job_ring(n) for n in range(1, 5)},
        "dedup-1.svg": dedup(1),
        "dedup-2.svg": dedup(2),
        "callers-1.svg": callers(1),
        "callers-2.svg": callers(2),
        "ui-list.svg": screenshot("list", "ui-list.png", None, [("hl", 19, 461, 574, 77)]),
        **{f"ui-retrying-{n}.svg": retry(n) for n in range(1, 4)},
        "ui-completed.svg": screenshot("completed", "ui-completed.png", None,
                                       [("hl", *COMPLETED_BADGE), ("hl-2", *RESULT)], masks=[SDK_ROW]),
    }
    for name, content in frames.items():
        (OUT / name).write_text(content, encoding="utf-8")
        print(f"wrote {OUT / name}")


if __name__ == "__main__":
    main()
