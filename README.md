# Service Complaint Management Tool

A web app that tracks every repair complaint from the moment a client reports it until **the client
confirms it is fixed**.

> **Core idea:** one complaint = one ticket. The client reports it (or a coordinator logs it for them
> when they phone in). The system checks whether it is **Warranty, AMC or Paid**. A coordinator assigns
> a technician, the technician fixes it, and the ticket **closes only when the client says it works**.

It runs on your own computer at **http://127.0.0.1:8000**. No internet services or accounts are needed.

| Part | Technology |
|---|---|
| Backend | Python, **Django 5.2 (LTS)**, Django REST Framework (token login) |
| Frontend | **React 19**, React Router 7, Vite 7, plain CSS |
| Database | **SQLite**: a single file, `db.sqlite3`, in the project folder |
| Static files | Django + WhiteNoise serve the built React app, so only one server runs |

---

## Contents

1. [Demo logins](#1-demo-logins)
2. [Run it on your computer (localhost)](#2-run-it-on-your-computer-localhost)
3. [Where the data is stored](#3-where-the-data-is-stored)
4. [What to test: a 10-minute tour](#4-what-to-test-a-10-minute-tour)
5. [How the app works](#5-how-the-app-works)
6. [Useful commands](#6-useful-commands)
7. [Troubleshooting](#7-troubleshooting)
8. [Project structure](#8-project-structure)
9. [API reference](#9-api-reference)
10. [Scope: what is in v1 and what is not](#10-scope-what-is-in-v1-and-what-is-not)

---

## 1. Demo logins

**Password for every demo account: `demo1234`**

Type the email and password on the login page. (The demo accounts are listed only here, not in the app.)

| Role | Email | What this person does |
|---|---|---|
| **Admin** | `admin@demo.com` | Opens the back office at **`/admin/`** to manage staff, clients, systems and contracts. In the app it sees the dashboard. |
| **Manager** | `manager@demo.com` | Read-only dashboard: tickets by status, overdue, repeat problems, work per technician. |
| **Coordinator** | `coordinator@demo.com` | Runs the inbox: confirms urgency, assigns technicians, logs complaints for clients who phone, records warranties and AMCs. |
| **Technician** | `tech1@demo.com` | Arjun: sees only his jobs. Has an **overdue urgent** job and a job **on hold**. |
| **Technician** | `tech2@demo.com` | Sana: has a curtain visit booked for tomorrow. |
| **Client** | `kapoor@demo.com` | Anil Kapoor: **in Warranty**. Has an overdue urgent ticket. |
| **Client** | `iyer@demo.com` | Lakshmi Iyer: **on AMC**. A ticket is **Fixed**, waiting for her to confirm. |
| **Client** | `dsouza@demo.com` | Neil D'Souza: **no active cover (Paid)**. Has a **Repeat** ticket that was reopened. |

New clients can also **create their own account** with the "Create an account" link on the login page.

---

## 2. Run it on your computer (localhost)

### What you need installed

| Tool | Version | Check with |
|---|---|---|
| Python | 3.12 or newer | `python --version` |
| Node.js | 20.19 or newer (includes npm). **Only needed if you change the React code**: the built app is already in `frontend/dist`. | `node --version` |
| Git | any (only to download the code) | `git --version` |

### Get the code

```powershell
git clone https://github.com/MokshGala/Customer-complaint.git
cd Customer-complaint
```

(Or on GitHub click **Code → Download ZIP** and unzip it.) This folder, the one containing `manage.py`,
is "the project folder" in every step below.

### Steps (Windows PowerShell)

Open PowerShell **in this project folder** (the one containing `manage.py`) and run these one by one:

```powershell
# 1. Create a private Python environment for this project and install the backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

# 2. Create the database tables and fill them with demo data
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py seed_demo

# 3. (Only if you changed React code) rebuild the frontend
cd frontend
npm install
npm run build
cd ..

# 4. Start the app
.venv\Scripts\python manage.py runserver
```

Now open **http://127.0.0.1:8000** in your browser and sign in with any demo login from section 1.
Stop the server with **Ctrl + C**.

> **Next time** you only need step 4. Re-run step 3 only if you change frontend code.

### Steps in VS Code

1. **File → Open Folder…** and pick the project folder (the one containing `manage.py`).
2. **Terminal → New Terminal** (or <kbd>Ctrl</kbd> + <kbd>`</kbd>). Check the terminal panel says **powershell**
   and the prompt ends in the project folder (the one containing `manage.py`).
3. **First time only**, run:
   ```powershell
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   .venv\Scripts\python manage.py migrate
   .venv\Scripts\python manage.py seed_demo
   ```
4. **Every time**, start the app:
   ```powershell
   .venv\Scripts\python manage.py runserver
   ```
5. <kbd>Ctrl</kbd> + click **http://127.0.0.1:8000/** in the terminal output (or type it in your browser) and sign in.
6. To stop: click in the terminal and press <kbd>Ctrl</kbd> + <kbd>C</kbd>.

If VS Code asks *"select the new environment (.venv)?"*, click **Yes** (or ignore it; the commands above work either way).

### Steps (macOS / Linux)

Same steps, with `/` paths and `python3`:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo
.venv/bin/python manage.py runserver
# only if you changed React code:  cd frontend && npm install && npm run build && cd ..
```

### Optional: developer mode with instant reload

If you want to change the React code and see it update instantly, run **two** terminals:

```powershell
# Terminal 1: the API
.venv\Scripts\python manage.py runserver

# Terminal 2: the frontend with live reload
cd frontend
npm run dev
```

Then open **http://localhost:5173** (Vite forwards `/api` calls to Django on port 8000).

---

## 3. Where the data is stored

The app uses **SQLite**. All data is in one file, **`db.sqlite3`**, in the project folder next to `manage.py`.

- `migrate` creates the file and its tables; `seed_demo` fills it with the demo data.
- Everything you do in the app (new accounts, complaints, visits) is saved there straight away and is
  still there after you stop and restart the server.
- To start fresh: `.venv\Scripts\python manage.py seed_demo --reset` (or delete the file and run `migrate` + `seed_demo`).
- `db.sqlite3` is **not** uploaded to GitHub (it is in `.gitignore`), so every computer has its own data.
- The database is configured in `config/settings.py`.

**What is stored:**

| Table | Holds |
|---|---|
| `accounts_user` | Every login: clients and staff, with their **role** (client / coordinator / technician / manager). Passwords are stored hashed, never in plain text. |
| `tickets_client` | Client details: name, email, phone, address (linked to their login). |
| `tickets_system` | Installed systems: lighting / home theatre / audio / curtains, brand, install date. |
| `tickets_contract` | Warranty and AMC periods (start and end dates). |
| `tickets_ticket` | The complaints: SC-0001…, problem, priority, coverage, status, technician, due date, repeat flag. |
| `tickets_visit` | What the technician found and what they did. |
| `tickets_tickethistory` | Every status change: who, when, from what to what, and why. |

You can browse all of it at **http://127.0.0.1:8000/admin/** as `admin@demo.com`.

---

## 4. What to test: a 10-minute tour

Start from fresh demo data (`.venv\Scripts\python manage.py seed_demo --reset`). Use **Log out** (top right)
between roles, or open a private window for a second role.

### A. Client reports a problem (`kapoor@demo.com`)
1. **My tickets** shows his tickets. **SC-0004** has a red **Overdue** badge.
2. Click **Report a problem** and pick **Lighting**. The form instantly shows **Coverage today: Warranty**
   and a yellow warning that this system **already has open tickets** (SC-0004, SC-0008): the duplicate check.
3. Click **Submit complaint** with an empty description: the form shows what is missing before sending.
4. Describe a problem, choose **Urgent**, submit. You get ticket **SC-0009**, due **today**.

### B. Coordinator assigns it (`coordinator@demo.com`)
1. The **Inbox** opens on "Needs action". The new ticket is there. Note the summary boxes (Overdue = 1).
2. Try the filters: tabs by status, **coverage**, **Overdue only**, search. The list updates without reloading.
3. Open the new ticket and click **Assign technician**. Confirm or change urgency, pick **Arjun Patel**, pick a visit date, then **Assign**.
4. The ticket shows **Assigned**, and the **History** panel records who did it.
5. Open **SC-0002** (a **Paid** client). On the assign page you **must tick** "I have told the client the charge" before assigning.

### C. Technician does the job (`tech1@demo.com`)
1. **My visits** shows only Arjun's jobs. The overdue one has a red edge.
2. Open the new ticket and click **Fill visit form**. Submitting it empty shows errors.
3. Fill "What was wrong" and "What did you do", then **Mark as fixed**. Status becomes **Fixed**.
4. Notice there is **no Close button**: a technician can never close a ticket.

### D. Client confirms (`kapoor@demo.com`)
1. **My tickets** shows a yellow banner: *"the technician says SC-0009 is fixed. Is it working now?"*
2. Open it: **Yes, it works** closes it. **No, still broken** sends it back as **Reopened**.

### E. Other things worth trying
| Try this | Logged in as | What you should see |
|---|---|---|
| Answer "Is it working now?" on **SC-0005** | `iyer@demo.com` | Closed or Reopened |
| Open **SC-0007** | coordinator | **Repeat** badge: same system was fixed less than 30 days ago |
| **Put on hold** / **Cancel** / **Close** with a reason | coordinator | Reason chips, status change, history entry |
| Change **Priority** on a ticket | coordinator | Due date moves (Urgent = today, Normal = +2 days, Low = +7 days) |
| **New ticket** for a client who phoned | coordinator | Pick client, then system, then the same checks |
| **Clients**, then **Neil D'Souza** | coordinator | His Warranty and AMC show as **Expired**, with a "no active cover" warning. **+ Add Warranty or AMC** suggests an AMC from today with the end date 12 months later. Save it: coverage today changes from Paid to AMC. |
| Add a second, overlapping Warranty | coordinator | Refused with a clear message |
| **Dashboard** | `manager@demo.com` | Counts by status, overdue list, repeat list, per-technician table. Nothing can be edited. |
| **Create an account** on the login page | (logged out) | New client account, then asked to add their system, then report. Coverage is **Paid** until a coordinator adds their warranty. |
| Sign up with `kapoor@demo.com` | (logged out) | Refused: email already has an account |
| http://127.0.0.1:8000/admin/ | `admin@demo.com` | Back office for staff, clients, contracts. Tickets are read-only there. |
| Shrink the browser to phone width | any | Tables turn into cards, big buttons |

### F. Automated tests
```powershell
.venv\Scripts\python manage.py test
```
52 tests cover the coverage rule, due dates, duplicate/repeat detection, every allowed and forbidden
status change, role permissions, sign-up, contracts, the demo data, and bad or conflicting input.

---

## 5. How the app works

### Ticket statuses

```
New ──► Assigned ──► In Progress ──► Fixed ──► Closed
                                       │         │
                                       │         └──► Reopened (problem came back; marked Repeat)
                                       └──► Reopened (client says "still broken") ──► assigned again

On Hold:   from New / Assigned / In Progress / Reopened (e.g. client not home) ──► assigned again or closed
Cancelled: from New / Assigned / Reopened / On Hold (duplicate, withdrawn, refused charge). Final.
```

| Step | Who | What happens | Status after |
|---|---|---|---|
| 1. Report | Client (or coordinator for them) | Picks system, describes problem, suggests urgency. Gets a ticket number. | New |
| 2. Check | System (automatic) | Sets **Warranty / AMC / Paid** from the contracts on that day. Warns about duplicates and repeats. | New |
| 3. Assign | Coordinator | Confirms urgency, tells Paid clients the charge, picks technician and visit date. | Assigned |
| 4. Visit | Technician | Starts work, records what was wrong and what was done. | In Progress → Fixed |
| 5. Confirm | Client | "Is it working now?" Yes → Closed. No → Reopened. | Closed / Reopened |
| 6. Oversight | Manager | Dashboard of open, overdue and repeat tickets. | – |

### Business rules (all in `tickets/services.py`)

1. **Coverage** is decided on the day the complaint is reported (Warranty if active, else AMC, else Paid) and **never changes** afterwards.
2. A client can report only on **their own** systems. A coordinator can report for **any** client.
3. **Due date** from priority: Urgent = same day, Normal = 2 days, Low = 7 days. The coordinator can change priority, and the due date follows.
4. **Duplicate warning** if the same client and system already has an open ticket. **Repeat** flag if that system had a ticket closed in the last 30 days.
5. Only a **coordinator** assigns a technician and visit date.
6. A **technician** sees only their own tickets, can move them to In Progress and Fixed, and can **never close** one.
7. Only the **client's "Yes"** (or the coordinator, after calling the client) closes a ticket.
8. **Overdue** = due date passed and not Fixed, Closed or Cancelled. Shown with a red badge.
9. Only valid status changes are allowed, and **every change is written to the history**.

### Security

- Passwords are stored hashed (Django's default PBKDF2), never in plain text.
- After login the browser keeps a token; every API call checks it and the user's **role**.
- Every permission check is on the server (in `tickets/services.py`); hiding a button is never the only protection.
- Login and sign-up allow at most **20 attempts a minute** from one address.
- Sign-up cannot take over a client record staff already created with that email (there is no email verification in v1).
- If two people act on the same ticket at once, the second change is refused with "Reload and try again".

### Who can see what

| | Client | Technician | Coordinator | Manager | Admin |
|---|---|---|---|---|---|
| See tickets | Own only | Assigned to them | All | All | All |
| Report a complaint | Own systems | – | For any client | – | – |
| Assign / hold / cancel / close | – | Hold only | Yes | – | – |
| Mark Fixed | – | Yes | – | – | – |
| Confirm fixed | Yes | – | Close after call | – | – |
| Warranty / AMC / systems | Add own systems | – | Yes (Clients page) | – | Yes (`/admin/`) |
| Dashboard | – | – | Yes | Yes | Yes |
| Manage staff accounts | – | – | – | – | `/admin/` |

---

## 6. Useful commands

All from the project folder (Windows paths shown; on macOS/Linux use `.venv/bin/python`).

| What | Command |
|---|---|
| Start the app | `.venv\Scripts\python manage.py runserver` |
| Start on another port | `.venv\Scripts\python manage.py runserver 8080` |
| Reset to fresh demo data (**wipes everything**, ticket numbers restart at SC-0001) | `.venv\Scripts\python manage.py seed_demo --reset` |
| Run the tests | `.venv\Scripts\python manage.py test` |
| Create your own admin login | `.venv\Scripts\python manage.py createsuperuser` |
| Rebuild the frontend | `cd frontend`, then `npm run build` |

---

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| Page says **"Frontend not built"** | The `frontend/dist` folder is missing. Run `npm install` and `npm run build` in `frontend`, then **restart** `runserver`. |
| `.venv\Scripts\python` is **not recognized** | The Python environment isn't created yet: run the "first time only" commands in section 2. Also check the terminal is in the project folder. |
| PowerShell says **running scripts is disabled** | You don't need to activate the environment: use the `.venv\Scripts\python ...` commands exactly as written. |
| **"Wrong email or password"** with a demo login | Demo data is missing. Run `.venv\Scripts\python manage.py seed_demo --reset`. |
| `seed_demo` says **"There is already data"** | Use `seed_demo --reset` (this wipes all data, including accounts you created). |
| **"Error: That port is already in use"** | Another server is running. Stop it with Ctrl + C, or use `runserver 8080`. |
| `python` not found | Install Python 3.12+ from python.org and tick **"Add python.exe to PATH"**. |
| `npm` not found | Install Node.js 20.19+ from nodejs.org (only needed to change React code). |
| Changes to React code don't show | Run `npm run build` again, then hard-refresh the browser (Ctrl + Shift + R). |
| Logged in as the wrong role | Click **Log out** (top right). |
| **"Request was throttled"** on login or sign-up | More than 20 tries in a minute from your computer. Wait a minute and try again. |

---

## 8. Project structure

```
service_complaints/
├── manage.py
├── requirements.txt          Python packages (exact versions)
├── .env.example              Optional settings template (copy to .env)
├── db.sqlite3                The database (created by migrate; not on GitHub)
├── config/                   Django project: settings.py, urls.py, wsgi.py
├── accounts/                 Logins: custom User (email + role), login/sign-up API, demo accounts
│   ├── models.py             User with role: client / coordinator / technician / manager
│   ├── services.py           Client sign-up rules
│   ├── demo.py               The demo accounts created by seed_demo
│   └── views.py              /api/auth/... endpoints
├── tickets/                  Complaints
│   ├── models.py             Client, System, Contract, Ticket, Visit, TicketHistory
│   ├── services.py           ALL business rules (coverage, due dates, status changes, ...)
│   ├── views.py, urls.py     JSON API (thin: calls services.py)
│   ├── serializers.py        JSON shapes
│   ├── tests.py              52 automated tests
│   └── management/commands/seed_demo.py   Demo data
└── frontend/                 React app (Vite)
    ├── src/pages/            One file per screen (Login, Signup, MyTickets, NewComplaint,
    │                         TicketDetail, Inbox, Assign, Clients, ClientDetail, MyVisits,
    │                         VisitForm, Dashboard)
    ├── src/components/       Layout, badges, ticket list, forms
    ├── src/api.js, auth.jsx  API calls with the login token · login state
    ├── src/dates.js          Today's date in the user's time zone
    ├── src/styles.css        All styling (theme colours as CSS variables)
    └── dist/                 Built app served by Django (created by npm run build; kept on GitHub)
```

**Design colours** (in `frontend/src/styles.css`): `--cream #fef9e1` background, `--beige #e5d0ac`
cards and borders, `--red #a31d1d` buttons and Urgent, `--maroon #6d2323` top bar and headings.

---

## 9. API reference

JSON over HTTP. After logging in, send the token as `Authorization: Token <key>`.

| Method | Path | Who | Purpose |
|---|---|---|---|
| POST | `/api/auth/login/` | anyone | Email + password → token |
| POST | `/api/auth/signup/` | anyone | New client account |
| POST | `/api/auth/logout/` · GET `/api/auth/me/` | logged in | Log out · current user |
| GET / POST | `/api/tickets/` | by role | List (filters: `status`, `coverage`, `priority`, `overdue`, `repeat`, `open`, `q`) / report |
| POST | `/api/tickets/check/` | client, coordinator | Coverage + duplicate/repeat check before submitting |
| GET | `/api/tickets/<id>/` | by role | Ticket with visits and history |
| POST | `/api/tickets/<id>/assign/` · `priority/` · `close/` · `cancel/` · `reopen/` | coordinator | Ticket actions |
| POST | `/api/tickets/<id>/start/` · `visit/` | assigned technician | Start work · record visit (→ Fixed) |
| POST | `/api/tickets/<id>/hold/` | coordinator, technician | On hold with reason |
| POST | `/api/tickets/<id>/confirm/` | the ticket's client | `{"working": true/false}` |
| GET / POST | `/api/systems/` | client; staff can list (`?client=<id>`) | Own systems / add one |
| GET | `/api/clients/` · `/api/clients/<id>/` | staff | Clients with today's coverage |
| POST | `/api/clients/<id>/contracts/` · `/api/clients/<id>/systems/` | coordinator | Add Warranty/AMC · add system |
| DELETE | `/api/contracts/<id>/` | coordinator | Remove a contract entered by mistake |
| GET | `/api/technicians/` · `/api/dashboard/` | staff | Technician list · dashboard numbers |

---

## 10. Scope: what is in v1 and what is not

**In v1:** email login and client sign-up; complaint form (client or staff); automatic Warranty / AMC / Paid
check; coordinator assigns technician and visit date; technician records the visit; Fixed → client confirms
→ Closed; duplicate and repeat warnings; overdue flag; full status history; a screen for every role;
coordinator manages clients' systems and contracts.

**Left out on purpose (later versions):** photos, parts and stock, quotes/invoices/payments, WhatsApp and
SMS notifications, OTP login, AMC preventive-visit scheduling, GPS tracking.

**Known gaps** (where the build prompt was silent):
- On Hold tickets don't auto-close after 7 days. The coordinator closes them with the "No response" reason.
- Duplicates are merged by cancelling one as "Duplicate of SC-xxxx"; there is no automatic merge.
- A repeat ticket is flagged but not linked to the earlier ticket.
- The "client was told the Paid charge" tick is required in the screen but not saved.
- Overdue alerts appear on the dashboard only (no notifications in v1).
