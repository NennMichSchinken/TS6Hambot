"""
Building blocks as HTML helpers: entries (text left, control right), fields below their label, switches, steppers,
dropdowns, chips and the side drawer on the right. Look in static/style.css, behavior in static/script.js. Rules:
switches, steppers and dropdowns sit right of the text, text fields below their label. Side drawer = edit something
existing, dialog in the middle = create or confirm with 1 to 3 fields.
"""

import html
import json
import re
import urllib.parse

from .layout import e, li, hidden
from ..i18n import tr

# A visible field (input, select, textarea), hidden fields do not count.
FIELD = re.compile(r"<(?:input|select|textarea)\b(?![^>]*type=['\"]?hidden)")


def named(title, content):
    """Screen readers need a name for every field. If the control is exactly one field without its own name, it gets
    the title of its line as aria-label (the bold text next to it is no <label> and would not be read with it)."""
    if len(FIELD.findall(content)) != 1 or "aria-label" in content:
        return content
    name = e(html.unescape(re.sub(r"<[^>]+>", "", str(title))).strip())   # title is HTML already
    return FIELD.sub(lambda m: f"{m.group(0)} aria-label='{name}'", content, count=1) if name else content


def entry(title, note="", ctrl=""):
    """Text left, control right. If the control does not fit next to it, it moves below."""
    small = f"<small>{note}</small>" if note else ""
    return f"<div class=entry><div class=txt><b>{title}</b>{small}</div><div class=ctrl>{named(title, ctrl)}</div></div>"


def nested(title, note, content):
    """Label on top, below it in full width (text fields, chips, lists)."""
    small = f"<small>{note}</small>" if note else ""
    return (f"<div class='entry more'><div class=txt><b>{title}</b>{small}</div>"
            f"<div class=nested>{named(title, content)}</div></div>")


def toggle_switch(name, on, label, value=""):
    w = f" value='{e(value)}'" if value else ""
    return (f"<label class=toggle_switch><input type=checkbox name={name}{w}{' checked' if on else ''} "
            f"aria-label='{e(label)}'><span class=track></span></label>")


def sect(symbol, title, note, content):
    """Card of a permission page: title and explanation, next to it (wide) or below it (narrow) the settings."""
    return (f"<section class='panel flat sect'><div class=ch>{li(symbol)}<div><h2>{title}</h2><p>{note}</p></div></div>"
            f"<div class=entries>{content}</div></section>")


def switch_entry(name, title, note, on, value="1"):
    """Switch with a title and a short explanation. The whole row can be clicked."""
    return (f"<label class=entry><span class=txt><b>{title}</b><small>{note}</small></span><span class=ctrl>"
            f"<span class=toggle_switch><input type=checkbox role=switch name={name} value='{e(value)}'{' checked' if on else ''} "
            f"aria-label='{title}'><span class=track></span></span></span></label>")


def picker_entry(name, title, levels, now, lowest, label, note, nobody="", everyone="", power=None, locked=False):
    """
    Groups to tick, from the hierarchy (levels: lists of groups, strongest first): a tick brings the stronger ones along.
    now: weakest level that may (-1 = nobody), lowest: up to this level nobody can be taken out (-1 = all can). The real
    field is a <select>, the script puts its own list on top (script.js, data-picker). Every option sends the keys of all
    groups that may, “-” means nobody; …_previous says what was chosen before. note, nobody, everyone: text below the
    title. power: permission_value function for the number in the explanation.
    """
    def keys(i):
        return " ".join(g["key"] for st in levels[:i + 1] for g in st) if i >= 0 else "-"

    options = "" if lowest >= 0 and now >= 0 else f"<option value='-'{' selected' if now < 0 else ''}>{tr('Nobody')}</option>"
    for i, st in enumerate(levels):
        names = [[g["name"], bool(g["default"])] for g in st]
        options += (f"<option value='{keys(i)}'{' selected' if i == now else ''} data-groups='{e(json.dumps(names))}'"
                    f"{f' data-power={power(st[0])}' if power else ''}>{e(', '.join(g['name'] for x in levels[:i + 1] for g in x))}</option>")
    text = nobody if now < 0 and nobody else everyone if everyone and now == len(levels) - 1 else note
    return (f"<div class='entry wrap'><div class=txt><b>{title}</b><small data-who>{text}</small></div><div class=ctrl>"
            f"<select class='dd-plain' data-picker name={name} data-lowest={lowest} data-note='{e(html.unescape(note))}' "
            f"data-nobody='{e(html.unescape(nobody))}' data-everyone='{e(html.unescape(everyone))}' aria-label='{e(html.unescape(label))}'"
            f"{' disabled' if locked else ''}>{options}</select>{hidden(**{name + '_previous': keys(now)})}</div></div>")


