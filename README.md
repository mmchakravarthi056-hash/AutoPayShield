# AutoPayShield

**Your Money, Your Permission.**

AutoPayShield is a lightweight Flask and SQLite subscription reminder application. Users track recurring services, receive in-app renewal reminders, and record whether they intend to approve, postpone, or reject a renewal.

> **Payment limitation:** the app stores the user's intention only. It does not connect to banks, inspect payment mandates, make payments, or cancel/reverse UPI AutoPay or card payments. Never enter a UPI PIN, OTP, CVV, full card number, or banking password. “Approved” does not mean that a payment was completed.

## Requirements and start-up

Install Python 3.10 or newer from python.org, then open this folder in Visual Studio Code.

In the VS Code terminal (PowerShell), create and activate a virtual environment:

```powershell
py -m venv venv
venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal and activate again. You can also use Command Prompt with `venv\Scripts\activate.bat`.

Install dependencies and start the first-run command:

```powershell
python -m pip install -r requirements.txt
python app.py
```

Then open <http://127.0.0.1:5000>. `python app.py` is the command to execute first after installation. The SQLite database and all five tables are created automatically in `database/autopayshield.db`.

For a deployed app, set a private random `AUTOPAYSHIELD_SECRET` environment variable. The provided key is only a local development default. Do not expose Flask's debug server to the public internet.

## First use

1. Choose **Create an account** and enter a name, email, and password of at least eight characters.
2. Sign in. Three clearly labeled `(demo)` subscription examples are added to a new account to make charts and reminders easy to demonstrate.
3. Add, edit, search, filter, or delete services under **My Subscriptions**. Delete the demo records before entering only your own examples if desired.
4. Open **Payment Protection** to record Approve, Postpone (choose a future date first), or Reject. Reject records your intention and marks the local subscription record cancelled; use the provider's official site to actually cancel it.
5. Review **Notifications**, **Analytics**, and **Payment History**. History is a decision log, not proof of a bank payment.

## Feature walkthrough

- **Authentication:** register, sign in/out, hashed passwords, password change. User IDs scope all subscription, reminder, notification, and decision queries.
- **Subscriptions:** create/read/update/delete, validation, search and active/cancelled filtering. Currency is INR and amount is stored as a numeric value.
- **Reminders:** on dashboard and notification-centre visits, Flask checks active subscription dates. It creates an in-app notification at 7, 3, 1, 0 days, or the subscription's custom reminder lead time. A unique log key prevents duplicate notifications for a subscription/date/milestone. The app does not run a background scheduler while closed; open the app for a check.
- **Payment choices:** decisions are saved with a timestamp in payment history. Postpone stores a future date and creates an in-app reminder notification. Reject records the intention, marks the subscription cancelled in this tracker, and displays an official cancellation link when configured.
- **Analytics:** monthly equivalents normalize quarterly, half-yearly, and yearly amounts. Yearly estimate is monthly equivalent × 12. “Upcoming payment amount” is the sum of active plan amounts, not a date-filtered cash forecast.
- **Browser notifications:** the Notifications page button requests the browser permission and shows a sample browser alert. Renewal reminders remain in-app; this demo does not run push notifications in the background.
- **Subscription insights:** a transparent 0–100 organization score uses reminder coverage, near-term renewal visibility, and active-plan count. It is an app checklist score, not a credit or bank score.
- **Subscription advisor:** a built-in rule-based assistant answers spending, yearly estimate, category, upcoming renewal, free-trial, and savings questions using the signed-in user's saved records. It does not send data to an external AI service.
- **Free-trial tracking:** mark a subscription as a free trial and enter its end date. The app creates in-app alerts 7, 3, 1, and 0 days before the trial end when the dashboard or notification centre is opened. The app does not run a background scheduler or cancel the provider's subscription.
- **Forgot password:** the local screen explains that outgoing email is not configured. Use the signed-in Change password form for this demo.

## Manual demonstration checklist

1. Register two accounts and confirm each sees its own records.
2. Log in, add a subscription with a renewal date tomorrow, then inspect Dashboard and Notifications. A reminder is generated when the configured milestone matches (including one day before).
3. Edit the subscription and verify the changed details; search and filter the list; delete a test record.
4. On Payment Protection, record Approve and verify Payment History and dashboard counters.
5. Choose a future date and Postpone. Verify the saved decision and notification.
6. Reject another record and verify the tracker marks it cancelled and shows guidance. Follow the provider's own cancellation steps separately if testing with a real service.
7. Change reminder/profile settings and password, then log out.

The date-based reminder and account isolation behavior should be checked on the local machine as part of a demonstration. There is no test suite included; use this checklist to explore the application manually.

## Project structure

```text
AutoPayShield/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── blueprints/
│   ├── __init__.py
│   ├── auth.py
│   ├── dashboard.py
│   ├── subscriptions.py
│   ├── reminders.py
│   ├── payments.py
│   ├── analytics.py
│   ├── history.py
│   └── settings.py
├── utils/
│   ├── __init__.py
│   ├── database.py
│   ├── reminder_utils.py
│   └── auth_utils.py
├── database/                 # autopayshield.db is generated on first run
├── templates/                # Jinja pages, shared shell, and subscription form
└── static/
    ├── css/style.css
    ├── js/main.js
    ├── js/dashboard.js
    ├── js/reminders.js
    ├── js/charts.js
    └── images/
