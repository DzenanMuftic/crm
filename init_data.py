from models import User, Company, SuggestionRule, Activity, db
from data_processing import create_default_suggestion_rules, apply_suggestion_rules
import json
from datetime import datetime, timedelta

def initialize_demo_data():
    """
    Initialize the database with demo users and sample data
    Only runs if the database is empty
    """
    # Check if users already exist
    if User.query.count() > 0:
        return
    
    print("Initializing demo data...")
    
    # Create demo users
    create_demo_users()
    
    # Create demo companies
    create_demo_companies()
    
    # Create default suggestion rules
    create_default_suggestion_rules()
    
    # Apply suggestions to demo companies
    apply_suggestion_rules()
    
    # Create some demo activities
    create_demo_activities()
    
    print("Demo data initialized successfully!")

def create_demo_users():
    """Create demo users for testing"""
    users = [
        {
            'username': 'hq_user1',
            'password': 'pass123',
            'role': 'HQ',
            'full_name': 'John Smith',
            'email': 'john.smith@bank.com'
        },
        {
            'username': 'branch_manager1',
            'password': 'pass123',
            'role': 'BranchManager',
            'full_name': 'Sarah Johnson',
            'email': 'sarah.johnson@bank.com'
        },
        {
            'username': 'branch_manager2',
            'password': 'pass123',
            'role': 'BranchManager',
            'full_name': 'Michael Brown',
            'email': 'michael.brown@bank.com'
        },
        {
            'username': 'sales_manager1',
            'password': 'pass123',
            'role': 'SalesManager',
            'full_name': 'Emily Davis',
            'email': 'emily.davis@bank.com'
        },
        {
            'username': 'sales_manager2',
            'password': 'pass123',
            'role': 'SalesManager',
            'full_name': 'David Wilson',
            'email': 'david.wilson@bank.com'
        },
        {
            'username': 'sales_manager3',
            'password': 'pass123',
            'role': 'SalesManager',
            'full_name': 'Lisa Anderson',
            'email': 'lisa.anderson@bank.com'
        }
    ]
    
    for user_data in users:
        user = User(
            username=user_data['username'],
            role=user_data['role'],
            full_name=user_data['full_name'],
            email=user_data['email']
        )
        user.set_password(user_data['password'])
        db.session.add(user)
    
    db.session.commit()

def create_demo_companies():
    """Create demo companies with varied data"""
    companies = [
        {
            'name': 'TechStart Solutions',
            'address': '123 Innovation Drive',
            'municipality': 'Austin',
            'industry': 'Technology',
            'revenue': 250000,
            'num_employees': 8,
            'profit_loss': 50000
        },
        {
            'name': 'BuildRight Construction',
            'address': '456 Builder Ave',
            'municipality': 'Houston',
            'industry': 'Construction',
            'revenue': 800000,
            'num_employees': 25,
            'profit_loss': -20000
        },
        {
            'name': 'Green Foods Market',
            'address': '789 Organic Street',
            'municipality': 'Austin',
            'industry': 'Retail',
            'revenue': 180000,
            'num_employees': 12,
            'profit_loss': 25000
        },
        {
            'name': 'MetalWorks Manufacturing',
            'address': '321 Industrial Blvd',
            'municipality': 'Dallas',
            'industry': 'Manufacturing',
            'revenue': 1200000,
            'num_employees': 45,
            'profit_loss': 180000
        },
        {
            'name': 'QuickFix Auto Repair',
            'address': '654 Service Road',
            'municipality': 'Houston',
            'industry': 'Automotive',
            'revenue': 95000,
            'num_employees': 4,
            'profit_loss': 15000
        },
        {
            'name': 'Global Import Export',
            'address': '987 Trade Center',
            'municipality': 'Dallas',
            'industry': 'Import/Export',
            'revenue': 2500000,
            'num_employees': 35,
            'profit_loss': 300000
        },
        {
            'name': 'Artisan Bakery Co',
            'address': '147 Main Street',
            'municipality': 'Austin',
            'industry': 'Food Service',
            'revenue': 75000,
            'num_employees': 6,
            'profit_loss': 8000
        },
        {
            'name': 'CloudNet IT Services',
            'address': '258 Tech Park',
            'municipality': 'Dallas',
            'industry': 'Technology',
            'revenue': 450000,
            'num_employees': 15,
            'profit_loss': 85000
        },
        {
            'name': 'Premier Consulting Group',
            'address': '369 Business Plaza',
            'municipality': 'Houston',
            'industry': 'Consulting',
            'revenue': 320000,
            'num_employees': 10,
            'profit_loss': 75000
        },
        {
            'name': 'Urban Landscaping',
            'address': '741 Garden Way',
            'municipality': 'Austin',
            'industry': 'Landscaping',
            'revenue': 140000,
            'num_employees': 8,
            'profit_loss': -5000
        },
        {
            'name': 'Precision Tool Works',
            'address': '852 Factory Lane',
            'municipality': 'Houston',
            'industry': 'Manufacturing',
            'revenue': 680000,
            'num_employees': 20,
            'profit_loss': 95000
        },
        {
            'name': 'Elite Security Services',
            'address': '963 Guard Station',
            'municipality': 'Dallas',
            'industry': 'Security',
            'revenue': 220000,
            'num_employees': 18,
            'profit_loss': 30000
        }
    ]
    
    for company_data in companies:
        company = Company(**company_data)
        company.status = 'New'
        db.session.add(company)
    
    db.session.commit()
    
    # Assign some companies to demonstrate the workflow
    assign_demo_companies()

