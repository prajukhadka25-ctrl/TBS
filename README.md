# Golden Cab - Taxi Booking System

A complete desktop application for booking and managing taxis, written in **Python + Tkinter** with a
**MySQL** database and a strict **Model-View-Controller** structure. Black and golden-yellow theme.

Three roles, three dashboards: **Customer**, **Driver**, **Administrator**.

---------------------------------------------------------------------

## 1. Features

| Role | What they can do |
|---|---|
| **Customer** | Register, log in, book a taxi (pickup, drop-off, date, time), view / update / cancel bookings, see booking statistics, **rate drivers 1-5 stars with feedback**, see every driver's average rating |
| **Driver** | Log in (account made by the admin), see assigned / upcoming / completed trips, see full trip details and customer contact, start a trip, complete a trip, see own availability and rating |
| **Administrator** | Dashboard with 8 summary cards, search + filter all bookings, **assign drivers (overlap-checked)**, add / update / remove drivers, set drivers Available / Not Available, view customers, view ratings and average rating per driver |

Business rules enforced by the code **and** the database:
no overlapping trips for one driver, no rating before a trip is completed, one rating per booking,
valid status changes only, a driver marked *Not Available* never receives bookings, drivers with history
are deactivated instead of deleted.

---------------------------------------------------------------------

## 2. Requirements

* Python 3.8 or newer (tested on 3.12) - Tkinter is included with the normal Python installer
  (on Linux: `sudo apt install python3-tk`)
* MySQL Server **8.0.16 or newer** (CHECK constraints are only enforced from this version)
* DBeaver Community Edition (to create / inspect the tables)
* Visual Studio Code
* Python package: `mysql-connector-python` (listed in `requirements.txt`)

---------------------------------------------------------------------

## 3. Folder structure

```
Taxi_Booking_System/
├── main.py                 start the application
├── create_admin.py         create the first administrator (secure, hidden password)
├── setup_database.py       optional: create the database from Python instead of DBeaver
├── requirements.txt
├── .env.example            copy to ".env" and put YOUR MySQL details in it
├── README.md
│
├── database/
│   ├── schema.sql          creates database `taxi_booking`, all tables and constraints
│   └── connection.py       the ONLY file that talks to MySQL (parameterized queries, transactions)
│
├── models/                 MODEL  - SQL only, no GUI
│   ├── user_model.py       login accounts
│   ├── customer_model.py   customer profiles
│   ├── driver_model.py     drivers, availability logic
│   ├── booking_model.py    bookings, overlap check, status changes
│   └── rating_model.py     ratings
│
├── views/                  VIEW   - Tkinter only, no SQL
│   ├── components.py       reusable widgets (cards, tables, date/time pickers, star rating ...)
│   ├── login_view.py  register_view.py
│   └── customer_view.py  driver_view.py  admin_view.py
│
├── controllers/            CONTROLLER - validation + business rules, connects view <-> model
│   ├── app_controller.py   window, navigation, login / logout, role -> dashboard
│   ├── auth_controller.py  login and registration
│   ├── customer_controller.py  driver_controller.py  admin_controller.py
│   └── base_controller.py  error handling + role guard
│
└── utils/
    ├── config.py           settings from .env (no passwords in code)
    ├── security.py         PBKDF2 password hashing
    ├── validators.py       every validation rule
    ├── datetime_utils.py   date / time conversion + trip window / overlap helpers
    ├── result.py           Result(ok, message, data) returned by every controller method
    └── theme.py            black & gold ttk theme
```

### How MVC is applied

```
 View  --(button click)-->  Controller  --(validated data)-->  Model  --SQL-->  MySQL
  ^                             |                                |
  +------ Result(ok,message,data)-----------<-------- rows ------+
```

* **Model** - runs SQL and returns plain dictionaries. Contains no GUI and no input validation.
* **View** - draws widgets and forwards clicks to its controller. It never imports a model or runs SQL.
* **Controller** - validates input (`utils/validators.py`), applies business rules, calls models, and returns a
  `Result` object. Database errors are converted into friendly messages here.
* **AppController** - owns the window; after login it builds the controller and view that match the user's role.

---------------------------------------------------------------------

## 4. Installation and first run (step by step)

### Step 1 - Install the Python package
Open the project folder in VS Code, then **Terminal > New Terminal**:

