"""Rendu HTML du tableau de bord (fonctions pures : données -> HTML)."""
from html import escape

INDIGO, GREEN, AMBER, RED, TEAL, GRAY = "#4f46e5", "#16a34a", "#d97706", "#dc2626", "#0d9488", "#6b7280"
TINT = {INDIGO: "#eef2ff", GREEN: "#dcfce7", AMBER: "#fef3c7", RED: "#fee2e2", TEAL: "#ccfbf1", GRAY: "#f3f4f6"}
CARD = ("background:#fff;border:1px solid #e5e7eb;border-radius:14px;"
        "box-shadow:0 1px 3px rgba(0,0,0,.06);padding:16px 18px;box-sizing:border-box;")
MOVE_STYLE = {
    'loan': ("Emprunt", AMBER), 'return': ("Retour", GREEN), 'sale': ("Vente", INDIGO),
    'receipt': ("Réception", TEAL), 'other': ("Autre", GRAY),
}


def _n(value):
    return f"{value:g}"


def badge(label, color):
    return (f'<span style="display:inline-block;padding:2px 10px;border-radius:999px;font-size:11px;'
            f'font-weight:600;background:{TINT[color]};color:{color};">{escape(label)}</span>')


def card(icon, color, value, label, hint=""):
    hint_html = (f'<div style="font-size:12px;color:#6b7280;margin-top:3px;">{escape(hint)}</div>'
                 if hint else "")
    return (
        f'<div style="{CARD}flex:1 1 180px;min-width:170px;">'
        f'<table style="border:0;width:100%;"><tr>'
        f'<td style="width:56px;vertical-align:middle;border:0;">'
        f'<div style="width:44px;height:44px;border-radius:12px;background:{TINT[color]};color:{color};'
        f'text-align:center;line-height:44px;font-size:20px;"><i class="fa {icon}"></i></div></td>'
        f'<td style="vertical-align:middle;border:0;">'
        f'<div style="font-size:28px;font-weight:700;line-height:1.1;color:#111827;">{escape(value)}</div>'
        f'<div style="font-size:11px;letter-spacing:.05em;text-transform:uppercase;color:#6b7280;">{escape(label)}</div>'
        f'{hint_html}</td></tr></table></div>'
    )


def panel(title, icon, body, basis=420):
    return (
        f'<div style="{CARD}flex:1 1 {basis}px;min-width:300px;">'
        f'<div style="font-size:15px;font-weight:600;color:#111827;margin-bottom:12px;">'
        f'<i class="fa {icon}" style="color:#6b7280;margin-right:8px;"></i>{escape(title)}</div>{body}</div>'
    )


def row(*blocks):
    return '<div style="display:flex;flex-wrap:wrap;gap:16px;margin-bottom:16px;">' + "".join(blocks) + '</div>'


def empty(text):
    return f'<div style="color:#9ca3af;font-size:13px;padding:18px 0;text-align:center;">{escape(text)}</div>'


def chart(days):
    """days : [{'label', 'loan', 'return', 'sale'}] -> barres CSS sur 7 jours."""
    series = (('loan', AMBER, "Emprunts"), ('return', GREEN, "Retours"), ('sale', INDIGO, "Ventes"))
    max_v = max([d[k] for d in days for k, _c, _l in series] + [1])
    cols = ""
    for d in days:
        bars = ""
        for key, color, label in series:
            v = d[key]
            h = max(int(v / max_v * 110), 4) if v else 0
            bars += (f'<div title="{escape(label)} : {_n(v)}" style="width:14px;height:{h}px;'
                     f'background:{color};border-radius:4px 4px 0 0;"></div>')
        cols += (f'<div style="flex:1;text-align:center;">'
                 f'<div style="height:120px;display:flex;align-items:flex-end;justify-content:center;gap:3px;'
                 f'border-bottom:1px solid #e5e7eb;">{bars}</div>'
                 f'<div style="font-size:11px;color:#6b7280;margin-top:6px;">{escape(d["label"])}</div></div>')
    legend = "".join(
        f'<span style="margin-right:14px;font-size:12px;color:#374151;">'
        f'<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{c};'
        f'margin-right:5px;"></span>{escape(l)}</span>' for _k, c, l in series)
    total = sum(d[k] for d in days for k, _c, _l in series)
    if not total:
        return empty("Aucun mouvement de livre sur les 7 derniers jours.")
    return f'<div style="margin-bottom:10px;">{legend}</div><div style="display:flex;gap:6px;">{cols}</div>'