def assign_demo_companies():
    """Assign some demo companies to branch managers and sales managers"""
    
    # Get users
    branch_manager1 = User.query.filter_by(username='branch_manager1').first()
    branch_manager2 = User.query.filter_by(username='branch_manager2').first()
    sales_manager1 = User.query.filter_by(username='sales_manager1').first()
    sales_manager2 = User.query.filter_by(username='sales_manager2').first()
    
    # Get companies
    austin_companies = Company.query.filter_by(municipality='Austin').limit(4).all()
    houston_companies = Company.query.filter_by(municipality='Houston').limit(4).all()
    
    # Assign Austin companies to branch_manager1
    for i, company in enumerate(austin_companies):
        company.assigned_branch = branch_manager1.id
        company.status = 'Assigned'
        
        # Assign first 2 to sales_manager1
        if i < 2:
            company.assigned_to = sales_manager1.id
            company.status = 'Suspect'
    
    # Assign Houston companies to branch_manager2
    for i, company in enumerate(houston_companies):
        company.assigned_branch = branch_manager2.id
        company.status = 'Assigned'
        
        # Assign first 2 to sales_manager2
        if i < 2:
            company.assigned_to = sales_manager2.id
            company.status = 'Suspect'
    
    # Demonstrate some progression in the pipeline
    if austin_companies:
        # First Austin company - make it a prospect
        austin_companies[0].status = 'Prospect'
        austin_companies[0].decision_maker_name = 'Alex Rodriguez'
        austin_companies[0].decision_maker_contact = 'alex@techstart.com'
        austin_companies[0].meeting_scheduled = datetime.utcnow() + timedelta(days=3)
        
        # Second Austin company - make it unqualified
        if len(austin_companies) > 1:
            austin_companies[1].status = 'Unqualified'
            austin_companies[1].unqualified_reason = 'Already has banking relationship with competitor'
    
    if houston_companies:
        # First Houston company - make it a customer
        houston_companies[0].status = 'Customer'
        houston_companies[0].customer_product = 'Business Loan'
        houston_companies[0].customer_deal_value = 50000
        houston_companies[0].customer_date = datetime.utcnow() - timedelta(days=10)
    
    db.session.commit()

def create_demo_activities():
    """Create some demo activities to show history"""
    
    # Get some companies and users
    companies = Company.query.limit(5).all()
    sales_manager1 = User.query.filter_by(username='sales_manager1').first()
    sales_manager2 = User.query.filter_by(username='sales_manager2').first()
    
    if not companies or not sales_manager1:
        return
    
    activities = [
        {
            'company_id': companies[0].id,
            'user_id': sales_manager1.id,
            'action_type': 'status_change',
            'details': 'Initial contact made - identified decision maker',
            'old_value': 'Suspect',
            'new_value': 'Prospect',
            'timestamp': datetime.utcnow() - timedelta(days=5)
        },
        {
            'company_id': companies[0].id,
            'user_id': sales_manager1.id,
            'action_type': 'meeting_scheduled',
            'details': 'Meeting scheduled with decision maker to discuss loan options',
            'timestamp': datetime.utcnow() - timedelta(days=3)
        },
        {
            'company_id': companies[1].id,
            'user_id': sales_manager1.id,
            'action_type': 'status_change',
            'details': 'Status changed from Suspect to Unqualified - Reason: Already has banking relationship with competitor',
            'old_value': 'Suspect',
            'new_value': 'Unqualified',
            'timestamp': datetime.utcnow() - timedelta(days=2)
        }
    ]
    
    if sales_manager2 and len(companies) > 2:
        activities.append({
            'company_id': companies[2].id,
            'user_id': sales_manager2.id,
            'action_type': 'status_change',
            'details': 'Status changed from Prospect to Customer - Product: Business Loan',
            'old_value': 'Prospect',
            'new_value': 'Customer',
            'timestamp': datetime.utcnow() - timedelta(days=1)
        })
    
    for activity_data in activities:
        activity = Activity(**activity_data)
        db.session.add(activity)
    
    db.session.commit()