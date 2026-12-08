
import tkinter as tk
from tkinter import ttk

from utils.theme import Colors, Fonts, ICONS
from views.components import (BaseDialog, Card, DashboardFrame, DataTable, FormField, InlineMessage,
                              PageHeader, PasswordField, SearchBar, StatCard, confirm, driver_text,
                              show_result, stars_text)

STATUS_FILTER = ["All", "Pending", "Assigned", "In Progress", "Completed", "Cancelled"]


def alert_text(row):
    return "Reassign needed" if row.get("needs_reassignment") else ""


class DriverDialog(BaseDialog):
    """Add a driver, or edit one (when `driver` is given)."""

    def __init__(self, parent, driver, on_save, on_done):
        self.editing = driver is not None
        super().__init__(parent, "Update Driver" if self.editing else "Add Driver")
        self.on_save, self.on_done, self.driver = on_save, on_done, driver
        ttk.Label(self.body, text="Update driver" if self.editing else "Register a new driver",
                  style="CardHeading.TLabel").pack(anchor="w", pady=(0, 14))
        self.name = FormField(self.body, "Full name", width=40)
        self.username = FormField(self.body, "Username (login)", width=40,
                                  state="disabled" if self.editing else "normal")
        self.password = PasswordField(
            self.body, "New password (leave empty to keep the old one)" if self.editing else "Password",
            width=40)
        self.phone = FormField(self.body, "Phone number", width=40)
        self.license = FormField(self.body, "Driving license number", width=40)
        for widget in (self.name, self.username, self.password, self.phone, self.license):
            widget.pack(fill="x", pady=(0, 10))
        self.availability = tk.StringVar(value="Available")
        if self.editing:
            ttk.Label(self.body, text="Availability", style="Card.TLabel", font=Fonts.SMALL).pack(anchor="w")
            ttk.Combobox(self.body, textvariable=self.availability, state="readonly", width=24,
                         values=["Available", "Not Available"]).pack(anchor="w", pady=(4, 2))
            ttk.Label(self.body, style="CardMuted.TLabel", font=Fonts.SMALL, wraplength=380,
                      text=f"Currently: {driver['availability_status']}. 'Assigned' is set "
                           "automatically while the driver has trips.").pack(anchor="w", pady=(0, 6))
            self.name.set(driver["full_name"])
            self.username.entry.config(state="normal")
            self.username.set(driver["username"])
            self.username.entry.config(state="disabled")
            self.phone.set(driver["phone_number"])
            self.license.set(driver["license_number"])
            self.availability.set("Not Available" if driver["availability_status"] == "Not Available"
                                  else "Available")
        self.message = InlineMessage(self.body, wraplength=380)
        self.message.pack(fill="x", pady=(6, 6))
        row = ttk.Frame(self.body, style="Card.TFrame")
        row.pack(anchor="w")
        ttk.Button(row, text="Save Changes" if self.editing else "Register Driver",
                   style="Primary.TButton", command=self._save).pack(side="left")
        ttk.Button(row, text="Cancel", style="Secondary.TButton", command=self.destroy).pack(side="left", padx=(10, 0))
        self.finish()

    def _save(self):
        if self.editing:
            result = self.on_save(self.driver["driver_id"], self.name.get(), self.phone.get(),
                                  self.license.get(), self.password.get(), self.availability.get())
        else:
            result = self.on_save(self.name.get(), self.username.get(), self.password.get(),
                                  self.phone.get(), self.license.get())
        if result.ok:
            show_result(result, self)
            self.destroy()
            self.on_done()
        else:
            self.message.show(result.message)