def top_books(items):
    if not items:
        return empty("Aucun emprunt pour le moment.")
    max_c = max(c for _n_, c in items)
    out = ""
    for name, count in items:
        w = int(count / max_c * 100)
        out += (f'<div style="margin-bottom:11px;">'
                f'<div style="font-size:13px;color:#111827;margin-bottom:4px;">{escape(name)}'
                f'<span style="float:right;color:#6b7280;">{count}</span></div>'
                f'<div style="background:#f3f4f6;border-radius:6px;height:8px;">'
                f'<div style="width:{w}%;background:{INDIGO};height:8px;border-radius:6px;"></div></div></div>')
    return out


def late_table(items):
    if not items:
        return empty("Aucun emprunt en retard.")
    th = "text-align:left;font-size:11px;text-transform:uppercase;color:#6b7280;padding:4px 8px;border:0;"
    td = "padding:6px 8px;font-size:13px;border:0;border-top:1px solid #f3f4f6;"
    rows = "".join(
        f'<tr><td style="{td}">{escape(i["ref"])}</td><td style="{td}">{escape(i["partner"])}</td>'
        f'<td style="{td}">{escape(i["book"])}</td>'
        f'<td style="{td}color:{RED};font-weight:600;">{escape(i["due"])}</td></tr>' for i in items)
    return (f'<table style="width:100%;border-collapse:collapse;"><tr><th style="{th}">Réf.</th>'
            f'<th style="{th}">Client</th><th style="{th}">Livre</th><th style="{th}">Retour prévu</th></tr>'
            f'{rows}</table>')


def timeline(items):
    if not items:
        return empty("Aucun mouvement de livre enregistré.")
    td = "padding:9px 8px;font-size:13px;border:0;border-top:1px solid #f3f4f6;vertical-align:middle;"
    rows = ""
    for i in items:
        label, color = MOVE_STYLE.get(i['type'], MOVE_STYLE['other'])
        rows += (
            f'<tr><td style="{td}color:#6b7280;white-space:nowrap;">{escape(i["date"])}</td>'
            f'<td style="{td}">{badge(label, color)}</td>'
            f'<td style="{td}color:#111827;">{escape(i["book"])}</td>'
            f'<td style="{td}color:#374151;">{escape(i["src"])} '
            f'<span style="color:{color};font-weight:700;">→</span> {escape(i["dest"])}</td>'
            f'<td style="{td}color:#6b7280;">{escape(i["picking"])}</td></tr>')
    return f'<table style="width:100%;border-collapse:collapse;">{rows}</table>'


def render_dashboard(data):
    k = data['kpis']
    late_color = RED if k['loans_late'] else GREEN
    header = (
        '<div style="margin-bottom:18px;">'
        '<div style="font-size:24px;font-weight:700;color:#111827;">Tableau de bord Bookstore</div>'
        f'<div style="font-size:13px;color:#6b7280;margin-top:2px;">Mis à jour le {escape(data["updated"])}</div></div>'
    )
    cards = row(
        card("fa-book", INDIGO, _n(k['qty_stock']), "En rayon", f"{k['titles']} titres au catalogue"),
        card("fa-coffee", AMBER, str(k['loans_on_site']), "Lecture sur place", "retour le jour même"),
        card("fa-exchange", TEAL, str(k['loans_take_home']), "À emporter", "retour à une date ultérieure"),
        card("fa-exclamation-triangle", late_color, str(k['loans_late']), "En retard"),
        card("fa-shopping-cart", INDIGO, _n(k['sold_month']), "Vendus ce mois", "ventes caisse (POS)"),
        card("fa-money", GREEN, k['fees_month'], "Frais facturés ce mois"),
    )
    middle = row(
        panel("Mouvements des 7 derniers jours", "fa-bar-chart", chart(data['days']), 520),
        panel("Livres les plus empruntés", "fa-trophy", top_books(data['top_books']), 340),
    )
    history = row(panel("Derniers mouvements de livres", "fa-history", timeline(data['recent']), 700))
    late = row(panel("Emprunts en retard", "fa-clock-o", late_table(data['late']), 700))
    return f'<div style="padding:8px 4px;">{header}{cards}{middle}{history}{late}</div>'
