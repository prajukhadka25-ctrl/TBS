"""CONTROLLER - everything a logged-in customer can do."""
from controllers.base_controller import BaseController, handle_errors
from models.booking_model import BookingModel
from models.customer_model import CustomerModel
from models.rating_model import RatingModel
from utils.result import Result
from utils.validators import clean_text, first_error, validate_booking_fields, validate_feedback, validate_rating


class CustomerController(BaseController):
    ROLE = "customer"

    def __init__(self, session):
        super().__init__(session)
        self.customer_id = session["profile_id"]

    def _own_booking(self, booking_id):
        """The booking, but only if it belongs to this customer."""
        booking = BookingModel.get_by_id(booking_id)
        return booking if booking and booking["customer_id"] == self.customer_id else None

    # ---------------------------------------------------------------- read
    @handle_errors
    def profile(self):
        profile = CustomerModel.get_by_id(self.customer_id)
        return Result.success(data=profile) if profile else Result.failure("Profile not found.")

    @handle_errors
    def stats(self):
        return Result.success(data=BookingModel.customer_stats(self.customer_id))

    @handle_errors
    def bookings(self):
        return Result.success(data=BookingModel.list_by_customer(self.customer_id))

    @handle_errors
    def driver_ratings(self):
        return Result.success(data=RatingModel.driver_averages())

    # ---------------------------------------------------------------- book / update / cancel
    @handle_errors
    def book_taxi(self, pickup, dropoff, date_text, time_text):
        error = validate_booking_fields(pickup, dropoff, date_text, time_text)
        if error:
            return Result.failure(error)
        booking_id = BookingModel.create(self.customer_id, clean_text(pickup), clean_text(dropoff),
                                         date_text.strip(), time_text.strip())
        return Result.success(f"Booking #{booking_id} confirmed. Status: Pending - "
                              "an administrator will assign a driver.", booking_id)

    @handle_errors
    def update_booking(self, booking_id, pickup, dropoff, date_text, time_text):
        booking = self._own_booking(booking_id)
        if booking is None:
            return Result.failure("Booking not found.")
        if booking["booking_status"] not in ("Pending", "Assigned"):
            return Result.failure(f"A {booking['booking_status']} booking cannot be updated.")
        error = validate_booking_fields(pickup, dropoff, date_text, time_text)
        if error:
            return Result.failure(error)

        outcome = BookingModel.update_by_customer(
            booking_id, self.customer_id, clean_text(pickup), clean_text(dropoff),
            date_text.strip(), time_text.strip())
        if outcome["reassignment_needed"]:
            return Result.success(
                "Booking updated. Your driver is not free at the new time, so the booking is "
                "Pending again and the administrator has been notified to assign another driver.")
        return Result.success("Booking updated successfully.")

    @handle_errors
    def cancel_booking(self, booking_id):
        booking = self._own_booking(booking_id)
        if booking is None:
            return Result.failure("Booking not found.")
        if booking["booking_status"] not in ("Pending", "Assigned"):
            return Result.failure(f"A {booking['booking_status']} booking cannot be cancelled.")
        BookingModel.cancel(booking_id, self.customer_id)
        return Result.success(f"Booking #{booking_id} has been cancelled.")

    # ---------------------------------------------------------------- rating
    @handle_errors
    def rate_driver(self, booking_id, rating, feedback):
        error = first_error(validate_rating(rating), validate_feedback(feedback))
        if error:
            return Result.failure(error)
        booking = self._own_booking(booking_id)
        if booking is None:
            return Result.failure("Booking not found.")
        if booking["booking_status"] != "Completed" or not booking["driver_id"]:
            return Result.failure("Only completed trips can be rated.")
        if RatingModel.exists_for_booking(booking_id):
            return Result.failure("You have already rated this trip.")
        RatingModel.create(booking_id, self.customer_id, booking["driver_id"], int(rating),
                           (feedback or "").strip())
        return Result.success(f"Thank you! You rated {booking['driver_name']} {int(rating)} out of 5.")
