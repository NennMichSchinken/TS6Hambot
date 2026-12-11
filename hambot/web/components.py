"""
Page /components (admin only, not in the menu): all building blocks of the pages with their rules, as a living
reference. New pages only use these parts, then everything fits together.
"""

from .layout import li
from .widgets import picker_entry


def entry(name, rule, ctrl):
    return (f"<div class='entry bs-line'><div class=txt><b>{name}</b><small>{rule}</small></div>"
            f"<div class=ctrl>{ctrl}</div></div>")


def part(title, content):
    return f"<section class='panel flat'><div class=ph><h2>{title}</h2></div><div class=entries>{content}</div></section>"


def selection(name, css_class, label):
    options = "".join(f"<option>{t}</option>" for t in ("Lobby", "A very long channel name to try it out", "AFK"))
    return f"<select class='dd {css_class}' name={name} aria-label='{label}'>{options}</select>"


class ComponentsPages:
    def components_page(self, data):
        buttons = part("Buttons",
                       entry("Primary", "Height 36 px, 16 px inside. At most one per area, for the next step.",
                             f"<button class='btn primary'>Save</button><button class='btn primary'>Next{li('right')}</button>")
                       + entry("Normal", "For everything else. Icon 16 px with 8 px gap, left or right.",
                               f"<button class=btn>{li('plus')}Rank</button><button class=btn>Change</button>")
                       + entry("Quiet", "Back, Cancel, Discard. No border.", "<button class='btn quiet'>Cancel</button>")
                       + entry("Danger", "Red, a light red background on hover. Deleting asks first.",
                               "<button class='btn quiet danger'>Remove</button><button class='btn danger'>Delete</button>")
                       + entry("Icon only", ("32 × 32 px, always with a label for screen readers. A tooltip only where the icon leaves open "
                                     "what happens. ⋮ opens a menu."),
                               f"<button class='ibtn without' aria-label=More>{li('dots')}</button>"
                               f"<button class=ibtn aria-label=Close>{li('x')}</button>")
                       + entry("Disabled", "Half opacity. Next to it it says why.",
                               f"<button class='btn primary' disabled>Next{li('right')}</button>"))
        sample = [[{"key": n.lower(), "name": n, "default": n == "Guest"} for n in st]
                  for st in (["Admin"], ["Moderator"], ["Minecraft", "Valheim", "Rust"], ["Member"], ["Guest"])]
        choice = part("Choice",
                    entry("Dropdown S · M · L", ("Fixed width 140, 200 (default) or 280 px. Never grows, long entries end with …. "
                          "More than 10 entries get a search field."), selection("a", "s", "Size S")
                          + selection("b", "", "Size M") + selection("c", "l", "Size L"))
                    + entry("Dropdown in a form", "Full width of the column, at most 320 px.",
                            f"<div class='u-w260'>{selection('d', 'full', 'In a form')}</div>")
                    + entry("Segments", "2 to 6 short options that should be seen at a glance.",
                            "<div class=seg><a href='#' aria-current=page>Single</a><a href='#'>All</a></div>")
                    + entry("Switch", "On or off. Always on the right of the row.",
                            "<label class=toggle_switch><input type=checkbox checked aria-label=Example><span class=track></span></label>")
                    + entry("Chips", "Several at once. Green means picked, no tick, the width stays.",
                            "<div class=lchips><label class=lchip><input type=checkbox name=l value=m checked>Member</label>"
                            "<label class=lchip><input type=checkbox name=l value=g>Guest</label></div>")
                    + picker_entry("p", "Groups with power", sample, 1, lowest=0, label="Who may join",
                                   note="A tick brings the stronger groups along, the list stays open.", everyone="Open for all.")
                    + entry("Stepper", "Small numbers, only the number. Empty means ∞ (no limit).",
                            "<span class=stepper><button type=button data-step=-1 aria-label=Less>−</button>"
                            "<input type=text inputmode=numeric value=4 aria-label=Number placeholder=∞>"
                            "<button type=button data-step=1 aria-label=More>+</button></span>"))
        hints = part("Hints and status",
                        entry("Plain sentence", "At the top of a page: what applies right now, in one sentence.",
                              f"<div class='sentence u-mw420'>{li('info')}<p>Only <b>Admin and Member</b> may "
                              f"join, everyone may talk.</p></div>")
                        + entry("Hint box", "Always says what to do next.",
                                "<p class='warn-box u-m0 u-mw360'>Warning with the next step.</p>")
                        + entry("Pill and dot", "Short state next to a name.",
                                "<span class=pill>later</span><span class='pill ok'>on</span><span class='pill warn'>missing</span>"
                                "<span class='state good'><span class=dot></span>in TeamSpeak</span>"))
        load = part("Loading",
                     entry("Skeleton", "Shaped like the real content, fixed labels stay real.",
                           "<div class='u-w260 u-flex u-gap10 u-ai-center'><span class='sk plate'></span>"
                           "<div class='u-flex1 u-flex u-column u-gap7'><span class='sk bw-70'>"
                           "</span><span class='sk bw-40 hpx-8'></span></div></div>")
                     + entry("Progress", "For anything over 3 seconds: what is happening and how far along.",
                             "<div class='prog u-w260'><i class='bw-40'></i></div>"))
        form = (f"<form data-draft method=get action='/components' class=stack>{buttons}{choice}{hints}{load}</form>")
        return ("<p class=hint>Every page is built only from these parts. Change something here and the save bar shows up at "
                "the bottom: it counts changed fields, not clicks.</p>" + form)
