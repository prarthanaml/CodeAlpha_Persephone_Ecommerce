# PERSEPHONE
### Possibility Turns Reality

A Django-powered e-commerce platform designed to deliver a refined and convenient online shopping experience.

**Live Website:** [https://persephone-vn8s.onrender.com](https://persephone-vn8s.onrender.com)  
**GitHub Repository:** [CodeAlpha_Persephone_Ecommerce](https://github.com/prarthanaml/CodeAlpha_Persephone_Ecommerce)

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
- **Order Tracking:** View simulated order progress and cancellation eligibility.
- **Automatic Order Updates:** A scheduled GitHub Actions workflow runs the Django order-status management command in the cloud.
- **Notifications:** Receive order-related notifications.
- **Search:** Find products using live product search.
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
| Frontend | HTML, CSS, JavaScript, Django Templates |
| Local Development Database | SQLite |
| Production Database | Neon PostgreSQL |
| Hosting | Render |
| Static File Serving | WhiteNoise |
| Web Server | Gunicorn |
| Scheduled Automation | GitHub Actions |
| Authentication | Django Authentication |
| Version Control | Git and GitHub |

## Production Deployment

The application is deployed on Render and uses Neon PostgreSQL as its production database. Local development can continue using SQLite.

- **Live application:** [PERSEPHONE](https://persephone-vn8s.onrender.com)
- **Application hosting:** Render
- **Production database:** Neon PostgreSQL
- **Static files:** Collected and served using WhiteNoise
- **Order-status automation:** GitHub Actions scheduled workflow

### Automatic Order-Status Updates

The project includes a Django management command:

```bash
python manage.py update_order_statuses
```

The GitHub Actions workflow **PERSEPHONE automatic order updates** runs this command on a 15-minute schedule using the production database credentials stored as GitHub repository secrets. It runs on GitHub-hosted runners, so the developer's personal computer does not need to remain switched on.

Scheduled workflow runs may occasionally be delayed by GitHub Actions.

## Project Structure

```text
PERSEPHONE/
│
├── .github/
│   └── workflows/
│       ├── import-neon-data.yml
│       └── persephone-order-status-scheduler.yml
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

## Installation and Local Setup

### Prerequisites

- Python
- Git
- Visual Studio Code (recommended)

### 1. Clone the repository

```bash
git clone https://github.com/prarthanaml/CodeAlpha_Persephone_Ecommerce.git
cd CodeAlpha_Persephone_Ecommerce
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root directory. Set the required values for your local environment:

```env
DJANGO_SECRET_KEY=your_secret_key
DJANGO_DEBUG=True
EMAIL_HOST_USER=your_email_address
EMAIL_HOST_PASSWORD=your_email_app_password
```

For local development, omit `DATABASE_URL` to use SQLite. To connect to a PostgreSQL database, configure `DATABASE_URL` in the environment.

Never upload `.env` or expose secret credentials publicly.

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

Open the application at [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

## Render Deployment Configuration

The production service uses the following commands:

**Build command**

```bash
pip install -r requirements.txt && python manage.py collectstatic --noinput
```

**Start command**

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
```

Configure production secrets and environment-specific settings in the hosting provider's environment-variable settings. Do not put secret values in this README or commit them to the repository.

## Security

- Sensitive configuration is supplied through environment variables.
- `.env`, local database files and private migration payloads are excluded from version control.
- Authentication and password management use Django's authentication framework.
- Production uses PostgreSQL and HTTPS-aware Django settings.
- GitHub Actions accesses production credentials through repository secrets.

## Project Contact

**Email:** teampersephone13@gmail.com

## Links

- [Live Website](https://persephone-vn8s.onrender.com)
- [GitHub Repository](https://github.com/prarthanaml/CodeAlpha_Persephone_Ecommerce)

---

*PERSEPHONE – Possibility Turns Reality.*