class AdminView(DashboardFrame):
    PAGES = [("dashboard", "Dashboard", ICONS["dashboard"]), ("bookings", "Manage Bookings", ICONS["bookings"]),
             ("assign", "Assign Drivers", ICONS["trips"]), ("drivers", "Manage Drivers", ICONS["drivers"]),
             ("customers", "Customers", ICONS["customers"]), ("ratings", "Ratings", ICONS["ratings"])]

    def __init__(self, parent, app, controller):
        self.controller = controller
        super().__init__(parent, app, "Administrator", "Administrator", self.PAGES)
        self.assign_options = {}
        self._build_dashboard(self.pages["dashboard"])
        self._build_bookings(self.pages["bookings"])
        self._build_assign(self.pages["assign"])
        self._build_drivers(self.pages["drivers"])
        self._build_customers(self.pages["customers"])
        self._build_ratings(self.pages["ratings"])
        self.show_page("dashboard")

    # ================================================================ pages
    def _build_dashboard(self, page):
        page.columnconfigure(0, weight=1)
        page.rowconfigure(4, weight=1)
        PageHeader(page, "Administrator Dashboard", "Overview of customers, drivers and bookings.").grid(
            row=0, column=0, sticky="w")
        grid = ttk.Frame(page)
        grid.grid(row=1, column=0, sticky="ew", pady=(18, 18))
        for column in range(4):
            grid.columnconfigure(column, weight=1, uniform="a")
        specs = [("total_customers", "Total customers", ICONS["customers"], Colors.PRIMARY),
                 ("total_drivers", "Total drivers", ICONS["drivers"], Colors.PRIMARY),
                 ("total_bookings", "Total bookings", ICONS["bookings"], Colors.PRIMARY),
                 ("pending_bookings", "Pending bookings", ICONS["refresh"], Colors.WARNING),
                 ("completed_bookings", "Completed bookings", ICONS["star"], Colors.SUCCESS),
                 ("available_drivers", "Available drivers", ICONS["trips"], Colors.SUCCESS),
                 ("assigned_drivers", "Assigned drivers", ICONS["trips"], Colors.INFO),
                 ("unavailable_drivers", "Not available drivers", ICONS["trips"], Colors.ERROR)]
        self.stat_cards = {}
        for index, (key, title, icon, accent) in enumerate(specs):
            card = StatCard(grid, title, icon, accent=accent)
            card.grid(row=index // 4, column=index % 4, sticky="nsew", padx=(0, 14 if index % 4 < 3 else 0),
                      pady=(0, 14 if index < 4 else 0))
            self.stat_cards[key] = card
        head = ttk.Frame(page)
        head.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(head, text="Bookings waiting for a driver", style="Heading.TLabel").pack(side="left")
        ttk.Button(head, text="Go to Assign Drivers", style="Primary.TButton",
                   command=lambda: self.show_page("assign")).pack(side="right")
        self.pending_table = DataTable(
            page, [("booking_id", "ID", 50), ("customer_name", "Customer", 140), ("pickup_location", "Pickup", 160),
                   ("dropoff_location", "Drop-off", 160), ("booking_date", "Date", 95), ("booking_time", "Time", 60),
                   ("alert", "Alert", 120)], "booking_id", height=6,
            formatters={"alert": alert_text}, empty_text="No bookings are waiting for a driver.")
        self.pending_table.grid(row=4, column=0, sticky="nsew")

    def _build_bookings(self, page):
        page.columnconfigure(0, weight=1)
        page.rowconfigure(3, weight=1)
        PageHeader(page, "Manage Bookings", "Search and filter every booking.").grid(row=0, column=0, sticky="w")
        self.booking_search = SearchBar(page, self.load_bookings, STATUS_FILTER, "Status",
                                        "booking ID, customer, place or driver")
        self.booking_search.grid(row=1, column=0, sticky="w", pady=(14, 10))
        bar = ttk.Frame(page)
        bar.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        self.btn_goto_assign = ttk.Button(bar, text="Assign Driver", style="Primary.TButton",
                                          command=self._goto_assign)
        self.btn_goto_assign.pack(side="left")
        ttk.Button(bar, text=f"{ICONS['refresh']}  Refresh", style="Secondary.TButton",
                   command=self.load_bookings).pack(side="right")
        self.bookings_table = DataTable(
            page, [("booking_id", "ID", 45), ("customer_name", "Customer", 115), ("customer_phone", "Contact", 95),
                   ("pickup_location", "Pickup", 115), ("dropoff_location", "Drop-off", 115),
                   ("booking_date", "Date", 88), ("booking_time", "Time", 50), ("driver_name", "Driver", 110),
                   ("booking_status", "Status", 85), ("alert", "Alert", 105)],
            "booking_id", status_key="booking_status",
            formatters={"driver_name": driver_text, "alert": alert_text},
            on_select=lambda row: self.btn_goto_assign.state(
                ["!disabled"] if row and row["booking_status"] == "Pending" else ["disabled"]))
        self.bookings_table.grid(row=3, column=0, sticky="nsew")
        self.btn_goto_assign.state(["disabled"])

    def _build_assign(self, page):
        page.columnconfigure(0, weight=1, uniform="as")
        page.columnconfigure(1, weight=1, uniform="as")
        page.rowconfigure(1, weight=1)
        PageHeader(page, "Assign Drivers", "Pick a pending booking, then a driver who is free for that time.").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))
        left = Card(page, padding=18)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 14))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)
        ttk.Label(left, text="1. Pending bookings", style="CardSub.TLabel").grid(row=0, column=0, sticky="w")
        self.assign_bookings = DataTable(
            left, [("booking_id", "ID", 40), ("customer_name", "Customer", 95), ("booking_date", "Date", 88),
                   ("booking_time", "Time", 48), ("alert", "Alert", 125)],
            "booking_id", on_select=self._assign_booking_selected, formatters={"alert": alert_text},
            empty_text="No pending bookings.")
        self.assign_bookings.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

        right = Card(page, padding=18)
        right.grid(row=1, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(2, weight=1)
        ttk.Label(right, text="2. Choose a driver", style="CardSub.TLabel").grid(row=0, column=0, sticky="w")
        self.assign_summary = ttk.Label(right, text="Select a booking on the left.", style="CardMuted.TLabel",
                                        wraplength=420)
        self.assign_summary.grid(row=1, column=0, sticky="w", pady=(2, 6))
        self.assign_drivers = DataTable(
            right, [("full_name", "Driver", 100), ("availability_status", "Availability", 95),
                    ("avg_rating", "Rating", 60), ("note", "For this trip", 165)], "driver_id", status_key="availability_status",
            formatters={"avg_rating": lambda r: f"{r['avg_rating']:.1f}" if r["rating_count"] else "-"},
            on_select=lambda _row: self._update_assign_button(), empty_text="Select a booking first.")
        self.assign_drivers.grid(row=2, column=0, sticky="nsew")
        self.assign_message = InlineMessage(right, wraplength=420)
        self.assign_message.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        self.btn_assign = ttk.Button(right, text="Assign Selected Driver", style="Primary.TButton",
                                     command=self._assign)
        self.btn_assign.grid(row=4, column=0, sticky="w", pady=(6, 0))
        self.btn_assign.state(["disabled"])

    def _build_drivers(self, page):
        page.columnconfigure(0, weight=1)
        page.rowconfigure(3, weight=1)
        PageHeader(page, "Manage Drivers", "Register drivers, edit their details and control availability.").grid(
            row=0, column=0, sticky="w")
        self.driver_search = SearchBar(page, self.load_drivers, placeholder="name, username, license or phone")
        self.driver_search.grid(row=1, column=0, sticky="w", pady=(14, 10))
        bar = ttk.Frame(page)
        bar.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        ttk.Button(bar, text=f"{ICONS['book']}  Add Driver", style="Primary.TButton",
                   command=self._add_driver).pack(side="left", padx=(0, 10))
        self.btn_edit_driver = ttk.Button(bar, text="Update Driver", style="Secondary.TButton", command=self._edit_driver)
        self.btn_remove_driver = ttk.Button(bar, text="Remove Driver", style="Danger.TButton", command=self._remove_driver)
        self.btn_edit_driver.pack(side="left", padx=(0, 10))
        self.btn_remove_driver.pack(side="left")
        ttk.Button(bar, text=f"{ICONS['refresh']}  Refresh", style="Secondary.TButton",
                   command=self.load_drivers).pack(side="right")
        self.drivers_table = DataTable(
            page, [("driver_id", "ID", 45), ("full_name", "Name", 140), ("username", "Username", 100),
                   ("phone_number", "Phone", 100), ("license_number", "License", 110),
                   ("availability_status", "Availability", 100), ("avg_rating", "Avg rating", 110),
                   ("rating_count", "Ratings", 60, "center")], "driver_id", status_key="availability_status",
            formatters={"avg_rating": lambda r: f"{r['avg_rating']:.1f}  {stars_text(r['avg_rating'])}"
                        if r["rating_count"] else "No ratings"},
            on_select=self._driver_selected, on_double_click=lambda _row: self._edit_driver())
        self.drivers_table.grid(row=3, column=0, sticky="nsew")
        self._driver_selected(None)

    def _build_customers(self, page):
        page.columnconfigure(0, weight=1)
        page.rowconfigure(2, weight=1)
        PageHeader(page, "Customers", "Everyone who registered through the public form.").grid(row=0, column=0, sticky="w")
        self.customer_search = SearchBar(page, self.load_customers, placeholder="name, username, email or phone")
        self.customer_search.grid(row=1, column=0, sticky="w", pady=(14, 10))
        self.customers_table = DataTable(
            page, [("customer_id", "ID", 45), ("full_name", "Name", 140), ("username", "Username", 100),
                   ("phone_number", "Phone", 100), ("email", "Email", 170), ("address", "Address", 150),
                   ("total_bookings", "Bookings", 70, "center"), ("created_at", "Registered", 120)],
            "customer_id", formatters={"created_at": lambda r: str(r["created_at"])[:16]})
        self.customers_table.grid(row=2, column=0, sticky="nsew")

    def _build_ratings(self, page):
        page.columnconfigure(0, weight=3, uniform="rt")
        page.columnconfigure(1, weight=2, uniform="rt")
        page.rowconfigure(2, weight=1)
        PageHeader(page, "Driver Ratings", "What customers say about their trips.").grid(
            row=0, column=0, columnspan=2, sticky="w")
        self.rating_search = SearchBar(page, self.load_ratings, placeholder="customer, driver or booking ID")
        self.rating_search.grid(row=1, column=0, columnspan=2, sticky="w", pady=(14, 10))
        self.ratings_table = DataTable(
            page, [("booking_id", "Booking", 60), ("customer_name", "Customer", 110), ("driver_name", "Driver", 110),
                   ("rating_value", "Rating", 90), ("feedback", "Feedback", 170), ("created_at", "Date", 90)],
            "rating_id", formatters={"rating_value": lambda r: stars_text(r["rating_value"]),
                                     "created_at": lambda r: str(r["created_at"])[:10]},
            empty_text="No ratings yet.")
        self.ratings_table.grid(row=2, column=0, sticky="nsew", padx=(0, 14))
        card = Card(page, padding=16)
        card.grid(row=2, column=1, sticky="nsew")
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)
        ttk.Label(card, text="Average rating per driver", style="CardSub.TLabel").grid(row=0, column=0, sticky="w")
        self.averages_table = DataTable(
            card, [("full_name", "Driver", 120), ("avg_rating", "Average", 120), ("rating_count", "Ratings", 60, "center")],
            "driver_id", height=8, empty_text="No drivers yet.",
            formatters={"avg_rating": lambda r: f"{r['avg_rating']:.1f}  {stars_text(r['avg_rating'])}"
                        if r["rating_count"] else "No ratings"})
        self.averages_table.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

    # ================================================================ loading
    def on_page_shown(self, key, **options):
        {"dashboard": self.load_dashboard, "bookings": self.load_bookings, "assign": self.load_assign,
         "drivers": self.load_drivers, "customers": self.load_customers,
         "ratings": self.load_ratings}[key]()
        if key == "assign" and options.get("select"):
            self.assign_bookings.select(options["select"])

    def _load(self, result, table):
        if result.ok:
            table.load(result.data)
        else:
            show_result(result, self)
        return result.ok

    def load_dashboard(self):
        summary = self.controller.summary()
        if summary.ok:
            for key, card in self.stat_cards.items():
                card.set(summary.data.get(key, 0))
        self._load(self.controller.bookings("", "Pending"), self.pending_table)

    def load_bookings(self):
        self._load(self.controller.bookings(self.booking_search.text, self.booking_search.filter),
                   self.bookings_table)

    def load_assign(self):
        self._load(self.controller.bookings("", "Pending"), self.assign_bookings)
        if not self.assign_bookings.selected():
            self._assign_booking_selected(None)

    def load_drivers(self):
        self._load(self.controller.drivers(self.driver_search.text), self.drivers_table)

    def load_customers(self):
        self._load(self.controller.customers(self.customer_search.text), self.customers_table)

    def load_ratings(self):
        self._load(self.controller.ratings(self.rating_search.text), self.ratings_table)
        self._load(self.controller.driver_averages(), self.averages_table)

    # ================================================================ bookings -> assign
    def _goto_assign(self):
        row = self.bookings_table.selected()
        if row and row["booking_status"] == "Pending":
            self.show_page("assign", select=row["booking_id"])

    def _assign_booking_selected(self, row):
        self.assign_message.clear()
        if not row:
            self.assign_summary.config(text="Select a booking on the left.")
            self.assign_drivers.load([])
            self._update_assign_button()
            return
        self.assign_summary.config(
            text=f"Booking #{row['booking_id']}: {row['pickup_location']} to {row['dropoff_location']} "
                 f"on {row['booking_date']} at {row['booking_time']}")
        result = self.controller.assignable_drivers(row["booking_id"])
        self._load(result, self.assign_drivers)
        self._update_assign_button()

    def _update_assign_button(self):
        driver = self.assign_drivers.selected()
        self.btn_assign.state(["!disabled"] if driver and driver.get("free") else ["disabled"])

    def _assign(self):
        booking, driver = self.assign_bookings.selected(), self.assign_drivers.selected()
        if not (booking and driver):
            return
        if confirm("Assign driver", f"Assign {driver['full_name']} to booking #{booking['booking_id']}?", self):
            if show_result(self.controller.assign_driver(booking["booking_id"], driver["driver_id"]), self):
                self.load_assign()
            else:
                self._assign_booking_selected(booking)

    # ================================================================ drivers
    def _driver_selected(self, row):
        state = ["!disabled"] if row else ["disabled"]
        self.btn_edit_driver.state(state)
        self.btn_remove_driver.state(state)

    def _add_driver(self):
        DriverDialog(self, None, self.controller.add_driver, self.load_drivers)

    def _edit_driver(self):
        row = self.drivers_table.selected()
        if row:
            DriverDialog(self, row, self.controller.update_driver, self.load_drivers)

    def _remove_driver(self):
        row = self.drivers_table.selected()
        if row and confirm("Remove driver",
                           f"Remove {row['full_name']}?\n\nA driver with booking or rating history is "
                           "deactivated (history is kept); otherwise the account is deleted.", self):
            if show_result(self.controller.remove_driver(row["driver_id"]), self):
                self.load_drivers()
