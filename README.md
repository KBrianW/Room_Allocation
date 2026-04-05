# ANU Hostel Room Allocation System

A web-based hostel pre-booking and room allocation system for Africa Nazarene University.
Built with Django (Python) + PostgreSQL.

---

## Project Structure

```
anu_hostel/
│
├── anu_hostel/              # Project config folder
│   ├── settings.py          # All settings (database, apps, etc.)
│   ├── urls.py              # Root URL routes
│   └── wsgi.py              # WSGI entry point
│
├── hostel/                  # Main application
│   ├── models.py            # Database tables (Room, Application, Allocation, StudentProfile)
│   ├── views.py             # All logic (student + admin)
│   ├── forms.py             # Registration, application, room forms
│   ├── urls.py              # App URL routes
│   └── admin.py             # Django admin panel setup
│
├── templates/
│   ├── base.html            # Shared layout (sidebar, topbar)
│   ├── registration/
│   │   ├── login.html
│   │   └── register.html
│   └── hostel/
│       ├── student_dashboard.html
│       ├── browse_rooms.html
│       ├── apply.html
│       ├── my_room.html
│       ├── admin_dashboard.html
│       ├── manage_rooms.html
│       ├── manage_applications.html
│       └── manage_allocations.html
│
├── static/                  # CSS / JS files (add yours here)
├── requirements.txt
└── README.md
```

---

## Setup Instructions

### Step 1 — Make sure these are installed
- Python 3.10+ → https://www.python.org/downloads/
- PostgreSQL → https://www.postgresql.org/download/
- pip (comes with Python)

---

### Step 2 — Create a virtual environment

Open a terminal inside the `anu_hostel/` folder and run:

```bash
# Create the virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate

# On Mac/Linux:
source venv/bin/activate
```

You will see `(venv)` appear at the start of your terminal line.
**Always activate this before working on the project.**

---

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

This installs Django and psycopg2 (the PostgreSQL driver).

---

### Step 4 — Create the PostgreSQL database

Open pgAdmin (or psql in terminal) and create a new database:

```sql
CREATE DATABASE anu_hostel_db;
```

Then open `anu_hostel/settings.py` and update the DATABASES section:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'anu_hostel_db',
        'USER': 'postgres',         # your PostgreSQL username
        'PASSWORD': 'yourpassword', # your PostgreSQL password
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

---

### Step 5 — Run migrations (creates all tables in PostgreSQL)

```bash
python manage.py makemigrations
python manage.py migrate
```

After this, open pgAdmin and refresh — you will see all the tables created:
- `hostel_room`
- `hostel_application`
- `hostel_allocation`
- `hostel_studentprofile`
- plus Django's built-in tables (auth_user, sessions, etc.)

---

### Step 6 — Create the hostel manager account

The hostel manager is a Django "staff" user. Run this and follow the prompts:

```bash
python manage.py createsuperuser
```

Enter a username, email, and password.
This account will automatically see the admin/manager side of the system.

---

### Step 7 — Run the development server

```bash
python manage.py runserver
```

Open your browser and go to:

```
http://127.0.0.1:8000/
```

---

## How the System Works

### Student flow
1. Go to `/register/` — fill in name, reg number, gender, programme, password
2. After login, lands on the student dashboard
3. Browse available rooms at `/student/rooms/` (filtered by gender automatically)
4. Submit a pre-booking application at `/student/apply/`
5. Once the manager approves and allocates a room, student sees it at `/student/my-room/`

### Hostel Manager flow
1. Log in with the superuser account created in Step 6
2. Lands on the admin dashboard showing live metrics
3. Add rooms at `/manager/rooms/`
4. Review student applications at `/manager/applications/` — approve or reject
5. Allocate approved students to rooms at `/manager/allocations/`
   - System automatically prevents: double allocation, gender mismatch, over-filling a room

---

## Key Guards Built Into the System

| Situation | What happens |
|---|---|
| Student already has active allocation | Apply page blocks them and redirects |
| Student already has pending application | Apply page blocks second submission |
| Manager tries to allocate to a full room | View rejects with an error message |
| Manager tries gender mismatch | View rejects with an error message |
| Same student allocated twice | Database constraint prevents it |

---

## Django Admin Panel

You can also manage everything directly through Django's built-in admin at:

```
http://127.0.0.1:8000/admin/
```

Log in with your superuser account. All four models are registered there.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3 + Django 4.2 |
| Database | PostgreSQL |
| Frontend | HTML + Bootstrap 5 |
| Auth | Django built-in auth system |
| Dev server | Django runserver |

---

## Notes for Your Project Report

- The system uses Django's built-in `User` model extended with `StudentProfile` — this is standard Django practice
- Role separation is done via `user.is_staff` — students are regular users, the hostel manager is a staff user
- All allocation guards (double allocation, gender mismatch, room capacity) are enforced at the view level AND at the database level via model constraints
- `TIME_ZONE = 'Africa/Nairobi'` is set in settings.py so all timestamps are in EAT
