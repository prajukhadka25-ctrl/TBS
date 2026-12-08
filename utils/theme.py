"""Black & golden-yellow theme used by every window.

apply_theme(root) must be called once, right after creating the Tk root.
Views then use the style names defined here (e.g. style="Primary.TButton").
"""
from tkinter import ttk


class Colors:
    BG = "#111111"            # main background
    SIDEBAR = "#191919"
    CARD = "#222222"
    INPUT = "#2B2B2B"
    BORDER = "#3A3A3A"
    PRIMARY = "#F4C430"       # golden yellow
    PRIMARY_HOVER = "#FFD95A"
    SECONDARY = "#D4A017"     # darker gold
    TEXT = "#FFFFFF"
    TEXT_MUTED = "#BDBDBD"
    ON_PRIMARY = "#111111"    # text drawn on top of gold
    SUCCESS = "#2ECC71"
    ERROR = "#E74C3C"
    INFO = "#3498DB"
    WARNING = "#E67E22"
    DISABLED = "#555555"
    ROW_EVEN = "#1E1E1E"      # alternating table rows
    ROW_ODD = "#292929"


class Fonts:
    FAMILY = "Segoe UI"
    TITLE = (FAMILY, 24, "bold")
    HEADING = (FAMILY, 16, "bold")
    SUBHEADING = (FAMILY, 12, "bold")
    BODY = (FAMILY, 10)
    SMALL = (FAMILY, 9)
    BUTTON = (FAMILY, 10, "bold")
    TABLE_HEADING = (FAMILY, 10, "bold")
    STAT = (FAMILY, 28, "bold")
    STARS = (FAMILY, 26)


# Simple text icons (work on every platform without image files)
ICONS = {
    "taxi": "\U0001F695", "dashboard": "\u25A6", "book": "\u271A", "bookings": "\u2630",
    "trips": "\U0001F697", "drivers": "\U0001F9D1", "customers": "\U0001F465",
    "ratings": "\u2605", "logout": "\u23FB", "search": "\u2315", "refresh": "\u21BB",
    "star": "\u2605", "star_empty": "\u2606", "profile": "\u263A",
}

# Colour used for status text in tables
STATUS_COLOURS = {
    "Pending": Colors.PRIMARY, "Assigned": Colors.INFO, "In Progress": Colors.WARNING,
    "Completed": Colors.SUCCESS, "Cancelled": Colors.ERROR,
    "Available": Colors.SUCCESS, "Not Available": Colors.ERROR,
}


