"""Reusable Tkinter building blocks shared by every screen.

Nothing here knows about the database or about controllers - these are only
widgets: cards, form fields, date / time pickers, star rating, data table,
sidebar layout and dialogs."""
import calendar
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

from utils.config import AppConfig
from utils.theme import Colors, Fonts, ICONS, configure_tree_tags, insert_row


# ------------------------------------------------------------------ helpers
def show_result(result, parent=None, success=True):
    """Show a Result in a message box. Returns result.ok so callers can write
    `if show_result(controller.cancel_booking(id), self): self.refresh()`."""
    if result.ok:
        if success and result.message:
            messagebox.showinfo("Success", result.message, parent=parent)
    else:
        messagebox.showerror("Cannot continue", result.message, parent=parent)
    return result.ok


def confirm(title, message, parent=None):
    return messagebox.askyesno(title, message, parent=parent)


def stars_text(value):
    """4 -> '★★★★☆'  (blank-safe)."""
    count = max(0, min(5, int(round(float(value or 0)))))
    return ICONS["star"] * count + ICONS["star_empty"] * (5 - count)


def default_booking_slot():
    """A sensible default for the booking form: one hour from now, rounded up to 5 minutes."""
    slot = datetime.now() + timedelta(hours=1)
    slot += timedelta(minutes=(5 - slot.minute % 5) % 5)
    return slot.strftime("%Y-%m-%d"), slot.strftime("%H:%M")


def driver_text(row):
    return row.get("driver_name") or "Not assigned"


# ------------------------------------------------------------------ simple containers
class Card(ttk.Frame):
    """A dark rounded-look panel."""

    def __init__(self, parent, padding=20, **kwargs):
        super().__init__(parent, style="Card.TFrame", padding=padding, **kwargs)


class PageHeader(ttk.Frame):
    def __init__(self, parent, title, subtitle=""):
        super().__init__(parent)
        ttk.Label(self, text=title, style="Title.TLabel").pack(anchor="w")
        if subtitle:
            ttk.Label(self, text=subtitle, style="Muted.TLabel").pack(anchor="w", pady=(2, 0))


class InlineMessage(tk.Label):
    """A line of red (error) or green (success) text inside a form."""

    def __init__(self, parent, bg=Colors.CARD, wraplength=440):
        super().__init__(parent, text="", bg=bg, fg=Colors.ERROR, font=Fonts.BODY,
                         wraplength=wraplength, justify="left", anchor="w")

    def show(self, text, ok=False):
        self.config(text=text, fg=Colors.SUCCESS if ok else Colors.ERROR)

    def clear(self):
        self.config(text="")


class StatCard(tk.Frame):
    """Dashboard number card with a coloured accent bar."""

    def __init__(self, parent, title, icon="", value="0", accent=Colors.PRIMARY):
        super().__init__(parent, bg=Colors.CARD)
        tk.Frame(self, bg=accent, width=5).pack(side="left", fill="y")
        body = tk.Frame(self, bg=Colors.CARD)
        body.pack(side="left", fill="both", expand=True, padx=16, pady=14)
        top = tk.Frame(body, bg=Colors.CARD)
        top.pack(fill="x")
        tk.Label(top, text=icon, bg=Colors.CARD, fg=accent, font=Fonts.SUBHEADING).pack(side="left")
        tk.Label(top, text=f" {title}", bg=Colors.CARD, fg=Colors.TEXT_MUTED,
                 font=Fonts.BODY).pack(side="left")
        self.value_label = tk.Label(body, text=str(value), bg=Colors.CARD, fg=accent,
                                    font=Fonts.STAT, anchor="w")
        self.value_label.pack(fill="x")

    def set(self, value):
        self.value_label.config(text=str(value))


