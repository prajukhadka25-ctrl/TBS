
from tkinter import ttk

from utils.theme import Colors, Fonts, ICONS
from views.components import (BaseDialog, Card, DashboardFrame, DataTable, DatePicker, FormField,
                              InlineMessage, PageHeader, StarRating, StatCard, TimePicker, confirm,
                              default_booking_slot, driver_text, show_result, stars_text,
                              styled_text)

EDITABLE = ("Pending", "Assigned")


def rating_text(row):
    if row.get("rating_value"):
        return stars_text(row["rating_value"])
    return "Not rated" if row["booking_status"] == "Completed" and row.get("driver_id") else "-"


def can_rate(row):
    return bool(row and row["booking_status"] == "Completed" and row.get("driver_id")
                and not row.get("rating_value"))


class EditBookingDialog(BaseDialog):
    """Pop-up to change pickup / drop-off / date / time of one booking."""

    def __init__(self, parent, booking, on_save, on_done):
        super().__init__(parent, f"Update Booking #{booking['booking_id']}")
        self.on_save, self.on_done = on_save, on_done
        ttk.Label(self.body, text=f"Update Booking #{booking['booking_id']}",
                  style="CardHeading.TLabel").pack(anchor="w", pady=(0, 14))
        self.pickup = FormField(self.body, "Pickup location", width=42)
        self.dropoff = FormField(self.body, "Drop-off location", width=42)
        self.date = DatePicker(self.body, "Date")
        self.time = TimePicker(self.body, "Time")
        for widget in (self.pickup, self.dropoff, self.date, self.time):
            widget.pack(fill="x", pady=(0, 12))
        self.pickup.set(booking["pickup_location"])
        self.dropoff.set(booking["dropoff_location"])
        self.date.set(booking["booking_date"])
        self.time.set(booking["booking_time"])
        if booking["booking_status"] == "Assigned":
            ttk.Label(self.body, style="CardMuted.TLabel", wraplength=380, font=Fonts.SMALL,
                      text="Your driver's schedule is checked again. If the driver is busy at the "
                           "new time, the administrator will assign another driver.").pack(anchor="w")
        self.message = InlineMessage(self.body, wraplength=380)
        self.message.pack(fill="x", pady=(8, 6))
        row = ttk.Frame(self.body, style="Card.TFrame")
        row.pack(anchor="w")
        ttk.Button(row, text="Save Changes", style="Primary.TButton", command=self._save).pack(side="left")
        ttk.Button(row, text="Cancel", style="Secondary.TButton",
                   command=self.destroy).pack(side="left", padx=(10, 0))
        self.finish()

    def _save(self):
        result = self.on_save(self.pickup.get(), self.dropoff.get(), self.date.get(), self.time.get())
        if result.ok:
            show_result(result, self)
            self.destroy()
            self.on_done()
        else:
            self.message.show(result.message)


