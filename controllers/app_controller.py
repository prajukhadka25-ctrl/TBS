"""CONTROLLER - the application itself: window, navigation and login / logout.

Views never create other views. They ask the AppController (show_login, show_register,
attempt_login, attempt_register, logout) and it swaps the screen. After a successful
login it builds the controller + view that match the user's role, so a customer can
never open an administrator screen.
"""
import tkinter as tk
import traceback
from tkinter import messagebox

from controllers.admin_controller import AdminController
from controllers.auth_controller import AuthController
from controllers.customer_controller import CustomerController
from controllers.driver_controller import DriverController
from database.connection import Database
from utils.config import AppConfig, CONFIG_WARNINGS
from utils.result import Result
from utils.theme import apply_theme
from views.admin_view import AdminView
from views.customer_view import CustomerView
from views.driver_view import DriverView
from views.login_view import LoginView
from views.register_view import RegisterView

# role -> (controller class, view class)
DASHBOARDS = {
    "customer": (CustomerController, CustomerView),
    "driver": (DriverController, DriverView),
    "admin": (AdminController, AdminView),
}


class AppController:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(AppConfig.APP_TITLE)
        self.root.geometry(AppConfig.WINDOW_SIZE)
        self.root.minsize(*AppConfig.MIN_WINDOW_SIZE)
        self._center_window()
        apply_theme(self.root)
        self.root.report_callback_exception = self._report_error
        self.auth = AuthController()
        self.session = None
        self.current_view = None

    # ------------------------------------------------------------ start-up
    def run(self):
        for warning in CONFIG_WARNINGS:
            messagebox.showwarning("Configuration", warning, parent=self.root)
        if not self._database_ready():
            self.root.destroy()
            return
        self.show_login()
        self.root.mainloop()

    def _database_ready(self):
        """Test the MySQL connection; let the user fix the problem and retry."""
        while True:
            connected, message = Database.test_connection()
            if connected:
                return True
            retry = messagebox.askretrycancel(
                "Database connection problem",
                f"{message}\n\nFix the problem (see README.md), then press Retry.",
                parent=self.root)
            if not retry:
                return False

    def _center_window(self):
        width, height = (int(n) for n in AppConfig.WINDOW_SIZE.split("x"))
        x = max((self.root.winfo_screenwidth() - width) // 2, 0)
        y = max((self.root.winfo_screenheight() - height) // 2 - 20, 0)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _report_error(self, exc_type, exc_value, exc_traceback):
        """Any error inside a button handler lands here instead of silently freezing the GUI."""
        traceback.print_exception(exc_type, exc_value, exc_traceback)
        messagebox.showerror("Unexpected error",
                             "Something unexpected happened. The details were printed in the "
                             "terminal. Please try the action again.", parent=self.root)

    # ------------------------------------------------------------ navigation
    def _show(self, view):
        if self.current_view is not None:
            self.current_view.destroy()
        self.current_view = view
        view.pack(fill="both", expand=True)

    def show_login(self):
        self.session = None
        self._show(LoginView(self.root, self))

    def show_register(self):
        self._show(RegisterView(self.root, self))

    def show_dashboard(self, session):
        controller_class, view_class = DASHBOARDS[session["role"]]
        controller = controller_class(session)            # checks the role again
        self.session = session
        self._show(view_class(self.root, self, controller))

    def logout(self):
        self.show_login()

    # ------------------------------------------------------------ actions called by views
    def attempt_login(self, username, password):
        result = self.auth.login(username, password)
        if result.ok:
            if result.data["role"] not in DASHBOARDS:
                return Result.failure("Unknown account type.")
            self.show_dashboard(result.data)
        return result

    def attempt_register(self, full_name, username, password, confirm, address, phone, email):
        return self.auth.register(full_name, username, password, confirm, address, phone, email)