class Badge(tk.Label):
    """Small coloured status pill (text only)."""

    def __init__(self, parent, text="", colour=Colors.PRIMARY, bg=Colors.CARD, font=Fonts.SUBHEADING):
        super().__init__(parent, text=text, bg=bg, fg=colour, font=font)

    def set(self, text, colour):
        self.config(text=text, fg=colour)


# ------------------------------------------------------------------ form fields
class FormField(ttk.Frame):
    """Label + entry (+ optional hint). Use .get() / .set() / .clear()."""

    def __init__(self, parent, label, show="", hint="", width=34, card=True, state="normal"):
        super().__init__(parent, style="Card.TFrame" if card else "TFrame")
        ttk.Label(self, text=label, style="Card.TLabel" if card else "Muted.TLabel",
                  font=Fonts.SMALL).pack(anchor="w")
        self.var = tk.StringVar()
        self.entry = ttk.Entry(self, textvariable=self.var, show=show, width=width, state=state)
        self.entry.pack(fill="x", pady=(4, 0))
        if hint:
            ttk.Label(self, text=hint, style="CardMuted.TLabel" if card else "Muted.TLabel",
                      font=Fonts.SMALL, wraplength=360).pack(anchor="w", pady=(3, 0))

    def get(self):
        return self.var.get()

    def set(self, value):
        self.var.set(value or "")

    def clear(self):
        self.var.set("")

    def focus(self):
        self.entry.focus_set()


class PasswordField(FormField):
    """FormField that hides the text, with a 'Show password' tick box."""

    def __init__(self, parent, label="Password", hint="", width=34, card=True):
        super().__init__(parent, label, show="\u2022", hint=hint, width=width, card=card)
        self._shown = tk.BooleanVar(value=False)
        ttk.Checkbutton(self, text="Show password", variable=self._shown,
                        style="Card.TCheckbutton" if card else "TCheckbutton",
                        command=self._toggle).pack(anchor="w", pady=(4, 0))

    def _toggle(self):
        self.entry.config(show="" if self._shown.get() else "\u2022")


