# PERSEPHONE
### Possibility Turns Reality

A Django-powered e-commerce platform designed to deliver a refined and convenient online shopping experience.

## About the Project

PERSEPHONE is a luxury-inspired e-commerce website that brings together multiple shopping categories under one platform. It offers customers a curated shopping experience with an elegant interface, user-friendly navigation and essential e-commerce functionality.

## Key Features

- **User Authentication:** Registration, login, logout and password recovery.
- **User Account:** Profile management and multiple saved addresses.
- **Product Catalogue:** Browse products across six categories.
- **New Arrivals:** Discover recently introduced products.
- **Featured Products:** Explore selected products.
- **Special Edition:** Access exclusive curated collections.
- **Wishlist:** Save and manage favourite products.
- **Shopping Bag:** Add products, modify quantities and remove items.
- **Checkout:** Place orders using Cash on Delivery.
- **Order Management:** View order history, order details and estimated delivery information.
- **Order Tracking:** Track order progress and cancellation eligibility.
- **Notifications:** Receive order-related notifications.
- **Search:** Find products using the website search functionality.
- **Information Pages:** About Us, Contact, Privacy Policy and Terms & Conditions.

## Product Categories

1. Beauty
2. Fashion
3. Jewellery
4. Accessories
5. Lifestyle
6. Home & Living

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Django |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite (local development) |
| Authentication | Django Authentication |
| Styling | Custom CSS |
| Version Control | Git and GitHub |

## Project Structure

```text
PERSEPHONE/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── store/
│   ├── migrations/
│   ├── management/
│   │   └── commands/
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   └── admin.py
│
├── templates/
│   └── store/
│
├── static/
│   └── store/
│       ├── css/
│       ├── js/
│       └── images/
│
├── manage.py
├── requirements.txt
└── .gitignore
```

## Installation and Setup

### Prerequisites

- Python
- Git
- Visual Studio Code (recommended)

### 1. Clone the repository

```bash
git clone https://github.com/prarthanaml/CodeAlpha_Persephone_Ecommerce.git
cd CodeAlpha_Persephone_Ecommerce
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root directory.

Configure the following variables:

```env
DJANGO_SECRET_KEY=your_secret_key
EMAIL_HOST_USER=your_email_address
EMAIL_HOST_PASSWORD=your_email_app_password
```

Never upload your `.env` file or expose secret credentials publicly.

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Create an administrator account

```bash
python manage.py createsuperuser
```

### 7. Start the development server

```bash
python manage.py runserver
```

Open the application at:

http://127.0.0.1:8000/

## Order Management

PERSEPHONE includes a Django management command for automatic order-status progression:

```bash
python manage.py update_order_statuses
```

Cloud-based scheduling of this command is planned as part of production deployment. The production system is intended to run independently of the user's personal computer.

## Security

- Environment variables are used for sensitive configuration.
- Secret files and the local database are excluded through `.gitignore`.
- Password management uses Django's authentication framework.
- Production deployment requires appropriate security settings.

## Project Contact

**Email:** teampersephone13@gmail.com

## Repository

[PERSEPHONE – GitHub](https://github.com/prarthanaml/CodeAlpha_Persephone_Ecommerce)

---

*PERSEPHONE – Possibility Turns Reality.*