class CustomerView(DashboardFrame):
    PAGES = [("dashboard", "Dashboard", ICONS["dashboard"]),
             ("book", "Book a Taxi", ICONS["book"]),
             ("bookings", "My Bookings", ICONS["bookings"]),
             ("rate", "Rate Drivers", ICONS["ratings"])]

    def __init__(self, parent, app, controller):
        self.controller = controller
        profile = controller.profile()
        self.profile = profile.data if profile.ok else {}
        super().__init__(parent, app, "Customer", self.profile.get("full_name", "Customer"), self.PAGES)
        self._build_dashboard(self.pages["dashboard"])
        self._build_book(self.pages["book"])
        self._build_bookings(self.pages["bookings"])
        self._build_rate(self.pages["rate"])
        self.show_page("dashboard")

    # ================================================================ pages
    def _build_dashboard(self, page):
        page.columnconfigure(0, weight=1)
        page.rowconfigure(3, weight=1)
        first_name = (self.profile.get("full_name") or "Customer").split()[0]
        PageHeader(page, f"Welcome back, {first_name}",
                   "Here is an overview of your taxi bookings.").grid(row=0, column=0, sticky="w")

        cards = ttk.Frame(page)
        cards.grid(row=1, column=0, sticky="ew", pady=(18, 18))
        for column, weight in enumerate((1, 1, 1, 2)):
            cards.columnconfigure(column, weight=weight, uniform="c" if weight == 1 else "")
        self.stat_total = StatCard(cards, "Total bookings", ICONS["bookings"])
        self.stat_pending = StatCard(cards, "Pending bookings", ICONS["refresh"], accent=Colors.WARNING)
        self.stat_completed = StatCard(cards, "Completed bookings", ICONS["star"], accent=Colors.SUCCESS)
        for column, card in enumerate((self.stat_total, self.stat_pending, self.stat_completed)):
            card.grid(row=0, column=column, sticky="nsew", padx=(0, 14))
        self._build_profile_card(cards).grid(row=0, column=3, sticky="nsew")

        ttk.Label(page, text="Booking history", style="Heading.TLabel").grid(row=2, column=0,
                                                                            sticky="w", pady=(0, 8))
        self.history_table = DataTable(
            page, self._booking_columns(), "booking_id", status_key="booking_status", height=8,
            formatters={"driver_name": driver_text}, empty_text="You have no bookings yet.")
        self.history_table.grid(row=3, column=0, sticky="nsew")

    def _build_profile_card(self, parent):
        card = Card(parent, padding=14)
        ttk.Label(card, text=f"{ICONS['profile']}  My profile", style="CardSub.TLabel").pack(anchor="w")
        p = self.profile
        for label, value in (("Username", p.get("username")), ("Phone", p.get("phone_number")),
                             ("Email", p.get("email")), ("Address", p.get("address"))):
            row = ttk.Frame(card, style="Card.TFrame")
            row.pack(fill="x", pady=(5, 0))
            ttk.Label(row, text=f"{label}:", style="CardMuted.TLabel", width=9).pack(side="left")
            ttk.Label(row, text=value or "-", style="Card.TLabel", wraplength=230).pack(side="left")
        return card

    def _build_book(self, page):
        PageHeader(page, "Book a Taxi", "Tell us where and when you want to travel.").pack(anchor="w")
        card = Card(page, padding=28)
        card.pack(anchor="w", pady=(18, 0))
        ttk.Label(card, text="Trip details", style="CardHeading.TLabel").pack(anchor="w", pady=(0, 14))
        self.pickup = FormField(card, "Pickup location", width=48)
        self.dropoff = FormField(card, "Drop-off location", width=48)
        self.date = DatePicker(card, "Booking date")
        self.time = TimePicker(card, "Booking time")
        for widget in (self.pickup, self.dropoff, self.date, self.time):
            widget.pack(fill="x", pady=(0, 14))
        ttk.Label(card, style="CardMuted.TLabel", wraplength=440, font=Fonts.SMALL,
                  text="Your booking starts as Pending. An administrator will assign a driver "
                       "and the status will change to Assigned.").pack(anchor="w")
        self.book_message = InlineMessage(card, wraplength=440)
        self.book_message.pack(fill="x", pady=(8, 6))
        row = ttk.Frame(card, style="Card.TFrame")
        row.pack(anchor="w")
        ttk.Button(row, text="Confirm Booking", style="Primary.TButton",
                   command=self._book).pack(side="left")
        ttk.Button(row, text="Clear", style="Secondary.TButton",
                   command=self._reset_book_form).pack(side="left", padx=(10, 0))
        self._reset_book_form()

    def _build_bookings(self, page):
        page.columnconfigure(0, weight=1)
        page.rowconfigure(2, weight=1)
        PageHeader(page, "My Bookings", "Select a booking to update, cancel or rate its driver.").grid(
            row=0, column=0, sticky="w")
        bar = ttk.Frame(page)
        bar.grid(row=1, column=0, sticky="ew", pady=(16, 12))
        self.btn_update = ttk.Button(bar, text="Update Booking", style="Primary.TButton", command=self._update)
        self.btn_cancel = ttk.Button(bar, text="Cancel Booking", style="Danger.TButton", command=self._cancel)
        self.btn_rate = ttk.Button(bar, text=f"{ICONS['star']}  Rate Driver", style="Secondary.TButton",
                                   command=self._go_rate)
        for button in (self.btn_update, self.btn_cancel, self.btn_rate):
            button.pack(side="left", padx=(0, 10))
        ttk.Button(bar, text=f"{ICONS['refresh']}  Refresh", style="Secondary.TButton",
                   command=self.refresh_all).pack(side="right")
        self.bookings_table = DataTable(
            page, self._booking_columns(with_rating=True), "booking_id", status_key="booking_status",
            formatters={"driver_name": driver_text, "rating_value": rating_text},
            on_select=self._booking_selected, empty_text="You have no bookings yet.")
        self.bookings_table.grid(row=2, column=0, sticky="nsew")
        self._booking_selected(None)

    def _build_rate(self, page):
        page.columnconfigure(0, weight=3, uniform="r")
        page.columnconfigure(1, weight=2, uniform="r")
        page.rowconfigure(1, weight=1)
        PageHeader(page, "Rate Your Drivers", "Only completed trips can be rated, once per trip.").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))

        left = Card(page, padding=20)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 14))
        left.columnconfigure(0, weight=1)
        ttk.Label(left, text="1. Choose a completed trip", style="CardSub.TLabel").grid(row=0, column=0, sticky="w")
        self.rate_table = DataTable(
            left, [("booking_id", "ID", 40), ("driver_name", "Driver", 100), ("booking_date", "Date", 85),
                   ("pickup_location", "Pickup", 100), ("dropoff_location", "Drop-off", 110)],
            "booking_id", height=6, on_select=self._rate_selected,
            empty_text="No completed trips waiting for a rating.")
        self.rate_table.grid(row=1, column=0, sticky="ew", pady=(8, 14))
        ttk.Label(left, text="2. Your rating", style="CardSub.TLabel").grid(row=2, column=0, sticky="w")
        self.rate_driver_label = ttk.Label(left, text="Select a trip first.", style="CardMuted.TLabel")
        self.rate_driver_label.grid(row=3, column=0, sticky="w")
        self.stars = StarRating(left)
        self.stars.grid(row=4, column=0, sticky="w", pady=(6, 8))
        ttk.Label(left, text="Feedback (optional, max 500 characters)", style="CardMuted.TLabel",
                  font=Fonts.SMALL).grid(row=5, column=0, sticky="w")
        self.feedback = styled_text(left, height=3)
        self.feedback.grid(row=6, column=0, sticky="ew", pady=(4, 6))
        self.rate_message = InlineMessage(left, wraplength=420)
        self.rate_message.grid(row=7, column=0, sticky="ew")
        self.btn_submit = ttk.Button(left, text="Submit Rating", style="Primary.TButton", command=self._submit_rating)
        self.btn_submit.grid(row=8, column=0, sticky="w", pady=(6, 0))

        right = Card(page, padding=20)
        right.grid(row=1, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        ttk.Label(right, text="Driver ratings", style="CardSub.TLabel").grid(row=0, column=0, sticky="w")
        self.ratings_table = DataTable(
            right, [("full_name", "Driver", 120), ("avg_rating", "Average", 110),
                    ("rating_count", "Ratings", 60, "center")], "driver_id", height=10,
            formatters={"avg_rating": lambda r: f"{r['avg_rating']:.1f}  {stars_text(r['avg_rating'])}"
                        if r["rating_count"] else "No ratings"},
            empty_text="No drivers yet.")
        self.ratings_table.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

    # ================================================================ shared
    @staticmethod
    def _booking_columns(with_rating=False):
        columns = [("booking_id", "ID", 50), ("pickup_location", "Pickup", 150),
                   ("dropoff_location", "Drop-off", 150), ("booking_date", "Date", 95),
                   ("booking_time", "Time", 60), ("driver_name", "Driver", 130),
                   ("booking_status", "Status", 95)]
        if with_rating:
            columns.append(("rating_value", "Rating", 100))
        return columns

    def on_page_shown(self, key, **options):
        self.refresh_all()
        if key == "rate" and options.get("select"):
            self.rate_table.select(options["select"])

    def refresh_all(self):
        stats = self.controller.stats()
        if stats.ok:
            self.stat_total.set(stats.data["total"])
            self.stat_pending.set(stats.data["pending"])
            self.stat_completed.set(stats.data["completed"])
        bookings = self.controller.bookings()
        if not bookings.ok:
            show_result(bookings, self)
            return
        self.history_table.load(bookings.data)
        self.bookings_table.load(bookings.data)
        self.rate_table.load([b for b in bookings.data if can_rate(b)])
        ratings = self.controller.driver_ratings()
        if ratings.ok:
            self.ratings_table.load(ratings.data)

    # ================================================================ booking form
    def _reset_book_form(self):
        self.pickup.clear()
        self.dropoff.clear()
        date_text, time_text = default_booking_slot()
        self.date.set(date_text)
        self.time.set(time_text)
        self.book_message.clear()

    def _book(self):
        self.book_message.clear()
        result = self.controller.book_taxi(self.pickup.get(), self.dropoff.get(),
                                           self.date.get(), self.time.get())
        if not result.ok:
            self.book_message.show(result.message)
            return
        show_result(result, self)
        self._reset_book_form()
        self.show_page("bookings")

    # ================================================================ my bookings
    def _booking_selected(self, row):
        editable = bool(row and row["booking_status"] in EDITABLE)
        self.btn_update.state(["!disabled"] if editable else ["disabled"])
        self.btn_cancel.state(["!disabled"] if editable else ["disabled"])
        self.btn_rate.state(["!disabled"] if can_rate(row) else ["disabled"])

    def _update(self):
        row = self.bookings_table.selected()
        if not row:
            return
        EditBookingDialog(
            self, row,
            lambda pickup, dropoff, d, t: self.controller.update_booking(
                row["booking_id"], pickup, dropoff, d, t),
            self.refresh_all)

    def _cancel(self):
        row = self.bookings_table.selected()
        if row and confirm("Cancel booking",
                           f"Cancel booking #{row['booking_id']} "
                           f"({row['pickup_location']} to {row['dropoff_location']})?\n"
                           "This cannot be undone.", self):
            if show_result(self.controller.cancel_booking(row["booking_id"]), self):
                self.refresh_all()

    def _go_rate(self):
        row = self.bookings_table.selected()
        if can_rate(row):
            self.show_page("rate", select=row["booking_id"])

    # ================================================================ rating
    def _rate_selected(self, row):
        self.rate_message.clear()
        if not row:
            self.rate_driver_label.config(text="Select a trip first.")
            return
        info = next((r for r in self.ratings_table.rows.values() if r["driver_id"] == row["driver_id"]), None)
        extra = (f" - average {info['avg_rating']:.1f} from {info['rating_count']} rating(s)"
                 if info and info["rating_count"] else " - no ratings yet")
        self.rate_driver_label.config(text=f"Driver: {row['driver_name']}{extra}")

    def _submit_rating(self):
        row = self.rate_table.selected()
        if not row:
            self.rate_message.show("Please select a completed trip first.")
            return
        result = self.controller.rate_driver(row["booking_id"], self.stars.get(),
                                             self.feedback.get("1.0", "end").strip())
        if not result.ok:
            self.rate_message.show(result.message)
            return
        show_result(result, self)
        self.stars.reset()
        self.feedback.delete("1.0", "end")
        self.refresh_all()
