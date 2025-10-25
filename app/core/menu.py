# =====================================================================
# FILE: app/core/menus.py
# =====================================================================

menus_by_role = {
    # -----------------------------------------------------------------
    # Super Administrator
    # -----------------------------------------------------------------
    "superadmin": [
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "projects", "label": "Projects", "path": "/projects"},
        {"key": "tasks", "label": "Tasks", "path": "/tasks"},
        {"key": "technicians", "label": "Technicians", "path": "/technicians"},
        {"key": "inventory", "label": "Inventory", "path": "/inventory"},
        {"key": "procurement", "label": "Procurement", "path": "/procurement"},
        {"key": "finance", "label": "Finance", "path": "/finance"},
        {"key": "hr", "label": "Human Resources", "path": "/hr"},
        {"key": "crm", "label": "CRM & Marketing", "path": "/crm"},
        {"key": "workflows", "label": "Workflows", "path": "/workflows"},
        {"key": "settings", "label": "System Settings", "path": "/settings"},
    ],

    # -----------------------------------------------------------------
    # Admin (general management)
    # -----------------------------------------------------------------
    "admin": [
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "finance", "label": "Finance", "path": "/finance"},
        {"key": "hr", "label": "HR", "path": "/hr"},
        {"key": "procurement", "label": "Procurement", "path": "/procurement"},
        {"key": "inventory", "label": "Inventory", "path": "/inventory"},
        {"key": "technicians", "label": "Technicians", "path": "/technicians"},
        {"key": "marketing", "label": "Marketing", "path": "/marketing"},
        {"key": "workflows", "label": "Workflows", "path": "/workflows"},
    ],

    # -----------------------------------------------------------------
    # Finance
    # -----------------------------------------------------------------
    "finance": [
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "payouts", "label": "Payouts", "path": "/finance/payouts"},
        #{"key": "payments", "label": "Payments", "path": "/finance/payments"},
        {"key": "approvals", "label": "Approvals", "path": "/workflows/finance"},
        {"key": "reports", "label": "Reports", "path": "/finance/reports"},
    ],
    "finance_manager": [  # alias
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "payouts", "label": "Payouts", "path": "/finance/payouts"},
        {"key": "payments", "label": "Payments", "path": "/finance/payments"},
        {"key": "approvals", "label": "Approvals", "path": "/workflows/finance"},
        {"key": "reports", "label": "Reports", "path": "/finance/reports"},
    ],

    # -----------------------------------------------------------------
    # Human Resources
    # -----------------------------------------------------------------
    "hr": [
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "employees", "label": "Employees", "path": "/hr/employees"},
        {"key": "leave", "label": "Leave Requests", "path": "/hr/leaves"},
        {"key": "complaints", "label": "Complaints", "path": "/hr/complaints"},
        {"key": "payouts", "label": "Payouts", "path": "/hr/payouts"},
        {"key": "approvals", "label": "Approvals", "path": "/workflows/hr"},
    ],
    "hr_manager": [  # alias
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "employees", "label": "Employees", "path": "/hr/employees"},
        {"key": "leave", "label": "Leave Requests", "path": "/hr/leaves"},
        {"key": "complaints", "label": "Complaints", "path": "/hr/complaints"},
        {"key": "payouts", "label": "Payouts", "path": "/hr/payouts"},
        {"key": "approvals", "label": "Approvals", "path": "/workflows/hr"},
    ],

    # -----------------------------------------------------------------
    # Procurement
    # -----------------------------------------------------------------
    "procurement": [
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "suppliers", "label": "Suppliers", "path": "/procurement/suppliers"},
        {"key": "purchases", "label": "Purchases", "path": "/procurement/purchases"},
        {"key": "inventory", "label": "Inventory", "path": "/inventory"},
        {"key": "approvals", "label": "Approvals", "path": "/workflows/procurement"},
    ],
    "procurement_officer": [  # alias
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "suppliers", "label": "Suppliers", "path": "/procurement/suppliers"},
        {"key": "purchases", "label": "Purchases", "path": "/procurement/purchases"},
        {"key": "inventory", "label": "Inventory", "path": "/inventory"},
        {"key": "approvals", "label": "Approvals", "path": "/workflows/procurement"},
    ],

    "project_manager": [
    {"label": "Dashboard", "path": "/dashboard"},
    {"label": "Projects", "path": "/projects"},
    {"label": "Tasks", "path": "/tasks"},
    {"label": "Team Management", "path": "/team"},
    {"label": "Approvals", "path": "/approvals"},
    {"label": "Reports", "path": "/reports"},
    ],

    "lead_technician": [
    {"label": "Dashboard", "path": "/dashboard"},
    {"label": "My Team Tasks", "path": "/technician/team-tasks"},
    {"label": "BOM Requests", "path": "/bom/requests"},
    {"label": "Escalations", "path": "/technician/escalations"},
    {"label": "Approvals", "path": "/approvals"},
    {"label": "Reports", "path": "/reports"},],

    # -----------------------------------------------------------------
    # Technician
    # -----------------------------------------------------------------
    "technician": [
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "tasks", "label": "My Tasks", "path": "/tasks"},
        {"key": "reports", "label": "Reports", "path": "/technician/reports"},
        {"key": "attendance", "label": "Attendance", "path": "/technician/attendance"},
    ],

    # -----------------------------------------------------------------
    # Marketing / Sales
    # -----------------------------------------------------------------
    "marketing": [
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "leads", "label": "Leads", "path": "/marketing/leads"},
        {"key": "campaigns", "label": "Campaigns", "path": "/marketing/campaigns"},
        {"key": "analytics", "label": "Marketing Analytics", "path": "/marketing/analytics"},
    ],
    "sales_marketing": [  # alias
        {"key": "dashboard", "label": "Dashboard", "path": "/"},
        {"key": "leads", "label": "Leads", "path": "/marketing/leads"},
        {"key": "campaigns", "label": "Campaigns", "path": "/marketing/campaigns"},
        {"key": "analytics", "label": "Marketing Analytics", "path": "/marketing/analytics"},
    ],

    # -----------------------------------------------------------------
    # Project Manager
    # -----------------------------------------------------------------
    #"project_manager": [
    #    {"key": "dashboard", "label": "Dashboard", "path": "/"},
    #    {"key": "projects", "label": "Projects", "path": "/projects"},
    #    {"key": "tasks", "label": "Tasks", "path": "/tasks"},
    #    {"key": "finance", "label": "Finance Overview", "path": "/finance"},
    #],
}

# ----------------------------------------------------------------------
# Default menu fallback for users without assigned role
# ----------------------------------------------------------------------
default_menu = [
    {"key": "dashboard", "label": "Dashboard", "path": "/"},
    {"key": "profile", "label": "My Profile", "path": "/profile"},
]