```
python -m venv venv
venv\Scripts\activate          (Windows)      |   source venv/bin/activate   (Mac / Linux)
pip install -r requirements.txt
```
In VS Code choose this interpreter: `Ctrl+Shift+P` > *Python: Select Interpreter* > the `venv` one.

### Step 2 - Create the database (choose ONE way)

**A) With DBeaver (recommended for your project demonstration)**
1. Start your MySQL server.
2. DBeaver > **Database > New Database Connection > MySQL > Next**.
3. Fill in **Server Host** (`localhost`), **Port** (`3306`, or whatever *your* MySQL uses),
   **Username** and **Password**. If DBeaver offers to download the MySQL driver, click **Download**.
   Press **Test Connection**, then **Finish**.
4. Right-click the connection > **SQL Editor > Open SQL script**, open `database/schema.sql`
   (File > Open File), and press **Alt + X** (*Execute SQL Script*).
5. Right-click the connection > **Refresh**. Under **Databases > taxi_booking > Tables** you now see
   `users`, `customers`, `drivers`, `bookings`, `ratings`.

**B) With Python (no DBeaver needed)** - after Step 3 below run: `python setup_database.py`

### Step 3 - Tell the program how to reach MySQL
Copy `.env.example` to a new file named **`.env`** (same folder as `main.py`) and edit it:

```
TAXI_DB_HOST=localhost
TAXI_DB_PORT=3306                  <- use YOUR MySQL port if it is different
TAXI_DB_USER=root
TAXI_DB_PASSWORD=your_password
TAXI_DB_NAME=taxi_booking
TAXI_TRIP_DURATION_MINUTES=60
```
Never share or upload `.env` (it holds your password). The source code contains no password.
If you change `TAXI_DB_NAME`, also change the database name inside `schema.sql`.

### Step 4 - Create the first administrator (securely)
```
python create_admin.py
```
Type a username and a password (the password is hidden and must be strong). Only a PBKDF2 hash is stored;
the password is never saved in a file, in SQL, or in plain text. Run this in a normal VS Code terminal
(not the Debug Console, which cannot hide typing). Run it again any time to add another administrator.

### Step 5 - Start the application
```
python main.py
```
Log in with the administrator you just created. Then:
**Manage Drivers > Add Driver** to create driver accounts, and use **Create an account** on the login screen
to register customers.

If MySQL cannot be reached, the program shows what is wrong (server not running / wrong port /
wrong password / missing database) and lets you press **Retry** after fixing it.

---------------------------------------------------------------------

## 5. Inspecting the data in DBeaver

* **View table data:** double-click a table > **Data** tab.
* **See the relationships:** double-click a table > **ER Diagram** tab (or right-click `taxi_booking`
  > *View Diagram*). Good screenshot for your report.
* **Useful queries** (open an SQL editor on `taxi_booking`):

```sql
-- all bookings with customer and driver names
SELECT b.booking_id, c.full_name AS customer, d.full_name AS driver,
       b.pickup_location, b.dropoff_location, b.booking_date, b.booking_time, b.booking_status
FROM bookings b
JOIN customers c ON c.customer_id = b.customer_id
LEFT JOIN drivers d ON d.driver_id = b.driver_id
ORDER BY b.booking_date DESC, b.booking_time DESC;

-- drivers, availability and average rating
SELECT d.driver_id, d.full_name, d.availability_status,
       ROUND(AVG(r.rating_value), 1) AS avg_rating, COUNT(r.rating_id) AS ratings
FROM drivers d LEFT JOIN ratings r ON r.driver_id = d.driver_id
GROUP BY d.driver_id, d.full_name, d.availability_status;

-- passwords are hashes, never plain text
SELECT username, role, LEFT(password_hash, 25) AS hash_start FROM users;
```
* All data is permanent: close the program and reopen it - everything is still there.

---------------------------------------------------------------------

## 6. Rules and statuses

**Booking status:** `Pending -> Assigned -> In Progress -> Completed`, or `Cancelled`.

| Action | Who | Allowed when |
|---|---|---|
| Update booking | Customer | Pending or Assigned |
| Cancel booking | Customer | Pending or Assigned |
| Assign driver | Admin | Pending only |
| Start trip (In Progress) | Driver | Assigned |
| Complete trip | Driver | In Progress |
| Rate driver | Customer | Completed, once per booking |

