-- =====================================================================
--  TAXI BOOKING SYSTEM - MySQL schema
--  Requires MySQL 8.0.16 or newer (CHECK constraints are enforced).
--  Run in DBeaver: open this file -> "Execute SQL Script" (Alt + X).
-- =====================================================================

CREATE DATABASE IF NOT EXISTS taxi_booking
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE taxi_booking;

-- ---------------------------------------------------------------------
-- A. USERS : one row per login account (customer, driver or admin).
--    is_active = 0 means the account is deactivated (safe "deletion").
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    user_id        INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    username       VARCHAR(20)   NOT NULL,
    password_hash  VARCHAR(255)  NOT NULL,
    role           ENUM('customer', 'driver', 'admin') NOT NULL,
    is_active      TINYINT(1)    NOT NULL DEFAULT 1,
    created_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    CONSTRAINT uq_users_username  UNIQUE (username),   -- case-insensitive (ci collation)
    CONSTRAINT chk_users_username CHECK (CHAR_LENGTH(username) BETWEEN 3 AND 20)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- B. CUSTOMERS : profile of a user whose role is 'customer'.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customers (
    customer_id   INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    user_id       INT UNSIGNED  NOT NULL,
    full_name     VARCHAR(50)   NOT NULL,
    address       VARCHAR(100)  NOT NULL,
    phone_number  VARCHAR(15)   NOT NULL,
    email         VARCHAR(100)  NOT NULL,
    PRIMARY KEY (customer_id),
    CONSTRAINT uq_customers_user  UNIQUE (user_id),
    CONSTRAINT uq_customers_email UNIQUE (email),
    CONSTRAINT fk_customers_user  FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- C. DRIVERS : profile of a user whose role is 'driver'.
--    availability_status is kept consistent by the application:
--      Available / Assigned (has active bookings) / Not Available (manual)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS drivers (
    driver_id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id              INT UNSIGNED NOT NULL,
    full_name            VARCHAR(50)  NOT NULL,
    phone_number         VARCHAR(15)  NOT NULL,
    license_number       VARCHAR(25)  NOT NULL,
    availability_status  ENUM('Available', 'Assigned', 'Not Available')
                         NOT NULL DEFAULT 'Available',
    created_at           TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (driver_id),
    CONSTRAINT uq_drivers_user    UNIQUE (user_id),
    CONSTRAINT uq_drivers_license UNIQUE (license_number),
    CONSTRAINT fk_drivers_user    FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- D. BOOKINGS
--    driver_id is NULL until an administrator assigns a driver.
--    needs_reassignment = 1 when a customer changed the date/time of an
--    assigned booking and the old driver was no longer free (admin alert).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bookings (
    booking_id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    customer_id         INT UNSIGNED NOT NULL,
    driver_id           INT UNSIGNED NULL,
    pickup_location     VARCHAR(100) NOT NULL,
    dropoff_location    VARCHAR(100) NOT NULL,
    booking_date        DATE         NOT NULL,
    booking_time        TIME         NOT NULL,
    booking_status      ENUM('Pending', 'Assigned', 'In Progress', 'Completed', 'Cancelled')
                        NOT NULL DEFAULT 'Pending',
    needs_reassignment  TINYINT(1)   NOT NULL DEFAULT 0,
    created_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
                                     ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (booking_id),
    -- helper key so that a rating can be tied to the exact customer + driver of a booking
    CONSTRAINT uq_bookings_parties UNIQUE (booking_id, customer_id, driver_id),
    INDEX idx_bookings_customer (customer_id),
    INDEX idx_bookings_driver_slot (driver_id, booking_date, booking_time),
    INDEX idx_bookings_status (booking_status),
    CONSTRAINT fk_bookings_customer FOREIGN KEY (customer_id)
        REFERENCES customers (customer_id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_bookings_driver FOREIGN KEY (driver_id)
        REFERENCES drivers (driver_id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT chk_bookings_locations CHECK (pickup_location <> dropoff_location),
    CONSTRAINT chk_bookings_driver_needed
        CHECK (booking_status IN ('Pending', 'Cancelled') OR driver_id IS NOT NULL)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- E. RATINGS : one rating per booking (UNIQUE booking_id).
--    The composite foreign key guarantees that customer_id and driver_id
--    are really the customer and driver of that booking.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ratings (
    rating_id     INT UNSIGNED     NOT NULL AUTO_INCREMENT,
    booking_id    INT UNSIGNED     NOT NULL,
    customer_id   INT UNSIGNED     NOT NULL,
    driver_id     INT UNSIGNED     NOT NULL,
    rating_value  TINYINT UNSIGNED NOT NULL,
    feedback      VARCHAR(500)     NULL,
    created_at    TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (rating_id),
    CONSTRAINT uq_ratings_booking UNIQUE (booking_id),
    INDEX idx_ratings_driver (driver_id),
    CONSTRAINT fk_ratings_booking_parties FOREIGN KEY (booking_id, customer_id, driver_id)
        REFERENCES bookings (booking_id, customer_id, driver_id)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT chk_ratings_value CHECK (rating_value BETWEEN 1 AND 5)
) ENGINE = InnoDB;

-- No default accounts are created here (no passwords in SQL files).
-- The first administrator is created with the script described in the README.