class CalendarPopup(tk.Toplevel):
    """Small month calendar. Past days and days beyond the booking window are disabled."""

    def __init__(self, anchor, selected_text, on_pick):
        super().__init__(anchor)
        self.overrideredirect(True)
        self.configure(bg=Colors.PRIMARY, padx=1, pady=1)          # 1px gold border
        self.on_pick = on_pick
        self.today = date.today()
        self.last = self.today + timedelta(days=AppConfig.MAX_BOOKING_DAYS_AHEAD)
        try:
            self.selected = datetime.strptime(selected_text.strip(), "%Y-%m-%d").date()
        except ValueError:
            self.selected = None
        base = self.selected if self.selected and self.today <= self.selected <= self.last else self.today
        self.year, self.month = base.year, base.month
        self.inner = tk.Frame(self, bg=Colors.CARD, padx=12, pady=10)
        self.inner.pack()
        self._render()
        self.update_idletasks()
        self.geometry(f"+{anchor.winfo_rootx()}+{anchor.winfo_rooty() + anchor.winfo_height() + 4}")
        self.bind("<Escape>", lambda _e: self.destroy())
        self.after(60, self._grab)

    def _grab(self):
        try:
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            pass

    def _shift(self, step):
        self.month += step
        if self.month == 0:
            self.month, self.year = 12, self.year - 1
        elif self.month == 13:
            self.month, self.year = 1, self.year + 1
        self._render()

    def _pick(self, day):
        self.on_pick(date(self.year, self.month, day))
        self.destroy()

    def _button(self, parent, text, command, state="normal", **options):
        return tk.Button(parent, text=text, command=command, state=state, relief="flat", bd=0,
                         highlightthickness=0, font=Fonts.BODY, cursor="hand2", bg=options.pop("bg", Colors.INPUT),
                         fg=options.pop("fg", Colors.TEXT), activebackground=Colors.PRIMARY,
                         activeforeground=Colors.ON_PRIMARY, disabledforeground=Colors.DISABLED,
                         **options)

    def _render(self):
        for child in self.inner.winfo_children():
            child.destroy()
        head = tk.Frame(self.inner, bg=Colors.CARD)
        head.pack(fill="x", pady=(0, 8))
        can_back = (self.year, self.month) > (self.today.year, self.today.month)
        can_next = (self.year, self.month) < (self.last.year, self.last.month)
        self._button(head, "\u25C0", lambda: self._shift(-1), "normal" if can_back else "disabled",
                     width=3).pack(side="left")
        tk.Label(head, text=f"{calendar.month_name[self.month]} {self.year}", bg=Colors.CARD,
                 fg=Colors.PRIMARY, font=Fonts.SUBHEADING, width=16).pack(side="left", expand=True)
        self._button(head, "\u25B6", lambda: self._shift(1), "normal" if can_next else "disabled",
                     width=3).pack(side="left")
        self._button(head, "\u2715", self.destroy, width=3).pack(side="left", padx=(8, 0))

        grid = tk.Frame(self.inner, bg=Colors.CARD)
        grid.pack()
        for column, name in enumerate(("Su", "Mo", "Tu", "We", "Th", "Fr", "Sa")):
            tk.Label(grid, text=name, bg=Colors.CARD, fg=Colors.TEXT_MUTED,
                     font=Fonts.SMALL, width=4).grid(row=0, column=column, pady=(0, 4))
        weeks = calendar.Calendar(firstweekday=6).monthdayscalendar(self.year, self.month)
        for row, week in enumerate(weeks, start=1):
            for column, day in enumerate(week):
                if day == 0:
                    continue
                current = date(self.year, self.month, day)
                allowed = self.today <= current <= self.last
                chosen = current == self.selected
                self._button(
                    grid, str(day), lambda d=day: self._pick(d), "normal" if allowed else "disabled",
                    width=4, bg=Colors.PRIMARY if chosen else Colors.CARD,
                    fg=Colors.ON_PRIMARY if chosen else (Colors.PRIMARY if current == self.today
                                                         else Colors.TEXT),
                ).grid(row=row, column=column, padx=1, pady=1)


class DatePicker(ttk.Frame):
    """Editable date entry (YYYY-MM-DD) with a calendar button."""

    def __init__(self, parent, label="Date", card=True):
        super().__init__(parent, style="Card.TFrame" if card else "TFrame")
        ttk.Label(self, text=label, style="Card.TLabel" if card else "Muted.TLabel",
                  font=Fonts.SMALL).pack(anchor="w")
        row = ttk.Frame(self, style="Card.TFrame" if card else "TFrame")
        row.pack(fill="x", pady=(4, 0))
        self.var = tk.StringVar()
        self.entry = ttk.Entry(row, textvariable=self.var, width=14)
        self.entry.pack(side="left")
        ttk.Button(row, text="\U0001F4C5", style="Secondary.TButton", padding=(10, 5),
                   command=self._open).pack(side="left", padx=(8, 0))
        ttk.Label(row, text="YYYY-MM-DD", style="CardMuted.TLabel" if card else "Muted.TLabel",
                  font=Fonts.SMALL).pack(side="left", padx=(10, 0))

    def _open(self):
        CalendarPopup(self.entry, self.var.get(), lambda d: self.var.set(d.strftime("%Y-%m-%d")))

    def get(self):
        return self.var.get().strip()

    def set(self, value):
        self.var.set(value or "")