def apply_theme(root):
    """Configure every ttk widget style used in the project."""
    c, f = Colors, Fonts
    root.configure(bg=c.BG)
    style = ttk.Style(root)
    style.theme_use("clam")                      # the only built-in theme that is fully colourable
    style.configure(".", background=c.BG, foreground=c.TEXT, font=f.BODY,
                    bordercolor=c.BORDER, troughcolor=c.CARD)

    # ---- frames
    style.configure("TFrame", background=c.BG)
    style.configure("Sidebar.TFrame", background=c.SIDEBAR)
    style.configure("Card.TFrame", background=c.CARD)

    # ---- labels
    labels = {
        "TLabel": dict(background=c.BG, foreground=c.TEXT),
        "Muted.TLabel": dict(background=c.BG, foreground=c.TEXT_MUTED),
        "Title.TLabel": dict(background=c.BG, foreground=c.PRIMARY, font=f.TITLE),
        "Heading.TLabel": dict(background=c.BG, foreground=c.TEXT, font=f.HEADING),
        "Success.TLabel": dict(background=c.BG, foreground=c.SUCCESS),
        "Error.TLabel": dict(background=c.BG, foreground=c.ERROR),
        "Card.TLabel": dict(background=c.CARD, foreground=c.TEXT),
        "CardMuted.TLabel": dict(background=c.CARD, foreground=c.TEXT_MUTED),
        "CardHeading.TLabel": dict(background=c.CARD, foreground=c.PRIMARY, font=f.HEADING),
        "CardSub.TLabel": dict(background=c.CARD, foreground=c.TEXT, font=f.SUBHEADING),
        "CardError.TLabel": dict(background=c.CARD, foreground=c.ERROR),
        "Stat.TLabel": dict(background=c.CARD, foreground=c.PRIMARY, font=f.STAT),
        "Sidebar.TLabel": dict(background=c.SIDEBAR, foreground=c.TEXT_MUTED),
        "SidebarTitle.TLabel": dict(background=c.SIDEBAR, foreground=c.PRIMARY, font=f.HEADING),
    }
    for name, options in labels.items():
        style.configure(name, **options)

    # ---- buttons
    def button(name, bg, fg, hover, pressed=None, **extra):
        options = dict(background=bg, foreground=fg, font=f.BUTTON, borderwidth=0,
                       relief="flat", padding=(16, 8), focuscolor=bg)
        options.update(extra)                    # extra (e.g. padding, anchor) overrides defaults
        style.configure(name, **options)
        style.map(name,
                  background=[("disabled", c.DISABLED), ("pressed", pressed or hover),
                              ("active", hover)],
                  foreground=[("disabled", "#999999")])

    button("Primary.TButton", c.PRIMARY, c.ON_PRIMARY, c.PRIMARY_HOVER, c.SECONDARY)
    button("Secondary.TButton", c.INPUT, c.PRIMARY, c.BORDER)
    button("Danger.TButton", c.ERROR, c.TEXT, "#FF6B5B", "#C0392B")
    button("Link.TButton", c.BG, c.PRIMARY, c.BG, c.BG, padding=(0, 2))
    button("CardLink.TButton", c.CARD, c.PRIMARY, c.CARD, c.CARD, padding=(0, 2))
    button("Sidebar.TButton", c.SIDEBAR, c.TEXT_MUTED, c.CARD, c.CARD,
           anchor="w", padding=(22, 13))
    button("SidebarActive.TButton", c.CARD, c.PRIMARY, c.CARD, c.CARD,
           anchor="w", padding=(22, 13))
    style.map("Link.TButton", foreground=[("active", c.PRIMARY_HOVER)])
    style.map("CardLink.TButton", foreground=[("active", c.PRIMARY_HOVER)])
    style.map("Sidebar.TButton", foreground=[("active", c.PRIMARY)])

    # ---- inputs
    style.configure("TEntry", fieldbackground=c.INPUT, foreground=c.TEXT, insertcolor=c.PRIMARY,
                    bordercolor=c.BORDER, lightcolor=c.INPUT, darkcolor=c.INPUT, padding=8)
    style.map("TEntry",
              bordercolor=[("focus", c.PRIMARY)], lightcolor=[("focus", c.PRIMARY)],
              darkcolor=[("focus", c.PRIMARY)],
              fieldbackground=[("disabled", c.CARD)], foreground=[("disabled", c.TEXT_MUTED)])

    style.configure("TCombobox", fieldbackground=c.INPUT, background=c.INPUT, foreground=c.TEXT,
                    arrowcolor=c.PRIMARY, bordercolor=c.BORDER, lightcolor=c.INPUT,
                    darkcolor=c.INPUT, padding=6)
    style.map("TCombobox",
              fieldbackground=[("readonly", c.INPUT)], foreground=[("readonly", c.TEXT)],
              selectbackground=[("readonly", c.INPUT)], selectforeground=[("readonly", c.TEXT)],
              bordercolor=[("focus", c.PRIMARY)], background=[("active", c.BORDER)])
    root.option_add("*TCombobox*Listbox.background", c.INPUT)
    root.option_add("*TCombobox*Listbox.foreground", c.TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", c.PRIMARY)
    root.option_add("*TCombobox*Listbox.selectForeground", c.ON_PRIMARY)
    root.option_add("*TCombobox*Listbox.font", f.BODY)

    style.configure("TSpinbox", fieldbackground=c.INPUT, background=c.INPUT, foreground=c.TEXT,
                    arrowcolor=c.PRIMARY, bordercolor=c.BORDER, lightcolor=c.INPUT,
                    darkcolor=c.INPUT, insertcolor=c.PRIMARY, padding=6)
    style.map("TSpinbox", bordercolor=[("focus", c.PRIMARY)], background=[("active", c.BORDER)])

    for name, bg in (("TCheckbutton", c.BG), ("Card.TCheckbutton", c.CARD)):
        style.configure(name, background=bg, foreground=c.TEXT_MUTED, indicatorcolor=c.INPUT,
                        focuscolor=bg)
        style.map(name, background=[("active", bg)], foreground=[("active", c.TEXT)],
                  indicatorcolor=[("selected", c.PRIMARY)])

    # ---- tables
    style.configure("Treeview", background=c.ROW_EVEN, fieldbackground=c.ROW_EVEN,
                    foreground=c.TEXT, rowheight=32, borderwidth=0, font=f.BODY)
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])   # remove outer border
    style.map("Treeview", background=[("selected", c.SECONDARY)],
              foreground=[("selected", c.ON_PRIMARY)])
    style.configure("Treeview.Heading", background=c.PRIMARY, foreground=c.ON_PRIMARY,
                    font=f.TABLE_HEADING, relief="flat", padding=(8, 8))
    style.map("Treeview.Heading", background=[("active", c.PRIMARY_HOVER)])

    style.configure("Vertical.TScrollbar", background=c.BORDER, troughcolor=c.CARD,
                    arrowcolor=c.PRIMARY, bordercolor=c.CARD, lightcolor=c.BORDER, darkcolor=c.BORDER)
    style.map("Vertical.TScrollbar", background=[("active", c.SECONDARY)])
    style.configure("Horizontal.TScrollbar", background=c.BORDER, troughcolor=c.CARD,
                    arrowcolor=c.PRIMARY, bordercolor=c.CARD, lightcolor=c.BORDER, darkcolor=c.BORDER)
    style.configure("TSeparator", background=c.BORDER)

    style.configure("TNotebook", background=c.BG, borderwidth=0)
    style.configure("TNotebook.Tab", background=c.CARD, foreground=c.TEXT_MUTED,
                    padding=(18, 9), font=f.BUTTON)
    style.map("TNotebook.Tab", background=[("selected", c.PRIMARY)],
              foreground=[("selected", c.ON_PRIMARY)])