```

## Important files

- `app.py` creates Flask, registers each route Blueprint, and initializes the database.
- `config.py` keeps the SQLite path and local configuration in one place.
- `blueprints/auth.py` handles accounts and login. Other files in `blueprints/` each handle one app area.
- `utils/database.py` creates the schema, opens a per-request SQLite connection, and adds demo examples to new accounts.
- `utils/reminder_utils.py` checks dates and prevents duplicate reminder records.
- `utils/auth_utils.py` protects pages that require a logged-in session.
- `templates/base.html` provides the shared responsive navigation, flash messages, Bootstrap, and icon links.
- `templates/subscription_form.html` is shared by the add and edit pages.
- `static/css/style.css` defines the dashboard, forms, tables, and mobile layout.
- `static/js/dashboard.js` and `charts.js` draw Chart.js visualizations from Flask/database summaries.
- `database/autopayshield.db` is generated at runtime and can be removed to reset the local demo database (this deletes its saved accounts and records).

## Database ER diagram

```mermaid
erDiagram
    USERS ||--o{ SUBSCRIPTIONS : owns
    USERS ||--o{ PAYMENT_DECISIONS : records
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ REMINDER_LOGS : has
    SUBSCRIPTIONS ||--o{ PAYMENT_DECISIONS : decision_for
    SUBSCRIPTIONS ||--o{ NOTIFICATIONS : triggers
    SUBSCRIPTIONS ||--o{ REMINDER_LOGS : logs
    USERS {
        int id PK
        text name
        text email UK
        text password_hash
        int default_reminder_days
        int browser_notifications
    }
    SUBSCRIPTIONS {
        int id PK
        int user_id FK
        text name
        text category
        real amount
        text billing_cycle
        text next_renewal_date
        text status
    }
    PAYMENT_DECISIONS {
        int id PK
        int user_id FK
        int subscription_id FK
        text decision
        text renewal_date
        text created_at
        text payment_status
    }
    NOTIFICATIONS {
        int id PK
        int user_id FK
        int subscription_id FK
        text type
        int is_read
        text created_at
    }
    REMINDER_LOGS {
        int id PK
        int user_id FK
        int subscription_id FK
        text reminder_date
        int days_before
    }
```

## Design notes

This independent project uses Flask Blueprints, SQLite parameterized queries, password hashing, server-side sessions, Bootstrap 5, Font Awesome, and Chart.js. The attached FraudShield AI reference files were not present in the supplied workspace, so this implementation follows the requested modular architecture without copying reference code. External Bootstrap, Font Awesome, Google Fonts, and Chart.js assets load from their CDNs; an internet connection is needed for those visual assets.


## Upgrade notes (Smart Insights)
This version adds two nullable/defaulted subscription columns (`is_free_trial`, `trial_end_date`) and a `trial_reminder_logs` table. The application creates these additions automatically on startup using additive SQLite migrations. Keep your existing `database/autopayshield.db`; do not replace it with a blank database. Back it up before updating the project files.
