# E-Health Insurance Management System

A Python desktop application based on the project presentation.

## Features
- Admin login (demo credentials below)
- Customer registration and health profile
- Risk classification and sample premium calculation
- SQLite database with four related tables:
  - `Customers`
  - `Health_Profile`
  - `Policies`
  - `Renewals`
- Issue, search, and renew policies
- Active/Expired policy status tracking
- Export Customers, Policies, and Renewals to Excel

## Requirements
- Python 3.9 or newer
- Tkinter (included with most standard Python installations)
- openpyxl (for Excel export)

## Run the project

```bash
pip install -r requirements.txt
python main.py
```

## Demo login
- Username: `admin`
- Password: `admin123`

Change the demo credentials before using this application beyond a classroom demonstration.

## Sample risk rules used in this project
- Hard Decline: age greater than 65 or BMI greater than 35
- High: diabetes and blood pressure together
- Medium: smoker, age 45 or above, diabetes, blood pressure, or BMI 30 or above
- Low: otherwise

The premium calculation is a simplified academic demonstration formula. It is not an actual insurance underwriting or pricing model.

## Database
The SQLite database file `health_insurance.db` is created automatically in the same folder the first time the application runs. Do not upload a database containing real personal or medical information to a public GitHub repository.

## GitHub upload
1. Create a new repository on GitHub, for example `e-health-insurance-management`.
2. Upload `main.py`, `requirements.txt`, `README.md`, and `.gitignore`.
3. Commit the files.
4. Run the program locally using the commands above.
