# Florist Portal Management System (FPMS)
Academic mini-project: Ananya Halder, 13000125233.

## Run on Windows
1. Install Python 3.11 or newer from python.org (enable Add Python to PATH).
2. Open this folder in VS Code or Command Prompt.
3. Run `py -m pip install -r requirements.txt`, then `py app.py`.
4. Open http://127.0.0.1:5000/ in your browser.
5. Admin demo password: `florist-demo` (local academic demo only).

Alternatively double-click RUN_FPMS.bat. The SQLite database is created automatically with sample products. To run isolated checks: `py test_smoke.py`. The included test_results.json records 20 passing automated checks from the development environment.

## Demonstration
Select a product, enter quantity and gift message, open cart, proceed to checkout, enter a fictional recipient/address and a future delivery date, choose a slot, and select simulated authorization success. Show receipt. Open Florist admin, sign in, scroll to Orders, change status to Processing, and open My orders to see the new state. A failed simulated payment is also available. Never enter real payment credentials.

## Limitations
Payment and delivery are simulated. Guest orders are tied to browser session; sessions reset after server restart unless FPMS_SECRET is set. No customer registration/profile, external payment authorization, courier API, external notification, advanced search filters, cancellation restocking or production security. The shared admin password is for the local demo only. Do not expose this development server publicly. A real deployment requires authentication, CSRF protection and security review.

## Optional Windows EXE
Run BUILD_EXE.bat on Windows with Python and an internet connection. It installs PyInstaller and builds a single executable. This Windows-only build has not been verified in the development environment. Run dist\FPMS.exe and open http://127.0.0.1:5000/.

## GitHub
Create a repository named FPMS and upload app.py, requirements.txt, test_smoke.py, README.md, .gitignore and the two batch files. Do not upload florist.db or credentials. Copy the actual repository URL into FPMS.txt. GitHub is for source hosting; the backend runs locally.
