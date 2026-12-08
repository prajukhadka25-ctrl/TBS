"""VIEW - driver dashboard.

The view only calls these DriverController methods (each returns a Result):
    profile()   data: full_name, username, phone_number, license_number,
                      availability_status, avg_rating, rating_count
    stats()     data: assigned, upcoming, completed
    trips()     data: list of booking dicts (this driver's trips only)
    update_trip_status(booking_id, new_status)     'In Progress' or 'Completed'
"""
import tkinter as tk
from tkinter import ttk

from utils.theme import Colors, Fonts, ICONS, STATUS_COLOURS
from views.components import (Badge, Card, DashboardFrame, DataTable, PageHeader, StatCard, confirm,
                              show_result, stars_text)

ACTIVE = ("Assigned", "In Progress")


class DriverView(DashboardFrame):
    PAGES = [("dashboard", "Dashboard", ICONS["dashboard"]), ("trips", "My Trips", ICONS["trips"])]

    def __init__(self, parent, app, controller):
        self.controller = controller
        profile = controller.profile()
        self.profile = profile.data if profile.ok else {}
        super().__init__(parent, app, "Driver", self.profile.get("full_name", "Driver"), self.PAGES)
        self._build_dashboard(self.pages["dashboard"])
        self._build_trips(self.pages["trips"])
        self.show_page("dashboard")

    # ================================================================ pages
    def _build_dashboard(self, page):
        page.columnconfigure(0, weight=1)
        page.rowconfigure(4, weight=1)
        first_name = (self.profile.get("full_name") or "Driver").split()[0]
        PageHeader(page, f"Welcome, {first_name}", "Your availability, trips and rating at a glance.").grid(
            row=0, column=0, sticky="w")

        info = ttk.Frame(page)
        info.grid(row=1, column=0, sticky="ew", pady=(18, 14))
        for column in range(3):
            info.columnconfigure(column, weight=1, uniform="i")
        status_card = Card(info, padding=16)
        status_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        ttk.Label(status_card, text=f"{ICONS['trips']}  Current availability", style="CardMuted.TLabel").pack(anchor="w")
        self.status_badge = Badge(status_card, "-", Colors.PRIMARY, font=(Fonts.FAMILY, 22, "bold"))
        self.status_badge.pack(anchor="w", pady=(6, 0))
        ttk.Label(status_card, text="Changed automatically when trips start and finish.",
                  style="CardMuted.TLabel", font=Fonts.SMALL, wraplength=240).pack(anchor="w", pady=(4, 0))

        rating_card = Card(info, padding=16)
        rating_card.grid(row=0, column=1, sticky="nsew", padx=(0, 14))
        ttk.Label(rating_card, text=f"{ICONS['star']}  Customer rating", style="CardMuted.TLabel").pack(anchor="w")
        self.rating_value = Badge(rating_card, "-", Colors.PRIMARY, font=(Fonts.FAMILY, 22, "bold"))
        self.rating_value.pack(anchor="w", pady=(6, 0))
        self.rating_detail = ttk.Label(rating_card, text="", style="CardMuted.TLabel")
        self.rating_detail.pack(anchor="w")

        profile_card = Card(info, padding=16)
        profile_card.grid(row=0, column=2, sticky="nsew")
        ttk.Label(profile_card, text=f"{ICONS['profile']}  My details", style="CardSub.TLabel").pack(anchor="w")
        p = self.profile
        for label, value in (("Username", p.get("username")), ("Phone", p.get("phone_number")),
                             ("License", p.get("license_number"))):
            row = ttk.Frame(profile_card, style="Card.TFrame")
            row.pack(fill="x", pady=(4, 0))
            ttk.Label(row, text=f"{label}:", style="CardMuted.TLabel", width=9).pack(side="left")
            ttk.Label(row, text=value or "-", style="Card.TLabel").pack(side="left")

        cards = ttk.Frame(page)
        cards.grid(row=2, column=0, sticky="ew", pady=(0, 18))
        for column in range(3):
            cards.columnconfigure(column, weight=1, uniform="s")
        self.stat_assigned = StatCard(cards, "Assigned trips", ICONS["trips"], accent=Colors.INFO)
        self.stat_upcoming = StatCard(cards, "Upcoming trips", ICONS["bookings"], accent=Colors.WARNING)
        self.stat_completed = StatCard(cards, "Completed trips", ICONS["star"], accent=Colors.SUCCESS)
        for column, card in enumerate((self.stat_assigned, self.stat_upcoming, self.stat_completed)):
            card.grid(row=0, column=column, sticky="nsew", padx=(0, 14 if column < 2 else 0))

        ttk.Label(page, text="Next trips", style="Heading.TLabel").grid(row=3, column=0, sticky="w", pady=(0, 8))
        self.next_table = DataTable(
            page, [("booking_id", "ID", 50), ("customer_name", "Customer", 140), ("pickup_location", "Pickup", 160),
                   ("dropoff_location", "Drop-off", 160), ("booking_date", "Date", 95),
                   ("booking_time", "Time", 60), ("booking_status", "Status", 95)],
            "booking_id", status_key="booking_status", height=6, empty_text="No upcoming trips assigned.")
        self.next_table.grid(row=4, column=0, sticky="nsew")

    def _build_trips(self, page):
        page.columnconfigure(0, weight=1)
        page.rowconfigure(2, weight=1)
        PageHeader(page, "My Trips", "Select a trip to see its details and update its status.").grid(
            row=0, column=0, sticky="w")
        bar = ttk.Frame(page)
        bar.grid(row=1, column=0, sticky="ew", pady=(16, 12))
        self.btn_start = ttk.Button(bar, text="Start Trip", style="Primary.TButton", command=self._start)
        self.btn_finish = ttk.Button(bar, text="Complete Trip", style="Primary.TButton", command=self._complete)
        self.btn_start.pack(side="left", padx=(0, 10))
        self.btn_finish.pack(side="left")
        ttk.Button(bar, text=f"{ICONS['refresh']}  Refresh", style="Secondary.TButton",
                   command=self.refresh_all).pack(side="right")

        self.trips_table = DataTable(
            page, [("booking_id", "ID", 50), ("customer_name", "Customer", 130), ("customer_phone", "Phone", 100),
                   ("pickup_location", "Pickup", 140), ("dropoff_location", "Drop-off", 140),
                   ("booking_date", "Date", 90), ("booking_time", "Time", 55), ("booking_status", "Status", 95)],
            "booking_id", status_key="booking_status", height=8, on_select=self._trip_selected,
            empty_text="No trips have been assigned to you yet.")
        self.trips_table.grid(row=2, column=0, sticky="nsew")

        details = Card(page, padding=16)
        details.grid(row=3, column=0, sticky="ew", pady=(14, 0))
        ttk.Label(details, text="Trip details", style="CardHeading.TLabel").grid(row=0, column=0, columnspan=6, sticky="w")
        self.detail_labels = {}
        fields = [("Booking #", "booking_id"), ("Status", "booking_status"), ("Date", "booking_date"),
                  ("Customer", "customer_name"), ("Phone", "customer_phone"), ("Time", "booking_time"),
                  ("Email", "customer_email"), ("Pickup", "pickup_location"), ("Drop-off", "dropoff_location")]
        for index, (label, key) in enumerate(fields):
            row, col = divmod(index, 3)
            ttk.Label(details, text=f"{label}:", style="CardMuted.TLabel").grid(
                row=row + 1, column=col * 2, sticky="w", padx=(0, 8), pady=3)
            value = tk.Label(details, text="-", bg=Colors.CARD, fg=Colors.TEXT, font=Fonts.BODY, anchor="w")
            value.grid(row=row + 1, column=col * 2 + 1, sticky="w", padx=(0, 28), pady=3)
            self.detail_labels[key] = value
        self._trip_selected(None)

    # ================================================================ data
    def on_page_shown(self, key, **options):
        self.refresh_all()

    def refresh_all(self):
        profile = self.controller.profile()
        if profile.ok:
            self.profile = profile.data
            status = profile.data["availability_status"]
            self.status_badge.set(status, STATUS_COLOURS.get(status, Colors.PRIMARY))
            if profile.data["rating_count"]:
                self.rating_value.set(f"{profile.data['avg_rating']:.1f} / 5", Colors.PRIMARY)
                self.rating_detail.config(text=f"{stars_text(profile.data['avg_rating'])}  "
                                               f"({profile.data['rating_count']} ratings)")
            else:
                self.rating_value.set("No ratings", Colors.TEXT_MUTED)
                self.rating_detail.config(text="Ratings appear after completed trips.")
        stats = self.controller.stats()
        if stats.ok:
            self.stat_assigned.set(stats.data["assigned"])
            self.stat_upcoming.set(stats.data["upcoming"])
            self.stat_completed.set(stats.data["completed"])
        trips = self.controller.trips()
        if not trips.ok:
            show_result(trips, self)
            return
        self.trips_table.load(trips.data)
        self.next_table.load([t for t in trips.data if t["booking_status"] in ACTIVE][:6])

    # ================================================================ trip actions
    def _trip_selected(self, row):
        for key, label in self.detail_labels.items():
            value = row.get(key) if row else None
            label.config(text="-" if value in (None, "") else str(value))
        self.btn_start.state(["!disabled"] if row and row["booking_status"] == "Assigned" else ["disabled"])
        self.btn_finish.state(["!disabled"] if row and row["booking_status"] == "In Progress" else ["disabled"])

    def _change(self, new_status, question):
        row = self.trips_table.selected()
        if row and confirm("Update trip", question.format(id=row["booking_id"]), self):
            if show_result(self.controller.update_trip_status(row["booking_id"], new_status), self):
                self.refresh_all()

    def _start(self):
        self._change("In Progress", "Start trip #{id} now?")

    def _complete(self):
        self._change("Completed", "Mark trip #{id} as completed?")
