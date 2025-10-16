# ISP ERP - FastAPI Starter with Auth + RBAC
# Complete project structure with implementation

"""
Project Structure:
==================
isp_erp/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app entry point
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py          # Settings & environment vars
│   │   ├── security.py        # JWT & password handling
│   │   ├── database.py        # SQLAlchemy setup
│   │   └── deps.py            # Dependency injection
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py            # User & Role models
│   │   ├── project.py         # Project & Task models
│   │   ├── inventory.py       # Product & Supplier models
│   │   ├── finance.py         # Purchase & Payment models
│   │   └── marketing.py       # Lead & Campaign models
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py            # Pydantic schemas
│   │   ├── auth.py
│   │   ├── project.py
│   │   └── ...
│   ├── api/
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py        # Login, register endpoints
│   │   │   ├── users.py
│   │   │   ├── projects.py
│   │   │   ├── tasks.py
│   │   │   ├── inventory.py
│   │   │   ├── finance.py
│   │   │   └── marketing.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── user_service.py
│   │   ├── project_service.py
│   │   └── ...
│   └── middleware/
│       ├── __init__.py
│       └── rbac.py            # Role-based access control
├── alembic/                    # Database migrations
├── tests/
├── .env.example
├── requirements.txt
└── README.md

Installation:
=============
1. Create virtual environment:
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate

2. Install dependencies:
   pip install -r requirements.txt

3. Setup database:
   alembic upgrade head

4. Create first admin user:
   python -m app.scripts.create_admin

5. Run server:
   uvicorn app.main:app --reload
