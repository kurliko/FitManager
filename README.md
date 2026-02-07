# FitManager - Gym Management System 🏋️‍♂

  ![Dashboard Preview](DOC/screenshots/Dashboard.png)

**FitManager** is a comprehensive web application for managing gym operations, built with **Python (Flask)** and **PostgreSQL**.

  

This project was developed as a university coursework to demonstrate advanced database concepts. Unlike typical CRUD applications, FitManager delegates critical business logic directly to the database layer using **SQL Triggers** and **Views**, ensuring data integrity and high performance.

  

![Dashboard Preview](DOC/screenshots/Dashboard.png)

*(Note: The application interface is in Polish, as per the requirements of the university course.)*

  

---

  

##  Key Features

  

###  Database-Level Logic (SQL)

The core strength of this project lies in its use of raw SQL, Triggers, and Stored Procedures instead of an ORM:

  

*  **Smart Validation (Triggers):**

*  **Promotion Limits:** Automatically blocks sales of "Limited Edition" passes once the quota is reached (preventing overselling).

*  **Contract Overlap:** Prevents the creation of overlapping active contracts for the same client.

*  **Process Automation:**

*  **Maintenance Status:** Reporting a failure automatically updates the equipment status to "In Repair" (`W naprawie`) via a database trigger.

*  **Advanced Reporting (Views):**

*  **Financial Reports:** Aggregated monthly revenue data.

*  **Bestsellers Analysis:** Uses `HAVING` clauses to filter and identify the most profitable pass types.

*  **Active Members:** Real-time view of members with valid contracts, filtering out expired history.

  

###  Application Features

*  **Role-Based Access Control:** Secure login system with distinct views for **Administrators** (Full Edit Access) and **Guests** (Read-Only Mode).

*  **Dynamic Pricing Engine:** JavaScript-based frontend calculator that updates prices in real-time based on selected discounts (Student/Senior) and location scope.

*  **Universal Forms:** A dynamic form generation system for dictionary tables, streamlining the addition of new categories.

  

---

  

##  Tech Stack

  

*  **Backend:** Python 3.12, Flask

*  **Database:** PostgreSQL 14+

*  **Database Driver:**  `psycopg2` (Raw SQL implementation)

*  **Frontend:** HTML5, Bootstrap 5, Jinja2 Templates

*  **Tools:** DBeaver, Git

  

---

  

##  Project Structure

  

```

PROJEKT/

├── DOC/ # Documentation & SQL Scripts

│ ├── database/ # SQL DDL scripts and Seed data

│ ├── diagrams/ # ERD and DFD diagrams

│ └── screenshots/ # Application screenshots

├── SRC/ # Source Code

│ ├── templates/ # HTML/Jinja2 templates

│ ├── static/ # CSS/JS files

│ └── app.py # Main Flask application entry point

├── requirements.txt # Python dependencies

└── README.md # Project documentation

 ```


---

## Installation & Setup Guide

Follow these steps to get **FitManager** up and running on your local machine.

### 1. Clone the Repository
First, download the source code to your local directory:


```bash
git clone [https://github.com/kurliko/FitManager.git](https://github.com/kurliko/FitManager.git)
cd FitManager
```

### 2. Environment Setup
Create and activate a virtual environment to keep your dependencies isolated.

* **Windows:**
```bash
python -m venv venv
.\venv\Scripts\activate
```

* **macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
Install all required libraries using `pip`:

```bash
pip install -r requirements.txt
```

### 4. Database Configuration
Ensure **PostgreSQL** is installed and running, then:

1.  Create a new database named `silownia_db`.
2.  Navigate to `DOC/database/` and execute the SQL scripts:
    * Execute the **DDL script** first (tables, triggers, and views).
    * (Optional) Execute the **seed script** to populate the system with demo data.

### 5. Application Credentials
Update the connection details in `SRC/app.py` to match your local environment:

```python
DB_CONFIG = {
    'host': 'localhost',
    'database': 'silownia_db',
    'user': 'YOUR_POSTGRES_USER',
    'password': 'YOUR_POSTGRES_PASSWORD',
    'port': '5432'
}
```

### 6. Launching the System
Navigate to the source directory and start the Flask development server:

```bash
cd SRC
python app.py
```

> **Note:** The application will be live at: [http://127.0.0.1:5000/](http://127.0.0.1:5000/)

---

## Database Design

### Entity Relationship Diagram (ERD)
The database architecture is fully normalized to **3NF** to ensure data consistency and eliminate redundancy.

![Database ERD](DOC/diagrams/ERD.png)

---

##  License
This project was developed for educational purposes as part of a university curriculum.