class TimePicker(ttk.Frame):
    """Hour : minute spin boxes (24-hour clock). get() returns 'HH:MM'."""

    def __init__(self, parent, label="Time", card=True):
        super().__init__(parent, style="Card.TFrame" if card else "TFrame")
        bg = "Card.TFrame" if card else "TFrame"
        ttk.Label(self, text=label, style="Card.TLabel" if card else "Muted.TLabel",
                  font=Fonts.SMALL).pack(anchor="w")
        row = ttk.Frame(self, style=bg)
        row.pack(fill="x", pady=(4, 0))
        self.hour, self.minute = tk.StringVar(value="09"), tk.StringVar(value="00")
        ttk.Spinbox(row, from_=0, to=23, wrap=True, width=4, format="%02.0f",
                    textvariable=self.hour).pack(side="left")
        ttk.Label(row, text=" : ", style="Card.TLabel" if card else "TLabel",
                  font=Fonts.SUBHEADING).pack(side="left")
        ttk.Spinbox(row, from_=0, to=59, wrap=True, width=4, format="%02.0f",
                    textvariable=self.minute).pack(side="left")
        ttk.Label(row, text="24-hour", style="CardMuted.TLabel" if card else "Muted.TLabel",
                  font=Fonts.SMALL).pack(side="left", padx=(10, 0))

    def get(self):
        hour, minute = self.hour.get().strip(), self.minute.get().strip()
        if hour.isdigit() and minute.isdigit():
            return f"{int(hour):02d}:{int(minute):02d}"
        return f"{hour}:{minute}"

    def set(self, value):
        if value and ":" in value:
            hour, minute = value.split(":")[:2]
            self.hour.set(hour.zfill(2))
            self.minute.set(minute.zfill(2))


class StarRating(tk.Frame):
    """Five clickable stars. .get() -> 0..5, .set(n), .reset()."""
    CAPTIONS = {0: "Click a star to rate", 1: "Poor", 2: "Fair", 3: "Good", 4: "Very good",
                5: "Excellent"}

    def __init__(self, parent, bg=Colors.CARD):
        super().__init__(parent, bg=bg)
        self.value = 0
        row = tk.Frame(self, bg=bg)
        row.pack(anchor="w")
        self.stars = []
        for index in range(5):
            star = tk.Label(row, text=ICONS["star_empty"], font=Fonts.STARS, bg=bg,
                            fg=Colors.PRIMARY, cursor="hand2")
            star.pack(side="left", padx=2)
            star.bind("<Enter>", lambda _e, n=index + 1: self._paint(n))
            star.bind("<Leave>", lambda _e: self._paint(self.value))
            star.bind("<Button-1>", lambda _e, n=index + 1: self.set(n))
            self.stars.append(star)
        self.caption = tk.Label(self, text=self.CAPTIONS[0], bg=bg, fg=Colors.TEXT_MUTED,
                                font=Fonts.SMALL)
        self.caption.pack(anchor="w")

    def _paint(self, count):
        for index, star in enumerate(self.stars):
            star.config(text=ICONS["star"] if index < count else ICONS["star_empty"])
        self.caption.config(text=self.CAPTIONS[count])

    def get(self):
        return self.value

    def set(self, value):
        self.value = max(0, min(5, int(value)))
        self._paint(self.value)

    def reset(self):
        self.set(0)


def styled_text(parent, height=4, width=40):
    """A multi-line text box in the black / gold theme."""
    return tk.Text(parent, height=height, width=width, bg=Colors.INPUT, fg=Colors.TEXT,
                   insertbackground=Colors.PRIMARY, relief="flat", font=Fonts.BODY, wrap="word",
                   highlightthickness=1, highlightbackground=Colors.BORDER,
                   highlightcolor=Colors.PRIMARY, padx=8, pady=6)


