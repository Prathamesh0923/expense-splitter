![Expense Splitter](docs/ui.png)

![Expense Splitter](docs/card.png)

# Expense Splitter

Track shared expenses in a group and settle up with the **fewest possible transfers**.

## Features
- Groups with members and a currency (USD, EUR, GBP, INR, CAD, AUD)
- Add, edit and delete expenses
- Split equally, by exact amounts, by percentage or by shares
- Live balances and a simplified "who pays whom" plan
- Record payments ("Mark paid") and undo them
- CSV export

Money is stored as integer cents, so no float rounding. Leftover cents from a split
go to the largest remainders (ties: the member added first).

## How debt simplification works
Each member's net balance is `paid - owed + sent - received`. Only these net amounts
matter, so if A owes B and B owes C, A can just pay C.

With `n` people who have a non-zero balance, `n - 1` transfers are always enough. If
they split into `k` separate groups that each sum to zero, only `n - k` are needed.
Finding the largest `k` is NP-hard. The app solves it exactly with a bitmask DP for up
to 16 people, and uses greedy matching (largest debtor pays largest creditor, at most
`n - 1` transfers, not always minimal) for bigger groups.

Example: balances `+6, +4, -3, -3, -4`. Greedy needs 4 transfers. The app finds
`{+4, -4}` and `{+6, -3, -3}` and needs 3.

Code: [`backend/splitter/settlement.py`](backend/splitter/settlement.py)

## Tech stack
Django 5.2, Django REST Framework, SQLite, Next.js 16, React 19, TypeScript.

## Setup
Needs Python 3.10+ and Node 20.9+.

### Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # then replace DJANGO_SECRET_KEY

# First run only: create the database tables
python manage.py makemigrations splitter
python manage.py migrate
```
No migration files are included yet. `makemigrations` creates them; commit them.

### Frontend
```bash
cd frontend
npm install
cp .env.example .env      # only needed if Django is not on 127.0.0.1:8000
```

## Run
In two terminals:
```bash
cd backend && source venv/bin/activate && python manage.py runserver
cd frontend && npm run dev
```
Open http://localhost:3000.

For a production build: `npm run build && npm start`. `BACKEND_URL` is read at build time.

## Example usage
In the UI: create a group "Goa" with `Ana, Ben, Cy`, add a 9000 expense paid by Ana,
and "Settle up" shows that Ben and Cy each pay Ana 3000.

The same with the API (use the ids returned by the first call):
```bash
curl -s localhost:8000/api/groups -H 'Content-Type: application/json' \
  -d '{"name":"Goa","currency":"INR","members":["Ana","Ben","Cy"]}'

curl -s localhost:8000/api/groups/<group-id>/expenses -H 'Content-Type: application/json' \
  -d '{"description":"Villa","amount":"9000","paid_by":1,"split_type":"equal",
       "participants":[{"member":1},{"member":2},{"member":3}]}'

curl -s localhost:8000/api/groups/<group-id>     # balances and settlements
```
For other split types, give each participant a `value`, e.g.
`"split_type":"percentage","participants":[{"member":1,"value":"60"},{"member":2,"value":"40"}]`.

## API
| Method | Path |
|---|---|
| GET, POST | `/api/groups` |
| GET, DELETE | `/api/groups/{id}` |
| POST | `/api/groups/{id}/members` |
| DELETE | `/api/groups/{id}/members/{member}` |
| POST | `/api/groups/{id}/expenses` |
| PUT, DELETE | `/api/groups/{id}/expenses/{expense}` |
| POST | `/api/groups/{id}/payments` |
| DELETE | `/api/groups/{id}/payments/{payment}` |
| GET | `/api/groups/{id}/export.csv` |

## Tests
```bash
cd backend && DJANGO_DEBUG=1 python manage.py test
cd frontend && npm test && npm run typecheck
```

## Limitations
There are **no user accounts**: anyone who can reach the app can see and change every
group. Run it locally or on a trusted network. Add authentication before putting it
on the internet.