**Driver availability:** `Available`, `Assigned`, `Not Available`.
* `Assigned` is automatic: the driver has at least one Assigned / In Progress booking.
* After a trip is completed or cancelled the driver becomes `Available` **only if no other active
  booking remains** and the admin has not marked them `Not Available`.
* `Not Available` is set by the administrator (Manage Drivers > Update Driver). Such a driver can never
  be assigned new bookings.
* A driver who is already `Assigned` can still take another booking **at a different time**; the overlap
  check decides. (Only `Not Available` drivers are blocked outright.)

**Overlap rule.** The assignment gives no trip length, so every booking occupies its driver for
`TAXI_TRIP_DURATION_MINUTES` (default **60**). Two bookings of one driver overlap when
`new_start < other_end AND new_end > other_start`. Bookings exactly 60 minutes apart are allowed; trips that
cross midnight are handled. Changing the time of an assigned booking re-runs this check; if the driver is no
longer free, the booking returns to **Pending**, the driver is released and the booking shows a
**"Reassign needed"** alert for the administrator.

**Safe driver removal.** A driver with active trips cannot be removed. A driver with booking / rating
history is **deactivated** (cannot log in, hidden from lists, history kept). A driver with no history is deleted.

### Validation rules (`utils/validators.py`)

| Field | Rule |
|---|---|
| Username | 3-20 chars, starts with a letter, letters / digits / underscore only, unique (case-insensitive) |
| Password | 8-64 chars, upper + lower case, digit, special character, no spaces; must match confirmation |
| Email | valid format, unique among customers |
| Phone (Nepal) | mobile `9[6-8]XXXXXXXX` (10 digits) or landline `0` + 8 digits (e.g. `01-4123456`); `+977` / `977` prefix, spaces and dashes accepted |
| Locations | 3-100 chars; pickup and drop-off must differ |
| Date | `YYYY-MM-DD`, real calendar date, not in the past, at most 365 days ahead |
| Time | 24-hour `HH:MM`; for today the time must still be in the future |
| Rating | whole number 1-5, completed booking only, one per booking, feedback max 500 chars |
| License | 5-25 chars (letters, digits, `-`, `/`), unique |

Validation exists in three layers: the controller (user-friendly message), the model (re-checks business
rules inside a transaction), and MySQL (UNIQUE, FOREIGN KEY and CHECK constraints).

---------------------------------------------------------------------

## 7. Test scenarios

Start with a fresh database, an administrator, and at least one driver. Date = a future date.

| # | Scenario | Steps | Expected result |
|---|---|---|---|
| 1 | Customer registration | Login screen > Create an account > fill all fields correctly | "Registration complete", return to login, row in `users` + `customers` |
| 2 | Duplicate username | Register again with the same username (any letter case) | "This username is already taken" |
| 3 | Invalid email | Register with `hari@com` | "Enter a valid email address" |
| 4 | Weak password | Register with `password` | Message about missing uppercase / digit / special character |
| 5 | Successful login | Log in with correct details | Dashboard of the correct role opens |
| 6 | Incorrect password | Log in with a wrong password | "Incorrect username or password." |
| 7 | Customer booking | Book a Taxi > fill form > Confirm Booking | Booking appears in My Bookings as **Pending**, driver "Not assigned" |
| 8 | Past date | Book with yesterday's date | "Booking date cannot be in the past" |
| 9 | Invalid time | Enter time `25:61` | "Time must be in 24-hour HH:MM format" |
| 10 | Update booking | My Bookings > select Pending booking > Update Booking > change time > Save | Changes saved and visible in the table |
| 11 | Cancel booking | Select booking > Cancel Booking > Yes | Status **Cancelled**; Update / Cancel buttons disabled for it |
| 12 | Assign available driver | Admin > Assign Drivers > pick booking > pick driver marked *Free* > Assign | Booking **Assigned**; driver becomes **Assigned** |
| 13 | Overlapping bookings | Create a 2nd booking 30 min after the 1st; try the same driver | Driver row says "Clashes with booking #…", Assign button disabled |
| 14 | Unavailable driver | Manage Drivers > Update Driver > *Not Available*; try to assign | Row says "Marked Not Available", cannot be assigned |
| 15 | Driver sees trips | Log in as the driver > My Trips | Only that driver's trips with customer name / phone |
| 16 | Complete a trip | Select trip > Start Trip > Complete Trip | Status In Progress, then **Completed** |
| 17 | Driver available again | After step 16 look at the dashboard | Availability is **Available** (if no other active trip) |
| 18 | Rate a completed trip | Customer > Rate Drivers > pick trip > stars + feedback > Submit | "Thank you"; stars appear in My Bookings; driver average updates |
| 19 | Duplicate rating | Try to rate the same trip again | Trip is no longer offered; the controller / database refuse a 2nd rating |
| 20 | Logout | Click Logout > Yes | Back on the login screen; dashboards need a new login |