def stepper(name, value, label, blank="0"):
    """Small number with − and +. blank: what an empty field means (placeholder)."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return (f"<span class=stepper><button type=button data-step=-1 aria-label='{tr('Less')}'>−</button>"
            f"<input type=text inputmode=decimal name={name} value='{e(value)}' placeholder='{e(blank)}' "
            f"aria-label='{e(label)}'><button type=button data-step=1 aria-label='{tr('More')}'>+</button></span>")


def dd(name, options, current, label, css_class=""):
    """Dropdown (the script builds its own button). options: [(value, text)]."""
    parts = "".join(f"<option value='{e(w)}'{' selected' if str(w) == str(current) else ''}>{e(t)}</option>"
                    for w, t in options)
    return f"<select class='dd {css_class}' name={name} aria-label='{e(label)}'>{parts}</select>"


def chips(name, options, chosen):
    """Multiple choice as chips (the checkbox stays for the form). options: [(value, text)]."""
    chosen = {str(g).strip().lower() for g in chosen or []}
    return "<div class=lchips>" + "".join(
        f"<label class=lchip><input type=checkbox name={name} value='{e(w)}'"
        f"{' checked' if str(w).strip().lower() in chosen else ''}>{e(t)}</label>" for w, t in options) + "</div>"


def open_param(path):
    """Which side drawer should be open (?open=…), for calls without script."""
    return (urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).get("open") or [""])[0]


def drawer_link(path, target, text, css_class="btn"):
    """Link that opens the side drawer target. Without script it loads the page with the drawer open."""
    separator = "&" if "?" in path else "?"
    return f"<a class='{css_class}' href='{e(path)}{separator}open={e(target)}' data-drawer='{e(target)}'>{text}</a>"


def tray(sid, ic, title, content, opened=False, action="/settings", fields=None, button=None, footer=None,
              flat=True, close_link=""):
    """
    Side drawer on the right. With action the content is in a form, Save submits it. footer: own buttons instead of
    Cancel and Save. to_link: where Close leads without script.
    """
    close_text = tr("Close")
    closing = (f"<a class='ibtn without' href='{e(close_link)}' data-drawer-close aria-label='{close_text}'>{li('x')}</a>" if close_link else
          f"<button type=button class='ibtn without' data-drawer-close aria-label='{close_text}'>{li('x')}</button>")
    if footer is None:
        footer = (f"<button type=button class='btn quiet' data-drawer-close>{tr('Cancel')}</button>"
                f"<button class='btn primary'>{button or tr('Save')}</button>")
    body = (f"<div class='sk-content{' flat' if flat else ''}'>{content}</div>"
             + (f"<div class=sk-footer>{footer}</div>" if footer else ""))
    if action:
        body = f"<form method=post action='{e(action)}' class=sk-form>{hidden(**(fields or {}))}{body}</form>"
    return (f"<section class=tray id='{e(sid)}'{'' if opened else ' hidden'} aria-label='{e(title)}'>"
            f"<div class=sk-head><span class=fico>{ic}</span><h2>{e(title)}</h2>{closing}</div>{body}</section>")


def page_tabs(path, active, items):
    """Tabs at the top below the title, each with its own address (?view=…), without anchor. items: [(value, text)]."""
    if not items:
        return ""
    left = "".join(f"<a href='{path}{'?view=' + w if w else ''}'{' aria-current=page' if w == active else ''}>{e(t)}</a>"
                    for w, t in items)
    return f"<nav class='seg page_tabs' aria-label='{tr('View')}'>{left}</nav>"
