# Equipment Borrowing System

A Django Dynamic Web Application for managing equipment inventory, borrowing/returning workflows, live analytics, and JSON APIs — built for **C-PEITEL2B** Final Group Project.

## Features

- **User Authentication & Access Control**: Session-based Login/Logout with `@login_required` protection on all management views and API write endpoints.
- **Equipment Inventory CRUD**: Create, read, update, and delete equipment items with server-side validation (`available_quantity <= total_quantity`).
- **Borrow & Return Workflow**: Issue equipment to borrowers (automatically decrementing `available_quantity`) and process returns (updating status to `Returned`, setting `return_date`, and restoring `available_quantity`).
- **Live Dashboard**: Real-time SQLite aggregations (`Count`, `.values()`, `.annotate()`) for total items, available units, active borrows, overdue items, category breakdown, and recent borrow activity.
- **REST / JSON API & Fetch API**:
  - `GET /api/equipment/` (supports `?q=` search and `?category=` filter)
  - `POST /api/equipment/create/` (authenticated JSON creation with CSRF protection)
  - `GET /api/borrows/` (JSON list of borrow records)
  - Live search/filter and quick-add modal in the frontend using `fetch()` without page reloads.
- **Testing Ready**: Predictable `id` and `name` attributes for Selenium IDE recording/playback and Postman API testing.

## Local Setup Instructions

1. **Create and activate a virtual environment**:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
   *(On macOS/Linux: `python3 -m venv venv && source venv/bin/activate`)*

2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

3. **Apply database migrations**:
   ```powershell
   python manage.py migrate
   ```

4. **Create a superuser (admin/staff account)**:
   ```powershell
   python manage.py createsuperuser
   ```

5. **Seed sample UA lab data (optional)**:
   ```powershell
   python manage.py seed_sample_data
   ```

6. **Run the development server**:
   ```powershell
   python manage.py runserver
   ```

7. **Open in browser**:
   Visit `http://127.0.0.1:8000/` and log in with your credentials.

## API Endpoints (Postman)

| Method | Endpoint | Auth Required | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/equipment/` | Yes (or returns `401`) | List equipment (`?q=` and `?category=` supported) |
| `POST` | `/api/equipment/create/` | Yes (`401` if unauthenticated) | Create equipment item via JSON body |
| `GET` | `/api/borrows/` | Yes (or returns `401`) | List all borrow records |