# ------------------------------------------------------------ table helpers
# Only these statuses tint a whole table row (keeps tables calm and readable).
ROW_TINT_STATUSES = ("Cancelled", "Not Available")


def configure_tree_tags(tree):
    """Give a ttk.Treeview alternating row colours, red text for Cancelled / Not Available
    rows and a gold selection highlight. Insert rows with insert_row() so the tags are applied."""
    tree.tag_configure("even", background=Colors.ROW_EVEN)
    tree.tag_configure("odd", background=Colors.ROW_ODD)
    for status in ROW_TINT_STATUSES:
        tree.tag_configure(_status_tag(status), foreground=STATUS_COLOURS[status])
    tree.tag_configure("picked", background=Colors.SECONDARY, foreground=Colors.ON_PRIMARY)
    tree.base_tags = {}

    def highlight(_event=None):
        # Row tags can hide the style's selection colour, so selection is drawn by a tag too.
        chosen = set(tree.selection())
        for item in tree.get_children():
            tree.item(item, tags=("picked",) if item in chosen else tree.base_tags.get(item, ()))

    tree.bind("<<TreeviewSelect>>", highlight, add="+")


def insert_row(tree, iid, values, index, status=None):
    """Insert one row with alternating background (index = row number) and,
    optionally, a coloured status."""
    tags = ["odd" if index % 2 else "even"]
    if status in ROW_TINT_STATUSES:
        tags.append(_status_tag(status))
    tree.base_tags[str(iid)] = tuple(tags)
    tree.insert("", "end", iid=str(iid), values=values, tags=tags)


def _status_tag(status):
    return "status_" + status.lower().replace(" ", "_")
