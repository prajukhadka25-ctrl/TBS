
import tkinter as tk
from tkinter import ttk

from utils.theme import Colors, Fonts, ICONS
from views.components import Card, FormField, InlineMessage, PasswordField


class LoginView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.columnconfigure(0, weight=3, uniform="half")
        self.columnconfigure(1, weight=2, uniform="half")
        self.rowconfigure(0, weight=1)
        self._build_brand_panel()
        self._build_form_panel()
        self.username.focus()
        

    # ---- left: branding
    def _build_brand_panel(self):
        panel = tk.Frame(self, bg=Colors.SIDEBAR)
        panel.grid(row=0, column=0, sticky="nsew")
        box = tk.Frame(panel, bg=Colors.SIDEBAR)
        box.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(box, text=ICONS["taxi"], bg=Colors.SIDEBAR, fg=Colors.PRIMARY,
                 font=(Fonts.FAMILY, 72)).pack()
        tk.Label(box, text="GOLDEN CAB", bg=Colors.SIDEBAR, fg=Colors.PRIMARY,
                 font=(Fonts.FAMILY, 36, "bold")).pack(pady=(6, 0))
        tk.Frame(box, bg=Colors.PRIMARY, height=3, width=90).pack(pady=12)
        tk.Label(box, text="Premium taxi booking & fleet management", bg=Colors.SIDEBAR,
                 fg=Colors.TEXT_MUTED, font=Fonts.SUBHEADING).pack()
        for line in ("Book a ride in a few clicks", "Track every trip and driver",
                     "Rate drivers and keep service excellent"):
            tk.Label(box, text=f"\u2714  {line}", bg=Colors.SIDEBAR, fg=Colors.TEXT,
                     font=Fonts.BODY, anchor="w").pack(anchor="w", padx=60, pady=(14, 0))

    # ---- right: form
    def _build_form_panel(self):
        side = ttk.Frame(self)
        side.grid(row=0, column=1, sticky="nsew")
        card = Card(side, padding=34)
        card.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(card, text="Welcome back", style="CardHeading.TLabel").pack(anchor="w")
        ttk.Label(card, text="Sign in to continue", style="CardMuted.TLabel").pack(anchor="w", pady=(2, 18))

        self.username = FormField(card, "Username", width=32)
        self.username.pack(fill="x")
        self.password = PasswordField(card, "Password", width=32)
        self.password.pack(fill="x", pady=(14, 0))
        for field in (self.username, self.password):
            field.entry.bind("<Return>", lambda _e: self._login())

        self.message = InlineMessage(card, wraplength=300)
        self.message.pack(fill="x", pady=(10, 4))
        ttk.Button(card, text="Login", style="Primary.TButton", command=self._login).pack(fill="x")

        ttk.Separator(card).pack(fill="x", pady=18)
        row = ttk.Frame(card, style="Card.TFrame")
        row.pack()
        ttk.Label(row, text="New customer?", style="CardMuted.TLabel").pack(side="left")
        ttk.Button(row, text="Create an account", style="CardLink.TButton", cursor="hand2",
                   command=self.app.show_register).pack(side="left", padx=(8, 0))

    def _login(self):
        self.message.clear()
        result = self.app.attempt_login(self.username.get(), self.password.get())
        if not result.ok:                       # on success the app has already left this screen
            self.message.show(result.message)
            self.password.clear()
            self.password.focus()
