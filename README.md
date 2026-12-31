# Ecommerce Management System

A simple e-commerce web application built with Python, Flask, Jinja templates, SQLite, HTML, and CSS. It supports user accounts, product browsing, a shopping cart, simulated checkout, order tracking, inventory management, and an administrator dashboard.

## Features

- User registration and login
- Password hashing
- Product catalog with name and description search
- Shopping cart with stock validation
- Simulated checkout and order creation
- Order history and order cancellation
- Automatic inventory updates after checkout and cancellation
- Administrator dashboard with order and revenue counts
- Administrator product, pricing, and inventory management

## Tech Stack

- Python
- Flask
- SQLite
- Jinja2
- HTML and CSS

## Prerequisites

- Python 3.10 or newer
- `pip`

## Installation

Clone the repository:

```bash
git clone https://github.com/aadi172001/ecommerce-management-system.git
cd ecommerce-management-system
```

Create and activate a virtual environment:

**Windows:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Running the Application

Start the Flask development server:

```bash
python pythonproject.py
```

Open http://127.0.0.1:5000 in your browser.

The application creates `store.db` automatically on first request and seeds it with sample products. Set a strong session secret before running in a shared or production environment:

**Windows PowerShell:**

```powershell
$env:STORE_SECRET_KEY="replace-with-a-random-secret"
python pythonproject.py
```

**macOS/Linux:**

```bash
export STORE_SECRET_KEY="replace-with-a-random-secret"
python pythonproject.py
```

## Default Administrator Account

The database setup creates the following development account:

- **Email:** `admin@example.com`
- **Password:** `admin123`

Change or remove these development credentials before deploying the application.

## Project Structure

```text
ecommerce-management-system/
├── pythonproject.py     # Flask application and routes
├── requirements.txt     # Python dependencies
├── static/
│   ├── style.css
│   └── images/
└── templates/
    ├── base.html
    ├── catalog.html
    ├── register.html
    ├── login.html
    ├── cart.html
    ├── orders.html
    └── admin.html
```

## Notes

- Checkout uses a simulated payment flow; no real payment provider is integrated.
- The Flask development server is intended for development, not production deployment.
- `store.db` is ignored by Git and is created locally when the application runs.