Extra checks worth showing: change the time of an *Assigned* booking so it clashes with the driver's other
trip (booking returns to Pending with a "Reassign needed" alert); try to remove a driver who has an active trip
(refused); restart the program (data persists).

---------------------------------------------------------------------

## 8. Updating your UML diagrams

Add these to your existing diagrams:

* **Use case diagram:** *Validate Input* (include on Register, Book Taxi, Update Booking, Add Driver),
  *Rate Driver* (Customer), *Update Trip Status* (Driver), *Manage Driver Availability* and
  *View Ratings* (Admin), *Check Driver Overlap* (include on Assign Driver).
* **Activity diagram (booking):** after "Enter details" add a decision *"Valid date, time, locations?"* -
  No: show error and return; Yes: save as Pending. After the admin step add *"Driver free at that time?"*.
* **Class diagram:** `User` (user_id, username, password_hash, role) generalises `Customer`, `Driver`
  (availability_status, license_number) and `Admin`; `Booking` (status, date, time) links one `Customer`
  and 0..1 `Driver`; `Rating` (rating_value, feedback) links one completed `Booking`.
  Add the layers `*Model`, `*Controller`, `*View` with arrows View -> Controller -> Model.

---------------------------------------------------------------------

## 9. Viva cheat sheet

* **Why MVC?** Separation of concerns: change the look without touching SQL, change the database without
  touching the screens. Each file has one job.
* **How are passwords protected?** PBKDF2-HMAC-SHA256, 260,000 iterations, random salt per user; only the hash
  is stored; comparison is constant-time.
* **How is SQL injection prevented?** Every query uses `%s` placeholders with a parameter tuple; user text is never
  glued into SQL. Search text is escaped for `LIKE`.
* **How is double-booking prevented?** `BookingModel.assign_driver` runs in one transaction, locks the booking
  and driver rows (`SELECT ... FOR UPDATE`) and runs the overlap check before the update, so two admins clicking at
  the same time cannot both succeed (tested with 6 simultaneous assignments: exactly 1 succeeded).
* **Why transactions?** Several tables change together (booking + driver status). Either all changes happen or
  none do.
* **What does the composite foreign key on `ratings` do?** It forces a rating's customer and driver to be the
  real customer and driver of that booking - invalid combinations are impossible, even by manual SQL.
* **How is driver availability kept consistent?** One function, `sync_availability`, recalculates the status
  after every assign / cancel / complete.
* **Why `Result` objects?** Views never handle exceptions; controllers turn every failure into a message.

---------------------------------------------------------------------

## 10. Troubleshooting

| Problem | Fix |
|---|---|
| "Cannot reach MySQL at ..." | Start the MySQL server; check `TAXI_DB_PORT` in `.env` (DBeaver shows the port you used) |
| "MySQL refused the username or password" | Correct `TAXI_DB_USER` / `TAXI_DB_PASSWORD` in `.env` |
| "Database 'taxi_booking' does not exist" | Run `schema.sql` in DBeaver (Step 2) or `python setup_database.py` |
| `ModuleNotFoundError: mysql` | `pip install -r requirements.txt` in the same interpreter VS Code uses |
| `ModuleNotFoundError: tkinter` (Linux) | `sudo apt install python3-tk` |
| "Authentication plugin caching_sha2_password" error | Update the package: `pip install -U mysql-connector-python` |
| Password prompt invisible / not working | Run `create_admin.py` in the VS Code **Terminal**, not the Debug Console |
| CHECK constraints seem ignored | Your MySQL is older than 8.0.16 - upgrade MySQL |
| Emoji icons look plain | Cosmetic only; Windows 10/11 shows them with Segoe UI Emoji |
