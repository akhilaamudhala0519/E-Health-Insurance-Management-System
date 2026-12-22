# 🏥 E-Health Insurance Management System

A Python-based desktop application designed to simplify health insurance management through customer registration, health risk assessment, premium calculation, policy management, and automated report generation.

This project uses **Python, Tkinter, and SQLite** to provide a user-friendly interface for managing health insurance operations.

---

## 📌 Project Overview

The E-Health Insurance Management System is a desktop application developed to manage essential health insurance activities efficiently.

The application allows administrators to register customers, maintain their health profiles, assess health risks, calculate sample insurance premiums, issue policies, and track policy renewals.

It also provides Excel export functionality for maintaining and analyzing customer and policy records.

---

## ✨ Key Features

- **Admin Authentication:** Secure login interface for administrator access.
- **Customer Management:** Register and maintain customer information.
- **Health Profile Management:** Store customer health-related details.
- **Risk Assessment:** Classify customers based on predefined health risk rules.
- **Premium Calculation:** Calculate sample insurance premiums based on risk classification.
- **Policy Management:** Issue and search insurance policies.
- **Policy Renewal:** Manage policy renewals and track expiration status.
- **Status Tracking:** Identify active and expired insurance policies.
- **Excel Reporting:** Export customer, policy, and renewal records to Excel files.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Tkinter | Graphical User Interface |
| SQLite3 | Database management |
| openpyxl | Excel report generation |
| SQL | Database operations |

---

## 🗄️ Database Structure

The application uses an SQLite database named `health_insurance.db`.

It contains four related tables:

1. **Customers** – Stores customer information.
2. **Health_Profile** – Maintains customer health details.
3. **Policies** – Stores insurance policy information.
4. **Renewals** – Maintains policy renewal records.

The database is automatically created when the application runs for the first time.

---

## ⚙️ Installation and Setup

### Prerequisites

Make sure you have installed:

- Python 3.9 or newer
- pip package manager
- Tkinter

### Step 1: Clone the Repository

```bash
git clone https://github.com/akhilaamudhala0519/E-Health-Insurance-Management-System.git
```

### Step 2: Navigate to the Project Directory

```bash
cd E-Health-Insurance-Management-System
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Application

```bash
python main.py
```

---

## 🔐 Demo Login Credentials

Use the following credentials to access the application:

| Field | Credentials |
|---|---|
| Username | admin |
| Password | admin123 |

**Note:** These are demonstration credentials intended for academic purposes. Change them before using the application beyond a classroom demonstration.

---

## 📊 Health Risk Classification

The application uses predefined rules to classify customer health risks.

| Risk Category | Conditions |
|---|---|
| Hard Decline | Age greater than 65 or BMI greater than 35 |
| High | Diabetes and blood pressure together |
| Medium | Smoker, age 45 or above, diabetes, blood pressure, or BMI 30 or above |
| Low | Customers who do not meet the above conditions |

**Note:** The premium calculation is a simplified academic demonstration formula. It is not an actual insurance underwriting or pricing model.

---

## 📂 Project Files

| File | Description |
|---|---|
| `main.py` | Main Python application |
| `requirements.txt` | Required Python dependencies |
| `README.md` | Project documentation |
| `health_insurance.db` | SQLite database created automatically at runtime |

---

## 🔒 Data Privacy

- The application is developed for academic demonstration purposes.
- Avoid uploading real customer or medical information.
- Do not publish sensitive database files or confidential information.
- Demo credentials should be changed before any real-world deployment.

---

## 🎯 Project Objective

The main objective of this project is to demonstrate the practical implementation of Python GUI development, database connectivity, health risk classification, premium calculation, and report generation in a desktop-based application.

---

## 👩‍💻 Developer

**Akhila Amudala**

GitHub: [@akhilaamudhala0519](https://github.com/akhilaamudhala0519)

---

⭐ If you find this project interesting, feel free to explore the repository!