# ------------------------------------------------------------------ table + search
class DataTable(ttk.Frame):
    """ttk.Treeview with scrollbar, alternating rows and a 'no records' message.

    columns   : list of (key, heading, width) or (key, heading, width, anchor)
    id_key    : dictionary key that is unique per row (used as the row id)
    status_key: dictionary key whose text is coloured as a status
    formatters: {column key: function(row_dict) -> text}
    on_select : function(row_dict or None), called when the selection changes
    """

    def __init__(self, parent, columns, id_key, height=10, status_key=None, formatters=None,
                 on_select=None, on_double_click=None, empty_text="No records found."):
        super().__init__(parent)
        self.id_key, self.status_key = id_key, status_key
        self.formatters, self.on_select = formatters or {}, on_select
        self.keys = [column[0] for column in columns]
        self.base_widths = {column[0]: column[2] for column in columns}
        self._last_width = 0
        self.rows = {}
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(self, columns=self.keys, show="headings", height=height,
                                 selectmode="browse")
        configure_tree_tags(self.tree)
        for column in columns:
            key, heading, width, *rest = column
            anchor = rest[0] if rest else "w"
            self.tree.heading(key, text=heading, anchor=anchor)
            self.tree.column(key, width=width, minwidth=40, anchor=anchor, stretch=True)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.empty_label = tk.Label(self.tree, text=empty_text, bg=Colors.ROW_EVEN,
                                    fg=Colors.TEXT_MUTED, font=Fonts.BODY)

        self.tree.bind("<Configure>", self._fit_columns)
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._selection_changed(), add="+")
        if on_double_click:
            self.tree.bind("<Double-1>", lambda e: self._double_click(e, on_double_click))

    def _fit_columns(self, event):
        """ttk does not shrink columns when the table is narrower than their total
        width (text would be cut off), so scale them down ourselves."""
        if event.width < 120 or event.width == self._last_width:
            return
        self._last_width = event.width
        total = sum(self.base_widths.values())
        scale = min(1.0, event.width / total)
        for key, width in self.base_widths.items():
            self.tree.column(key, width=max(40, int(width * scale)))

    def _cell(self, key, row):
        if key in self.formatters:
            return self.formatters[key](row)
        value = row.get(key)
        return "-" if value is None or value == "" else value

    def load(self, rows):
        previous = self.selected_id()
        self.tree.delete(*self.tree.get_children())
        self.tree.base_tags.clear()
        self.rows = {}
        for index, row in enumerate(rows):
            iid = str(row[self.id_key])
            self.rows[iid] = row
            insert_row(self.tree, iid, [self._cell(key, row) for key in self.keys], index,
                       row.get(self.status_key) if self.status_key else None)
        if rows:
            self.empty_label.place_forget()
        else:
            self.empty_label.place(relx=0.5, rely=0.5, anchor="center")
        if previous in self.rows:
            self.tree.selection_set(previous)
        else:
            self._selection_changed()

    def selected_id(self):
        selection = self.tree.selection()
        return selection[0] if selection else None

    def selected(self):
        return self.rows.get(self.selected_id())

    def select(self, row_id):
        row_id = str(row_id)
        if row_id in self.rows:
            self.tree.selection_set(row_id)
            self.tree.see(row_id)

    def _selection_changed(self):
        if self.on_select:
            self.on_select(self.selected())

    def _double_click(self, event, callback):
        if self.tree.identify_row(event.y):
            callback(self.selected())


class SearchBar(ttk.Frame):
    """Search box (+ optional filter combo). Calls on_change() 300 ms after typing stops."""

    def __init__(self, parent, on_change, filter_values=None, filter_label="Status",
                 placeholder="Search..."):
        super().__init__(parent)
        self.on_change, self._job = on_change, None
        ttk.Label(self, text=ICONS["search"], style="Heading.TLabel").pack(side="left", padx=(0, 6))
        self.var = tk.StringVar()
        entry = ttk.Entry(self, textvariable=self.var, width=34)
        entry.pack(side="left")
        self.var.trace_add("write", lambda *_: self._schedule())
        ttk.Label(self, text=placeholder, style="Muted.TLabel",
                  font=Fonts.SMALL).pack(side="left", padx=(10, 0))
        self.filter_var = tk.StringVar(value=filter_values[0] if filter_values else "")
        if filter_values:
            ttk.Label(self, text=f"   {filter_label}:", style="Muted.TLabel").pack(side="left")
            combo = ttk.Combobox(self, textvariable=self.filter_var, values=filter_values,
                                 state="readonly", width=14)
            combo.pack(side="left", padx=(6, 0))
            combo.bind("<<ComboboxSelected>>", lambda _e: self.on_change())

    def _schedule(self):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(300, self.on_change)

    @property
    def text(self):
        return self.var.get().strip()

    @property
    def filter(self):
        return self.filter_var.get()


