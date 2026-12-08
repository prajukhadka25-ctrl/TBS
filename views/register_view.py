"""VIEW - customer registration screen (the only public registration).

Talks only to the AppController:
    app.attempt_register(full_name, username, password, confirm, address, phone, email) -> Result
    app.show_login()
"""
from tkinter import messagebox, ttk

from views.components import Card, FormField, InlineMessage, PasswordField


class RegisterView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        card = Card(self, padding=34)
        card.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(card, text="Create your customer account", style="CardHeading.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(card, text="Fill in every field. Drivers are registered by the administrator.",
                  style="CardMuted.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 18))

        left = ttk.Frame(card, style="Card.TFrame")
        right = ttk.Frame(card, style="Card.TFrame")
        left.grid(row=2, column=0, sticky="n", padx=(0, 30))
        right.grid(row=2, column=1, sticky="n")

        self.full_name = FormField(left, "Full name", width=34)
        self.username = FormField(left, "Username", width=34,
                                  hint="3-20 characters: letters, numbers, underscore.")
        self.password = PasswordField(left, "Password", width=34,
                                      hint="At least 8 characters with upper & lower case, a digit and a symbol.")
        self.confirm = FormField(left, "Confirm password", show="\u2022", width=34)
        self.email = FormField(right, "Email address", width=34)
        self.phone = FormField(right, "Phone number", width=34,
                               hint="Nepal: 98XXXXXXXX, +977 98XXXXXXXX or a landline like 01-4XXXXXX.")
        self.address = FormField(right, "Address", width=34)
        for field in (self.full_name, self.username, self.password, self.confirm):
            field.pack(fill="x", pady=(0, 12))
        for field in (self.email, self.phone, self.address):
            field.pack(fill="x", pady=(0, 12))
        self.confirm.entry.bind("<Return>", lambda _e: self._register())

        self.message = InlineMessage(card, wraplength=620)
        self.message.grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 6))
        buttons = ttk.Frame(card, style="Card.TFrame")
        buttons.grid(row=4, column=0, columnspan=2, sticky="w")
        ttk.Button(buttons, text="Create Account", style="Primary.TButton",
                   command=self._register).pack(side="left")
        ttk.Button(buttons, text="Back to Login", style="Secondary.TButton",
                   command=self.app.show_login).pack(side="left", padx=(12, 0))
        self.full_name.focus()

    def _register(self):
        self.message.clear()
        result = self.app.attempt_register(
            self.full_name.get(), self.username.get(), self.password.get(), self.confirm.get(),
            self.address.get(), self.phone.get(), self.email.get())
        if result.ok:
            messagebox.showinfo("Registration complete", result.message, parent=self)
            self.app.show_login()
        else:
            self.message.show(result.message)
