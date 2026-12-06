"""Linien-Icons der Themenseiten (24 × 24, Strich in currentColor, wie die Icons der Karte in site/index.html).

Die Seiten binden die verwendeten Icons als SVG-Sprite in die Seite ein (kein Bild, kein Skript; mit der
Content-Security-Policy der Seiten verträglich). Namen stehen in config/stadt.json → themen.liste[].symbol und
straenge[].symbol.
"""
from html import escape as e

SYMBOLE = {
    # Themen
    "bauen": '<path d="M2.5 21h19M4 21v-9l5.5-5 5.5 5v9M8 21v-4.5h3V21"/><circle cx="18.5" cy="9.5" r="3"/>'
             '<path d="M18.5 12.5V21"/>',
    "menschen": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.5-3.6 3.2-6 6.5-6s6 2.4 6.5 6"/>'
                '<path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18.5 14.6c1.8.9 3 2.7 3.2 5.4"/>',
    "stadt": '<path d="M2 21h20M3.5 21V11l4-4 4 4v10M11.5 21V9.5l5-5 5 5V21"/><path d="M6.5 21v-3h2v3M15 13h3v3h-3z"/>',
    "muenzen": '<ellipse cx="9" cy="6.5" rx="6" ry="2.5"/><path d="M3 6.5v4c0 1.4 2.7 2.5 6 2.5s6-1.1 6-2.5v-4"/>'
               '<path d="M3 10.5v4c0 1.4 2.7 2.5 6 2.5"/><circle cx="16.5" cy="16.5" r="4.5"/>'
               '<path d="M18.2 14.9a2.3 2.3 0 1 0 0 3.2M14.4 16h2.6M14.4 17.2h2.6"/>',
    "flamme": '<path d="M12 21c-3.9 0-7-2.8-7-6.6 0-2.6 1.4-4.6 3-6.2.3 1.6 1.2 2.6 2.2 3C10 7.6 11.5 5 14 3c.4 3.2 2.3 '
              '4.7 3.6 6.5 1 1.3 1.4 2.7 1.4 4.3 0 4-3.1 7.2-7 7.2z"/><path d="M12 21c-1.7 0-3-1.3-3-3 0-1.6 1.1-2.6 '
              '2-3.5.3 1 .9 1.5 1.6 1.7.2-1.5 1-2.6 1.9-3.2.4 1.6 1.5 2.7 1.5 4.5 0 2-1.7 3.5-4 3.5z"/>',
    "themen": '<rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/>'
              '<rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/>',
    # Stränge
    "plan": '<path d="M3 6.5 9 4l6 2.5L21 4v13.5L15 20l-6-2.5L3 20z"/><path d="M9 4v13.5M15 6.5V20"/>',
    "blatt": '<path d="M5 19.5C5 11 10.5 5.5 20 4.5c-.4 9.6-6 15-14.5 15"/><path d="M5 19.5c3-4.3 6.3-7.3 10.5-9.5"/>',
    "strasse": '<path d="M8.5 3 4 21M15.5 3 20 21"/><path d="M12 4v2.5M12 10v3M12 17v3"/>',
    "gebaeude": '<rect x="5" y="3" width="14" height="18" rx="1"/>'
                '<path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2M11 21v-3h2v3"/>',
    "weitere": '<circle cx="12" cy="12" r="9"/><path d="M8 12h.01M12 12h.01M16 12h.01"/>',
    "drachen": '<path d="M15 2.5 21 8.5 15 17 9 8.5z"/><path d="M15 2.5V17M9 8.5h12"/>'
               '<path d="M15 17c-1 2-3 2.2-4.5 1.2S7.5 17 6 18.5 3.5 21 3 21.5"/>',
    "herz": '<path d="M12 20s-7.5-4.5-7.5-10a4.3 4.3 0 0 1 7.5-2.8A4.3 4.3 0 0 1 19.5 10c0 5.5-7.5 10-7.5 10z"/>',
    "ball": '<circle cx="12" cy="12" r="9"/><path d="m12 7.5 4 2.9-1.5 4.7h-5L8 10.4z"/>'
            '<path d="M12 7.5V3.2M16 10.4l4.2-1.3M14.5 15.1l2.6 3.6M9.5 15.1l-2.6 3.6M8 10.4 3.8 9.1"/>',
    "ort": '<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "kirschen": '<circle cx="7.5" cy="16.5" r="3.5"/><circle cx="16.5" cy="17.5" r="3.5"/>'
                '<path d="M8.5 13.2C9.5 9 12 5.5 16 3.5M16.2 14c-.3-4-.7-7.5-.2-10.5"/>'
                '<path d="M16 3.5c1.8.3 3.5 1.4 4.5 3-1.8.4-3.4 0-4.5-1"/>',
    "beleg": '<path d="M14 3H6.5A2.5 2.5 0 0 0 4 5.5v13A2.5 2.5 0 0 0 6.5 21h11a2.5 2.5 0 0 0 2.5-2.5V9z"/>'
             '<path d="M14 3v6h6M14.5 12.3a3 3 0 1 0 0 4.4M8.5 13.6h4M8.5 15.4h4"/>',
    "geldboerse": '<path d="M4 7.5V18a2 2 0 0 0 2 2h13a1 1 0 0 0 1-1v-3M4 7.5A2.5 2.5 0 0 1 6.5 5H18v2.5"/>'
                  '<path d="M4 7.5h15a1 1 0 0 1 1 1V11M15 11h6v5h-6a2.5 2.5 0 0 1 0-5z"/>',
    "quittung": '<path d="M6 3h12v18l-2-1.5-2 1.5-2-1.5-2 1.5-2-1.5L6 21z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "werk": '<path d="M2 21h20M3.5 21V10l5 3v-3l5 3v-3l5 3V4h2.5v17"/><path d="M7 17h2M12 17h2"/>',
    "schild": '<path d="M12 3 4.5 6v5.5c0 4.6 3.1 8.2 7.5 9.5 4.4-1.3 7.5-4.9 7.5-9.5V6z"/><path d="m9 12 2 2 4-4"/>',
}


def icon(name, klasse="icon"):
    """Verweis auf ein Icon des Sprites; leer, wenn der Name fehlt oder unbekannt ist."""
    if name not in SYMBOLE:
        return ""
    return f'<svg class="{e(klasse)}" aria-hidden="true" focusable="false"><use href="#sym-{e(name)}"/></svg>'


def sprite(namen):
    """Unsichtbares SVG mit den genannten Icons (bekannte Namen, ohne Wiederholung, in der gegebenen Reihenfolge)."""
    teile = "".join(f'<symbol id="sym-{e(n)}" viewBox="0 0 24 24">{SYMBOLE[n]}</symbol>'
                    for n in dict.fromkeys(namen) if n in SYMBOLE)
    return f'    <svg class="sprite" aria-hidden="true" width="0" height="0">{teile}</svg>' if teile else ""