# ------------------------------------------------------------------ dashboard layout
class Sidebar(ttk.Frame):
    def __init__(self, parent, role, user_name, pages, on_select, on_logout):
        super().__init__(parent, style="Sidebar.TFrame", width=250)
        self.pack_propagate(False)
        ttk.Label(self, text=f"{ICONS['taxi']}  Golden Cab",
                  style="SidebarTitle.TLabel").pack(anchor="w", padx=22, pady=(26, 2))
        ttk.Label(self, text=f"{role} Portal", style="Sidebar.TLabel").pack(anchor="w", padx=24)

        chip = tk.Frame(self, bg=Colors.CARD)
        chip.pack(fill="x", padx=14, pady=(20, 18))
        tk.Label(chip, text=ICONS["profile"], bg=Colors.CARD, fg=Colors.PRIMARY,
                 font=Fonts.HEADING).pack(side="left", padx=(12, 8), pady=12)
        tk.Label(chip, text=user_name, bg=Colors.CARD, fg=Colors.TEXT, font=Fonts.SUBHEADING,
                 anchor="w", wraplength=150, justify="left").pack(side="left", fill="x", expand=True)

        self.buttons = {}
        for key, label, icon in pages:
            button = ttk.Button(self, text=f"{icon}   {label}", style="Sidebar.TButton",
                                command=lambda k=key: on_select(k))
            button.pack(fill="x", padx=10, pady=2)
            self.buttons[key] = button
        ttk.Button(self, text=f"{ICONS['logout']}   Logout", style="Sidebar.TButton",
                   command=on_logout).pack(side="bottom", fill="x", padx=10, pady=16)

    def set_active(self, key):
        for name, button in self.buttons.items():
            button.configure(style="SidebarActive.TButton" if name == key else "Sidebar.TButton")


class DashboardFrame(ttk.Frame):
    """Sidebar on the left and a stack of pages on the right. A subclass fills
    self.pages[key] and implements on_page_shown(key) to (re)load data."""

    def __init__(self, parent, app, role, user_name, pages):
        super().__init__(parent)
        self.app = app
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self.sidebar = Sidebar(self, role, user_name, pages, self.show_page, self._logout)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.content = ttk.Frame(self)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.rowconfigure(0, weight=1)
        self.content.columnconfigure(0, weight=1)
        self.pages = {}
        for key, _label, _icon in pages:
            page = ttk.Frame(self.content, padding=(30, 26))
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page
        self.current_page = None

    def show_page(self, key, **options):
        self.current_page = key
        self.pages[key].tkraise()
        self.sidebar.set_active(key)
        self.on_page_shown(key, **options)

    def on_page_shown(self, key, **options):
        pass

    def _logout(self):
        if confirm("Logout", "Do you really want to log out?", self):
            self.app.logout()


# ------------------------------------------------------------------ dialogs
class BaseDialog(tk.Toplevel):
    """Modal pop-up window in the theme. Build widgets in self.body, then call finish()."""

    def __init__(self, parent, title):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=Colors.CARD)
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.body = Card(self, padding=26)
        self.body.pack(fill="both", expand=True)
        self.bind("<Escape>", lambda _e: self.destroy())

    def finish(self):
        self.update_idletasks()
        top = self.master.winfo_toplevel()
        x = top.winfo_rootx() + (top.winfo_width() - self.winfo_width()) // 2
        y = top.winfo_rooty() + (top.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        try:
            self.wait_visibility()
            self.grab_set()
        except tk.TclError:
            pass
        self.focus_set()
