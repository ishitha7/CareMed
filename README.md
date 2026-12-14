# CareMed – Smart Medication Monitoring System for Senior Citizens

**Primary SDG alignment: UN Sustainable Development Goal 3 – Good Health and Well-being.**

CareMed is a classroom web-application prototype that helps authorized staff at an old-age home organize resident details, prescribed medicine schedules, and records of medicines marked as given or missed.

## SDG connection
SDG 3 aims to ensure healthy lives and promote well-being for all at all ages. CareMed makes a modest practical contribution by supporting organized medication administration records for senior citizens.
- **SDG 9 – Industry, Innovation and Infrastructure:** uses digital technology for record management.
- **SDG 10 – Reduced Inequalities:** aims for a simple interface that can support basic digital record-keeping.

## Features
- Staff login
- Add and view residents
- Add medicine schedules using authorized prescription details
- Dashboard showing today's active schedules
- Mark a scheduled dose as Given or Missed
- Prevent duplicate records for the same medicine, date, and scheduled time
- View administration history
- Activate or deactivate a medicine schedule
- SQLite database created automatically

## Technologies
Python + Flask (backend), HTML (page structure), CSS (design), SQLite (database).

## Run on Windows
1. Extract the ZIP and open the folder in VS Code.
2. Open the terminal.
3. Create a virtual environment (recommended): `python -m venv venv`
4. Activate it: `venv\\Scripts\\activate`
5. Install dependencies: `pip install -r requirements.txt`
6. Run: `python app.py`
7. Visit: `http://127.0.0.1:5000`

## Demo login
Username: `admin` | Password: `admin123`

Change the demo password and secret key before deployment.

## Suggested demonstration
Log in → add a fictional resident → add a fictional medicine schedule → mark it Given or Missed on the dashboard → show the saved record in History.

## Database
- `users`: staff login details
- `residents`: resident profile details
- `medications`: medicine schedule and resident link
- `administration_logs`: date, time, status, staff member, note and timestamp

## Safety and privacy
This is an educational record-keeping prototype, not a prescribing or clinical decision-support system. It does not recommend medicines or calculate doses. Staff must verify current prescriptions and follow facility procedures. Use fictional information for demonstrations. A real deployment requires clinical, privacy, security, backup, access-control and audit review.
