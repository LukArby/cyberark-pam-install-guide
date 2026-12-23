#!/usr/bin/env python3
"""Generates the pictures in docs/images/ as SVG (shown on GitHub) and as draw.io
files (the editable source), from one description, so the two never drift apart.

    python3 tools/make_diagrams.py

The diagrams of this repository are described at the bottom of the file. In draw.io the
icons are ordinary images: move them, relabel them, reconnect the lines; then export the
page as SVG over the .svg of the same name if you want to keep a hand edit.
"""
import base64
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "docs" / "images"

# ---- palette (dark, readable on both GitHub themes) --------------------------------
BG, EDGE, INK, SUB, WIRE = "#0d1117", "#30363d", "#e6edf3", "#9aa5b1", "#c9d1d9"
BLUE, GREEN, ORANGE, PURPLE, GREY, RED = "#58a6ff", "#3fb950", "#e3a03a", "#b392f0", "#8b949e", "#f85149"
ZONE = {BLUE: "#0e1a2d", GREEN: "#0e2217", ORANGE: "#261b0b", PURPLE: "#1c1530", GREY: "#141a22", RED: "#2a1214"}
FONT = 'font-family="Segoe UI,Helvetica,Arial,sans-serif"'


# ---- icons: each is drawn around (0, 0) inside a box of about 72 x 80 ---------------
def _server(tint="#22324f"):
    s = (f'<path d="M-18 -34h48l-6 8h-48z" fill="#34496f" stroke="{WIRE}" stroke-width="1.5" stroke-linejoin="round"/>'
         f'<path d="M24 -26l6-8v60l-6 8z" fill="#16213a" stroke="{WIRE}" stroke-width="1.5" stroke-linejoin="round"/>'
         f'<rect x="-24" y="-26" width="48" height="60" rx="2" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>')
    for i in range(3):
        s += f'<rect x="-17" y="{-18 + i * 11}" width="34" height="6" rx="1.5" fill="{BG}" stroke="{WIRE}" stroke-width="1"/>'
    return s + '<circle cx="-13" cy="23" r="3" fill="#3fb950"/><circle cx="-3" cy="23" r="3" fill="#e3a03a"/>'


def _db(tint="#2b2250"):
    return (f'<path d="M-26 -21v42a26 9 0 0 0 52 0v-42" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
            f'<ellipse cx="0" cy="-21" rx="26" ry="9" fill="#3d3170" stroke="{WIRE}" stroke-width="1.5"/>'
            f'<path d="M-26 -5a26 9 0 0 0 52 0M-26 10a26 9 0 0 0 52 0" fill="none" stroke="{WIRE}" stroke-width="1.2"/>')


def _storage(tint="#1d3346"):
    s = ""
    for i in range(3):
        y = -30 + i * 21
        s += (f'<rect x="-30" y="{y}" width="60" height="17" rx="3" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
              f'<circle cx="20" cy="{y + 8.5}" r="2.6" fill="#3fb950"/>'
              f'<path d="M-22 {y + 8.5}h26" stroke="{WIRE}" stroke-width="1.2"/>')
    return s


def _pc(tint="#22324f"):
    return (f'<rect x="-30" y="-30" width="60" height="40" rx="3" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
            f'<rect x="-24" y="-24" width="48" height="28" fill="{BG}" stroke="{WIRE}" stroke-width="1"/>'
            f'<path d="M-17 -15h22M-17 -8h14" stroke="{BLUE}" stroke-width="2" stroke-linecap="round"/>'
            f'<path d="M-8 10h16l3 12h-22z" fill="#34496f" stroke="{WIRE}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<rect x="-22" y="22" width="44" height="6" rx="2" fill="#34496f" stroke="{WIRE}" stroke-width="1.5"/>')


