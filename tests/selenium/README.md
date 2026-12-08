# Selenium IDE Test Guide — Equipment Borrowing System

Use this guide to record, verify, and export `.side` test suites in **Selenium IDE** against `http://127.0.0.1:8000`.

## Prerequisites

1. Start the Django development server:
   ```powershell
   python manage.py runserver
   ```
2. Ensure the test user exists (e.g., `admin` / `admin12345`) and optionally seed sample data:
   ```powershell
   python manage.py seed_sample_data
   ```
3. Set the Selenium IDE **Base URL** to `http://127.0.0.1:8000`.

---

## Test Cases & Selectors

### 1. User Login and Logout
- **Open**: `/login/`
- **Actions**:
  1. Type `admin` into `id=id_username`
  2. Type `admin12345` into `id=id_password`
  3. Click `id=btn-login`
- **Assertions**:
  - `assertElementPresent` `id=metric-total-items`
  - `assertText` `id=nav-username` contains `admin`
- **Logout Actions**:
  4. Click `id=btn-logout`
- **Assertion**:
  - `assertElementPresent` `id=btn-login`

### 2. Adding a New Equipment Record
*(Assumes logged in)*
- **Actions**:
  1. Click `id=nav-equipment`
  2. Click `id=btn-add-equipment`
  3. Type `UA-TST-901` into `id=id_item_code`
  4. Type `Oscilloscope Probe` into `id=id_name`
  5. Type `Electronics` into `id=id_category`
  6. Type `5` into `id=id_total_quantity`
  7. Type `5` into `id=id_available_quantity`
  8. Select `Good` in `id=id_condition`
  9. Type `Engineering Lab 1` into `id=id_location`
  10. Click `id=btn-save-equipment`
- **Assertions**:
  - `assertText` `css=#alert-container .alert` contains `Oscilloscope Probe`
  - `assertText` `id=equipment-table-body` contains `UA-TST-901`

### 3. Viewing Existing Records
- **Actions**:
  1. Navigate via `id=nav-equipment`
  2. Type `UA-TST-901` into `id=equipment-search` (live Fetch API filter)
- **Assertions**:
  - `assertText` `id=equipment-table-body` contains `Oscilloscope Probe`
  - Click `id=btn-reset-filters` to restore the full list

### 4. Updating a Record
- **Actions**:
  1. Click the Edit button on the target row (e.g., `css=#equipment-table-body tr:first-child a[id^="btn-edit-equipment-"]` or `id=btn-edit-equipment-<pk>`)
  2. Clear and type `Oscilloscope Probe v2` into `id=id_name`
  3. Clear and type `4` into `id=id_available_quantity`
  4. Click `id=btn-save-equipment`
- **Assertions**:
  - `assertText` `css=#alert-container .alert` contains `updated successfully`
  - `assertText` `id=equipment-table-body` contains `Oscilloscope Probe v2`

### 5. Deleting a Record
- **Actions**:
  1. Click the Delete button on the target row (e.g., `css=#equipment-table-body tr:first-child a[id^="btn-delete-equipment-"]` or `id=btn-delete-equipment-<pk>`)
  2. On the confirmation page, click `id=btn-confirm-delete`
- **Assertions**:
  - `assertText` `css=#alert-container .alert` contains `deleted successfully`

---

## Saving Recordings
Save your exported `.side` project file inside `tests/selenium/` (for example, `tests/selenium/equipment_borrowing_tests.side`).

