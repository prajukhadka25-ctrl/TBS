"""CONTROLLER - everything a logged-in driver can do (only their own trips)."""
from controllers.base_controller import BaseController, handle_errors
from models.booking_model import BookingModel
from models.driver_model import DriverModel
from utils.result import Result
from utils.validators import validate_status_transition


class DriverController(BaseController):
    ROLE = "driver"

    def __init__(self, session):
        super().__init__(session)
        self.driver_id = session["profile_id"]

    @handle_errors
    def profile(self):
        driver = DriverModel.get_by_id(self.driver_id)
        if driver is None or not driver["is_active"]:
            return Result.failure("Driver account not found.")
        return Result.success(data=driver)

    @handle_errors
    def stats(self):
        return Result.success(data=BookingModel.driver_stats(self.driver_id))

    @handle_errors
    def trips(self):
        return Result.success(data=BookingModel.list_by_driver(self.driver_id))

    @handle_errors
    def update_trip_status(self, booking_id, new_status):
        """Allowed moves: Assigned -> In Progress -> Completed (nothing else)."""
        booking = BookingModel.get_by_id(booking_id)
        if booking is None or booking["driver_id"] != self.driver_id:
            return Result.failure("Trip not found.")
        current = booking["booking_status"]
        error = validate_status_transition(current, new_status)
        if error:
            return Result.failure(error)
        BookingModel.change_status(booking_id, self.driver_id, current, new_status)

        message = f"Trip #{booking_id} is now {new_status}."
        if new_status == "Completed":
            driver = DriverModel.get_by_id(self.driver_id)
            message += f" Your availability is now {driver['availability_status']}."
        return Result.success(message)