def _lb(tint="#4a3410"):
    return (f'<rect x="-32" y="-32" width="64" height="64" rx="10" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
            f'<path d="M-20 0h14M-6 0l18-15M-6 0h20M-6 0l18 15" fill="none" stroke="{ORANGE}" stroke-width="2.4" stroke-linecap="round"/>'
            f'<path d="M10 -19l6 2-4 5M10 -4l6 4-6 4M12 12l4 5-6 2" fill="none" stroke="{ORANGE}" stroke-width="2.2" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def _globe(tint="#143322"):
    return (f'<circle cx="0" cy="0" r="30" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
            f'<ellipse cx="0" cy="0" rx="13" ry="30" fill="none" stroke="{WIRE}" stroke-width="1.2"/>'
            f'<path d="M-30 0h60M-26 -15h52M-26 15h52" stroke="{WIRE}" stroke-width="1.2" fill="none"/>')


def _doc(tint="#22324f"):
    return (f'<path d="M-22 -32h30l14 14v50h-44z" fill="{tint}" stroke="{WIRE}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<path d="M8 -32v14h14" fill="#34496f" stroke="{WIRE}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<path d="M-13 -6h26M-13 5h26M-13 16h17" stroke="{WIRE}" stroke-width="2" stroke-linecap="round"/>')


def _wall(tint="#4a1f1c"):
    s = f'<rect x="-32" y="-26" width="64" height="52" rx="3" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
    s += f'<path d="M-32 -9h64M-32 8h64M-10 -26v17M12 -26v17M-22 -9v17M0 -9v17M22 -9v17M-10 8v18M12 8v18" stroke="{WIRE}" stroke-width="1.2"/>'
    return s


def _chip(tint="#143322"):
    s = f'<rect x="-22" y="-22" width="44" height="44" rx="4" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
    s += f'<rect x="-10" y="-10" width="20" height="20" rx="2" fill="{BG}" stroke="{GREEN}" stroke-width="1.5"/>'
    for k in (-12, 0, 12):
        s += (f'<path d="M{k} -22v-9M{k} 22v9M-22 {k}h-9M22 {k}h9" stroke="{WIRE}" stroke-width="2" stroke-linecap="round"/>')
    return s


def _cube(tint="#12314a"):
    return (f'<path d="M0 -32l28 14v34l-28 16l-28-16v-34z" fill="{tint}" stroke="{WIRE}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<path d="M-28 -18l28 14l28-14M0 -4v36" fill="none" stroke="{WIRE}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<path d="M-14 -25l28 14" stroke="{BLUE}" stroke-width="2"/>')


def _git(tint="#4a2412"):
    return (f'<rect x="-23" y="-23" width="46" height="46" rx="7" transform="rotate(45)" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
            f'<path d="M-8 -14v28M-8 -4c0 8 16 2 16 10" fill="none" stroke="{ORANGE}" stroke-width="2.4" stroke-linecap="round"/>'
            f'<circle cx="-8" cy="-14" r="4.5" fill="{ORANGE}"/><circle cx="-8" cy="14" r="4.5" fill="{ORANGE}"/>'
            f'<circle cx="8" cy="8" r="4.5" fill="{ORANGE}"/>')


def _gear(tint="#22324f"):
    s = ""
    for a in range(0, 360, 45):
        s += f'<rect x="-6" y="-33" width="12" height="14" rx="2" transform="rotate({a})" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
    return s + (f'<circle cx="0" cy="0" r="23" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
                f'<circle cx="0" cy="0" r="9" fill="{BG}" stroke="{BLUE}" stroke-width="2"/>')


def _safe(tint="#2b2250"):
    return (f'<rect x="-28" y="-28" width="56" height="54" rx="5" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
            f'<rect x="-20" y="-20" width="40" height="38" rx="3" fill="{BG}" stroke="{WIRE}" stroke-width="1.2"/>'
            f'<circle cx="0" cy="-1" r="10" fill="none" stroke="{PURPLE}" stroke-width="2.2"/>'
            f'<path d="M0 -11v-4M0 9v4M-10 -1h-4M10 -1h4" stroke="{PURPLE}" stroke-width="2.2" stroke-linecap="round"/>'
            f'<path d="M-18 26v6M18 26v6" stroke="{WIRE}" stroke-width="3" stroke-linecap="round"/>')


def _ok(tint="#143322"):
    return (f'<circle cx="0" cy="0" r="30" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
            f'<path d="M-14 1l10 10l18-22" fill="none" stroke="{GREEN}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')


def _undo(tint="#3a1518"):
    return (f'<circle cx="0" cy="0" r="30" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
            f'<path d="M-13 -4a15 15 0 1 1 3 14" fill="none" stroke="{RED}" stroke-width="4.5" stroke-linecap="round"/>'
            f'<path d="M-20 -14l6 12l12-6" fill="none" stroke="{RED}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>')


def _pulse(tint="#3d2c0c"):
    return (f'<rect x="-32" y="-26" width="64" height="52" rx="8" fill="{tint}" stroke="{WIRE}" stroke-width="1.5"/>'
            f'<path d="M-24 2h10l6-15l9 28l7-19l4 6h12" fill="none" stroke="{ORANGE}" stroke-width="3" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


ICONS = {"server": _server, "db": _db, "storage": _storage, "pc": _pc, "lb": _lb, "globe": _globe, "doc": _doc,
         "wall": _wall, "chip": _chip, "cube": _cube, "git": _git, "gear": _gear, "safe": _safe, "ok": _ok,
         "undo": _undo, "pulse": _pulse}


def _icon(kind, tint):
    return ICONS[kind](tint) if tint else ICONS[kind]()


# ---- a diagram ------------------------------------------------------------------------
# zones: (id, x, y, w, h, title, colour, dashed)
# nodes: (id, icon, cx, cy, name, subtitle, tint or None, badge or None)
# links: dict(pts=[(x, y), ...], color=..., text="", dash=False, at=(x, y) or None, a=id, b=id)
#        a and b name the nodes or zones the line joins: draw.io uses them to keep it attached
# legend: (x, y, [(colour, text), ...]) or None
# notes: (x, y, text, size, colour)

def svg(d):
    w, h = d["w"], d["h"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
         f'aria-label="{escape(d["alt"])}">', "<defs>"]
    for c in sorted({k["color"] for k in d["links"]}):
        o.append(f'<marker id="m{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                 f'orient="auto"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>')
    o.append("</defs>")
    o.append(f'<rect width="{w}" height="{h}" rx="14" fill="{BG}" stroke="{EDGE}" stroke-width="2"/>')
    o.append(f'<text x="30" y="42" {FONT} font-size="21" font-weight="700" fill="{INK}">{escape(d["title"])}</text>')
    for _, x, y, zw, zh, title, color, dashed in d["zones"]:
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        fill = BG if dashed else ZONE[color]
        o.append(f'<rect x="{x}" y="{y}" width="{zw}" height="{zh}" rx="12" fill="{fill}" stroke="{color}" stroke-width="1.5"{dash}/>'
                 f'<text x="{x + 16}" y="{y + 26}" {FONT} font-size="14" font-weight="700" fill="{color}">{escape(title)}</text>')
    labels = []
    for k in d["links"]:
        pts, c = k["pts"], k["color"]
        dash = ' stroke-dasharray="6 5"' if k.get("dash") else ""
        o.append(f'<path d="M{"L".join(f"{x} {y}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="2.2"{dash} '
                 f'marker-end="url(#m{c[1:]})"/>')
        if k.get("text"):
            tx, ty = k.get("at") or ((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2 - 8)
            wd = len(k["text"]) * 7 + 14
            labels.append(f'<rect x="{tx - wd / 2:.0f}" y="{ty - 14:.0f}" width="{wd:.0f}" height="19" rx="4" fill="{BG}" opacity=".92"/>'
                          f'<text x="{tx:.0f}" y="{ty:.0f}" text-anchor="middle" {FONT} font-size="12.5" font-weight="600" '
                          f'fill="{c}">{escape(k["text"])}</text>')
    o += labels
    for _, kind, cx, cy, name, sub, tint, badge in d["nodes"]:
        o.append(f'<g transform="translate({cx} {cy})">{_icon(kind, tint)}</g>')
        if badge:
            o.append(f'<circle cx="{cx - 34}" cy="{cy - 30}" r="13" fill="{BLUE}"/>'
                     f'<text x="{cx - 34}" y="{cy - 25}" text-anchor="middle" {FONT} font-size="13" font-weight="700" fill="{BG}">{badge}</text>')
        o.append(f'<text x="{cx}" y="{cy + 54}" text-anchor="middle" {FONT} font-size="15" font-weight="700" fill="{INK}">{escape(name)}</text>'
                 f'<text x="{cx}" y="{cy + 72}" text-anchor="middle" {FONT} font-size="12.5" fill="{SUB}">{escape(sub)}</text>')
    if d.get("legend"):
        lx, ly, rows = d["legend"]
        for i, (c, t) in enumerate(rows):
            o.append(f'<path d="M{lx} {ly + i * 21}h26" stroke="{c}" stroke-width="3"/>'
                     f'<text x="{lx + 34}" y="{ly + i * 21 + 4}" {FONT} font-size="12.5" fill="{INK}">{escape(t)}</text>')
    for x, y, text, size, color in d.get("notes", []):
        o.append(f'<text x="{x}" y="{y}" {FONT} font-size="{size}" fill="{color}">{escape(text)}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def drawio(d):
    q = {chr(34): "&quot;"}

    def cell(cid, value, style, x, y, cw, ch):
        return (f'<mxCell id="{cid}" value="{escape(value, q)}" style="{style}" vertex="1" parent="1">'
                f'<mxGeometry x="{x:.0f}" y="{y:.0f}" width="{cw:.0f}" height="{ch:.0f}" as="geometry"/></mxCell>')

    text = "text;html=1;strokeColor=none;fillColor=none;fontFamily=Helvetica;whiteSpace=wrap;verticalAlign=middle;"
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>',
             cell("title", f'<b>{d["title"]}</b>', text + f"fontColor={INK};fontSize=20;align=left;", 30, 18, d["w"] - 60, 34)]
    for zid, x, y, zw, zh, title, color, dashed in d["zones"]:
        cells.append(cell(zid, f"<b>{title}</b>",
                          f"rounded=1;arcSize=4;whiteSpace=wrap;html=1;fillColor={BG if dashed else ZONE[color]};"
                          f"strokeColor={color};strokeWidth=1.5;dashed={1 if dashed else 0};fontColor={color};fontSize=13;"
                          "fontFamily=Helvetica;verticalAlign=top;align=left;spacingLeft=14;spacingTop=6;", x, y, zw, zh))
    for nid, kind, cx, cy, name, sub, tint, badge in d["nodes"]:
        art = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-40 -44 80 88" width="80" height="88">'
               f"{_icon(kind, tint)}</svg>")
        b64 = base64.b64encode(art.encode()).decode()
        label = f'<b>{(badge + ". ") if badge else ""}{name}</b><br><font color="{SUB}" style="font-size:11px">{sub}</font>'
        cells.append(cell(nid, label,
                          "shape=image;html=1;imageAspect=0;aspect=fixed;verticalLabelPosition=bottom;verticalAlign=top;"
                          f"labelBackgroundColor=none;fontColor={INK};fontSize=14;fontFamily=Helvetica;"
                          f"image=data:image/svg+xml,{b64};", cx - 40, cy - 44, 80, 88))
    for i, k in enumerate(d["links"]):
        pts = k["pts"]
        ends = "".join(f' {side}="{k[key]}"' for side, key in (("source", "a"), ("target", "b")) if k.get(key))
        geo = ""
        if not k.get("a"):
            geo += f'<mxPoint x="{pts[0][0]}" y="{pts[0][1]}" as="sourcePoint"/>'
        if not k.get("b"):
            geo += f'<mxPoint x="{pts[-1][0]}" y="{pts[-1][1]}" as="targetPoint"/>'
        if len(pts) > 2:
            geo += '<Array as="points">' + "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts[1:-1]) + "</Array>"
        cells.append(f'<mxCell id="l{i}" value="{escape(k.get("text", ""), q)}" style="endArrow=block;html=1;rounded=0;'
                     f'strokeColor={k["color"]};strokeWidth=2;dashed={1 if k.get("dash") else 0};fontColor={k["color"]};'
                     f'fontSize=12;fontStyle=1;fontFamily=Helvetica;labelBackgroundColor={BG};" edge="1" parent="1"{ends}>'
                     f'<mxGeometry relative="1" as="geometry">{geo}</mxGeometry></mxCell>')
    if d.get("legend"):
        lx, ly, rows = d["legend"]
        for i, (c, t) in enumerate(rows):
            cells.append(cell(f"g{i}", f'<font color="{c}">&#9644;&#9644;</font>&nbsp; {t}',
                              text + f"fontColor={INK};fontSize=12;align=left;", lx, ly + i * 21 - 11, 190, 20))
    for i, (x, y, t, size, color) in enumerate(d.get("notes", [])):
        cells.append(cell(f"n{i}", t, text + f"fontColor={color};fontSize={size - 1:.0f};align=left;",
                          x, y - 15, d["w"] - x - 30, 22))
    return (f'<mxfile host="app.diagrams.net"><diagram name="{d["name"]}" id="{d["name"]}">'
            f'<mxGraphModel dx="1400" dy="800" grid="1" gridSize="10" page="1" pageWidth="{d["w"]}" '
            f'pageHeight="{d["h"]}" background="{BG}"><root>' + "".join(cells) +
            "</root></mxGraphModel></diagram></mxfile>\n")


def write_all(diagrams):
    OUT.mkdir(parents=True, exist_ok=True)
    for d in diagrams:
        (OUT / f'{d["name"]}.svg').write_text(svg(d), encoding="utf-8")
        (OUT / f'{d["name"]}.drawio').write_text(drawio(d), encoding="utf-8")
        print("written:", d["name"])


# ---- the diagrams of this repository -------------------------------------------------
def L(pts, color, text="", dash=False, at=None, a=None, b=None):
    return dict(pts=pts, color=color, text=text, dash=dash, at=at, a=a, b=b)


TGT = "#143322"

ARCH = {
    "name": "architecture", "w": 1320, "h": 700,
    "title": "CyberArk PAM Self-Hosted: the components and their main flows",
    "alt": "Architecture: users reach PVWA, PSM and PSMP; every component talks to the Vault on TCP 1858; the DR "
           "Vault replicates from the Primary; CPM changes passwords on the targets and PSM and PSMP carry the "
           "sessions to them",
    "zones": [
        ("z_users", 30, 64, 200, 356, "Users", GREY, False),
        ("z_comp", 270, 64, 740, 356, "Components", BLUE, False),
        ("z_targets", 1050, 64, 240, 356, "Targets", GREEN, False),
        ("z_vault", 270, 480, 740, 190, "Vault network: workgroup, isolated, hardened", PURPLE, False),
    ],
    "nodes": [
        ("users", "pc", 130, 230, "Administrators", "and other privileged users", None, None),
        ("pvwa", "server", 380, 160, "PVWA", "web portal", None, None),
        ("cpm", "server", 600, 160, "CPM", "verify, change, reconcile", None, None),
        ("pta", "server", 820, 160, "PTA", "threat analytics", None, None),
        ("psm", "server", 380, 320, "PSM", "RDP and web sessions", None, None),
        ("psmp", "server", 600, 320, "PSMP", "SSH sessions", None, None),
        ("t1", "server", 1170, 160, "Servers and devices", "Windows, Linux, network", TGT, None),
        ("t2", "db", 1170, 320, "Databases, applications", "and web consoles", None, None),
        ("vault", "safe", 470, 570, "Primary Vault", "PrivateArk Server", None, None),
        ("dr", "safe", 830, 570, "DR Vault", "standby until promoted", None, None),
    ],
    "links": [
        L([(168, 230), (270, 230)], BLUE, "443, 3389, 22", at=(219, 216), a="users", b="z_comp"),
        L([(1010, 160), (1132, 160)], ORANGE, "CPM", at=(1070, 152), a="z_comp", b="t1"),
        L([(1010, 320), (1136, 320)], GREEN, "sessions", at=(1072, 312), a="z_comp", b="t2"),
        L([(640, 420), (640, 480)], PURPLE, "every component: TCP 1858", at=(770, 455), a="z_comp", b="z_vault"),
        L([(792, 570), (510, 570)], ORANGE, "replication: the DR connects, TCP 1858", at=(651, 556), a="dr", b="vault"),
    ],
    "legend": (48, 330, [(BLUE, "user access"), (GREEN, "privileged sessions"), (ORANGE, "CPM and replication"),
                         (PURPLE, "Vault protocol")]),
}

VAULT = {
    "name": "vault", "w": 1320, "h": 500,
    "title": "The Digital Vault in its isolated network",
    "alt": "The Vault: components and the administrative jump server reach it only on TCP 1858 through the "
           "hardened firewall; inside are the PrivateArk Server and Database, the Logic Container and ENE, and "
           "the keys; the DR Vault connects in to replicate; outbound flows are limited to NTP, SMTP and SIEM",
    "zones": [
        ("z_in", 30, 64, 220, 406, "Who may connect", BLUE, False),
        ("z_vault", 290, 64, 700, 406, "Primary Vault (workgroup, hardened)", PURPLE, False),
        ("z_out", 1030, 64, 260, 406, "Around it", GREY, False),
    ],
    "nodes": [
        ("comp", "server", 140, 180, "PVWA, CPM, PSM", "PSMP, PTA", None, None),
        ("jump", "pc", 140, 360, "Administrative jump", "PrivateArk Client", None, None),
        ("fw", "wall", 400, 270, "Hardened firewall", "rules from DBParm.ini", None, None),
        ("srv", "server", 640, 180, "PrivateArk Server", "CyberArk protocol", None, None),
        ("db", "db", 880, 180, "PrivateArk Database", "encrypted safes, metadata", None, None),
        ("logic", "gear", 640, 360, "Logic Container, ENE", "recordings data, email", None, None),
        ("keys", "safe", 880, 360, "Keys", "Master key never on the server", None, None),
        ("dr", "server", 1160, 180, "DR Vault", "connects in to replicate", None, None),
        ("ext", "globe", 1160, 360, "NTP, SMTP, SIEM", "outbound only", None, None),
    ],
    "links": [
        L([(178, 190), (362, 258)], BLUE, "TCP 1858", a="comp", b="fw"),
        L([(178, 350), (362, 284)], GREEN, "1858, 9022 optional", a="jump", b="fw"),
        L([(440, 258), (606, 190)], BLUE, a="fw", b="srv"),
        L([(676, 180), (846, 180)], PURPLE, a="srv", b="db"),
        L([(1160, 134), (1160, 112), (640, 112), (640, 134)], ORANGE, "replication, TCP 1858", at=(900, 117)),
        L([(990, 360), (1124, 360)], GREY, a="z_vault", b="ext"),
    ],
    "legend": None,
}

DR = {
    "name": "dr", "w": 1320, "h": 480,
    "title": "DR Vault: replication in normal operation, and what changes at failover",
    "alt": "In normal operation the components use the Primary Vault and the DR service pulls a replica on "
           "TCP 1858 while the PrivateArk Server on the DR is stopped; after a failover the DR starts its "
           "PrivateArk Server and the components connect to it",
    "zones": [
        ("z_comp", 30, 64, 260, 386, "Components", BLUE, False),
        ("z_primary", 330, 64, 460, 180, "Primary Vault", PURPLE, False),
        ("z_dr", 330, 270, 460, 180, "DR Vault", ORANGE, False),
        ("z_note", 830, 64, 460, 386, "At failover", GREY, False),
    ],
    "nodes": [
        ("comp", "server", 160, 250, "PVWA, CPM, PSM, PSMP", "Vault.ini lists Primary and DR", None, None),
        ("primary", "safe", 560, 150, "PrivateArk Server running", "serves the clients", None, None),
        ("dr", "safe", 560, 350, "DR service replicating", "PrivateArk Server stopped", None, None),
        ("promoted", "ok", 1060, 190, "ActivateManualFailover=Yes", "with EnableFailover=No, then restart the DR service", None, None),
    ],
    "links": [
        L([(200, 235), (522, 160)], BLUE, "TCP 1858", a="comp", b="primary"),
        L([(200, 265), (522, 342)], GREY, "only after a failover", dash=True, a="comp", b="dr"),
        L([(560, 304), (560, 232)], ORANGE, "pull, DR user, TCP 1858", at=(672, 262), a="dr", b="primary"),
    ],
    "legend": None,
    "notes": [
        (850, 320, "The DR starts its own PrivateArk Server and serves the clients.", 12.5, INK),
        (850, 346, "The old Primary must then be rebuilt as the DR (failback).", 12.5, INK),
        (850, 372, "Until the failback, the environment runs without a DR.", 12.5, INK),
        (850, 412, "With EnableFailover=Yes the DR promotes itself when it loses the Primary.", 12.5, SUB),
    ],
}


PVWA = {
    "name": "pvwa", "w": 1320, "h": 420,
    "title": "PVWA in high availability",
    "alt": "Users reach a load balancer on 443, which keeps each session on one of the active PVWA nodes; "
           "every node talks to the Vault on TCP 1858, where the state lives",
    "zones": [
        ("z_users", 30, 64, 220, 326, "Users", GREY, False),
        ("z_pvwa", 290, 64, 640, 326, "PVWA: active/active, no replication between nodes", BLUE, False),
        ("z_vault", 970, 64, 320, 326, "Vault network", PURPLE, False),
    ],
    "nodes": [
        ("users", "pc", 140, 230, "Users, administrators", "browser", None, None),
        ("lb", "lb", 420, 230, "Load balancer", "sticky sessions", None, None),
        ("n1", "server", 760, 150, "PVWA node 1", "IIS, PasswordVault", None, None),
        ("n2", "server", 760, 310, "PVWA node 2", "IIS, PasswordVault", None, None),
        ("vault", "safe", 1130, 230, "Vault", "holds the state", None, None),
    ],
    "links": [
        L([(178, 230), (378, 230)], BLUE, "443", a="users", b="lb"),
        L([(460, 220), (722, 156)], BLUE, "443", a="lb", b="n1"),
        L([(460, 240), (722, 304)], BLUE, "443", a="lb", b="n2"),
        L([(796, 156), (1092, 222)], PURPLE, "TCP 1858", a="n1", b="vault"),
        L([(796, 304), (1092, 238)], PURPLE, "TCP 1858", a="n2", b="vault"),
    ],
    "legend": None,
}

CPM = {
    "name": "cpm", "w": 1320, "h": 420,
    "title": "CPM: the only component that changes passwords on the targets",
    "alt": "CPM reads accounts and platform policies from the Vault, connects to the targets to verify, change "
           "and reconcile passwords, and writes the new password back to the Vault; the Vault never connects to "
           "the targets",
    "zones": [
        ("z_vault", 30, 64, 300, 326, "Vault network", PURPLE, False),
        ("z_cpm", 370, 64, 320, 326, "CPM server", BLUE, False),
        ("z_targets", 730, 64, 560, 326, "Targets", GREEN, False),
    ],
    "nodes": [
        ("vault", "safe", 180, 230, "Vault", "accounts, platform policies", None, None),
        ("cpm", "gear", 530, 230, "CPM", "plugins per platform", None, None),
        ("win", "server", 860, 150, "Windows, AD", "SMB, RPC, LDAP", TGT, None),
        ("nix", "server", 1010, 310, "Linux, Unix, network", "SSH", TGT, None),
        ("db", "db", 1170, 150, "Databases", "their own ports", None, None),
    ],
    "links": [
        L([(218, 216), (488, 216)], PURPLE, "reads what to manage", at=(353, 202), a="vault", b="cpm"),
        L([(488, 246), (218, 246)], PURPLE, "writes the new password", at=(353, 266), a="cpm", b="vault"),
        L([(572, 230), (730, 230)], ORANGE, "verify, change, reconcile", at=(651, 216), a="cpm", b="z_targets"),
    ],
    "legend": None,
}

PSM = {
    "name": "psm", "w": 1320, "h": 420,
    "title": "A PSM session",
    "alt": "The user reaches PSM over RDP on 3389 or through the HTML5 gateway on 443; PSM takes the credential "
           "from the Vault, opens the session to the target with the native protocol and uploads the recording "
           "to the Vault",
    "zones": [
        ("z_users", 30, 64, 220, 326, "Users", GREY, False),
        ("z_psm", 290, 64, 380, 326, "PSM server (RDS, AppLocker)", BLUE, False),
        ("z_targets", 710, 64, 280, 326, "Targets", GREEN, False),
        ("z_vault", 1030, 64, 260, 326, "Vault network", PURPLE, False),
    ],
    "nodes": [
        ("user", "pc", 140, 230, "User", "never sees the password", None, "1"),
        ("psm", "server", 480, 230, "PSM", "connection components", None, "2"),
        ("target", "server", 850, 230, "Target", "RDP, SSH, web, tools", TGT, "4"),
        ("vault", "safe", 1160, 230, "Vault", "credential, recordings", None, "3"),
    ],
    "links": [
        L([(178, 230), (444, 230)], BLUE, "RDP 3389, or HTML5 443", a="user", b="psm"),
        L([(516, 230), (812, 230)], GREEN, "native protocol", a="psm", b="target"),
        L([(480, 184), (480, 118), (1160, 118), (1160, 184)], PURPLE, "takes the credential, uploads the recording: TCP 1858", at=(820, 123)),
    ],
    "legend": None,
}

DIAGRAMS = [ARCH, VAULT, DR, PVWA, CPM, PSM]


if __name__ == "__main__":
    write_all(DIAGRAMS)
