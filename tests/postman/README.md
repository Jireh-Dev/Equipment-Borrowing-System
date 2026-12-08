# Postman API Testing Guide — Equipment Borrowing System

Import [equipment_borrowing_api.postman_collection.json](./equipment_borrowing_api.postman_collection.json) into Postman.

## How to Test Authenticated Endpoints

1. Start the local server:
   ```powershell
   python manage.py runserver
   ```
2. **Test Unauthorized Access First**:
   - Run **1. Unauthorized POST Create Equipment** (with no `sessionid` cookie) — expect `401 Unauthorized` (or `403` if CSRF cookie is missing; to specifically test `401`, first `GET /login/` so Postman receives a `csrftoken` cookie and set the `csrftoken` collection variable without logging in).
3. **Authenticate Session in Postman**:
   - Send `GET http://127.0.0.1:8000/login/` in Postman to obtain `csrftoken`.
   - Send `POST http://127.0.0.1:8000/login/` with `x-www-form-urlencoded` fields `username`, `password`, and `csrfmiddlewaretoken` (matching the `csrftoken` cookie).
   - Copy the updated `csrftoken` cookie value into the `csrftoken` collection variable.
4. **Run the Remaining Requests**:
   - **2. GET Equipment List**: Expect `200 OK` (supports `?q=` and `?category=`).
   - **3. GET Borrow Records**: Expect `200 OK`.
   - **4. Authenticated POST Create Equipment**: Expect `201 Created`.
   - **5. Invalid POST Create Equipment**: Expect `400 Bad Request` (`available_quantity > total_quantity`).

