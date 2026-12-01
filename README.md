# Warehouse Management System – Backend

A Django REST Framework backend for managing warehouse inventory, pallet storage, location occupancy, stock operations, and shuttle operations.

The system provides REST APIs for warehouse operations, role-based access control, inventory tracking, and occupancy management. It is designed around a 5×5 warehouse grid with 24 storage locations and a dedicated transfer point.

## Features

- **Warehouse Management:** Manage warehouse locations and their occupancy status.
- **Pallet Management:** Load and unload pallets while maintaining pallet identification and storage information.
- **Product Management:** Maintain product details and associate products with pallets.
- **Occupancy Tracking:** Track available and occupied locations with historical occupancy records.
- **Stock Operations:** Maintain records of warehouse loading and unloading activities.
- **Shuttle Management:** Manage shuttle information, operational status, and battery levels.
- **Authentication & Authorization:** Custom user model with role-based permissions.
- **Data Integrity:** Database transactions and validation for reliable warehouse operations.

## Technology Stack

| Component | Technology |
|---|---|
| REST API | Django REST Framework |
| Language | Python |
| Database | SQLite |
| Authentication | Django Authentication / DRF |
| Testing | Django Test Framework |
| Version Control | Git and GitHub |

## Project Architecture

The backend consists of two primary Django applications:

**Accounts**
- Custom user model.
- User authentication and management.
- Role-based permissions.
- User serializers and API endpoints.

**Warehouse**
- Warehouse location management.
- Pallet and product management.
- Occupancy history tracking.
- Stock operation records.
- Shuttle management.

The `config` package handles the main Django configuration, application settings, and URL routing.

## Database Design

The following Entity Relationship Diagram (ERD) illustrates the database structure, including the entities, their attributes, and relationships.

### Entity Relationship Diagram

![Warehouse Management System ERD](warehouse_management_ERD.png)

## API Functionality

The backend exposes REST API endpoints through Django REST Framework.

The APIs cover:

- User authentication and management.
- Warehouse location and occupancy information.
- Pallet loading and unloading.
- Product information.
- Stock operation history.
- Shuttle information and status.

Refer to the following files for API routes and implementation:

- `accounts/urls.py`
- `warehouse/urls.py`
- `config/urls.py`

## Installation and Setup

### Prerequisites

- Python 3.10 or later (depending on dependency compatibility).
- pip
- Git

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd <YOUR_REPOSITORY_DIRECTORY>
```

### 2. Create and Activate a Virtual Environment

Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Apply Database Migrations

```bash
python manage.py migrate
```

## Database Initialization

The project includes custom Django management commands for populating initial users and warehouse data.

Run the following commands in dependency order:

```bash
python manage.py populate_users
python manage.py populate_warehouse
python manage.py populate_products
python manage.py populate_pallets
python manage.py populate_occupancy
python manage.py populate_shuttles
python manage.py populate_stock_operations
```

Alternatively, the provided SQLite data can be loaded using:

```bash
python manage.py loaddata sqlite_data_backup.json
```

## Running the Application

Start the Django development server:

```bash
python manage.py runserver
```

The backend will be available at:

```text
http://127.0.0.1:8000/
```

