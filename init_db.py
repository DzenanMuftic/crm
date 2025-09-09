#!/usr/bin/env python3
"""
Initialize the database with all tables and demo data
"""

from app import create_app
from models import db, User, Company, Activity, SuggestionRule, ContactPerson
from datetime import datetime
import json

def init_database():
    app = create_app()
    
    with app.app_context():
        print("Creating database tables...")
        
        # Drop all existing tables and recreate
        db.drop_all()
        db.create_all()
        
        print("✓ Database tables created")
        
        # Create demo users
        users_data = [
            {'username': 'hq_user1', 'password': 'pass123', 'role': 'HQ', 'full_name': 'HQ Administrator', 'email': 'hq@company.com'},
            {'username': 'branch_manager1', 'password': 'pass123', 'role': 'BranchManager', 'full_name': 'Branch Manager 1', 'email': 'branch1@company.com'},
            {'username': 'sales_manager1', 'password': 'pass123', 'role': 'SalesManager', 'full_name': 'Sales Manager 1', 'email': 'sales1@company.com'},
            {'username': 'sales_manager2', 'password': 'pass123', 'role': 'SalesManager', 'full_name': 'Sales Manager 2', 'email': 'sales2@company.com'},
        ]
        
        for user_data in users_data:
            user = User(
                username=user_data['username'],
                role=user_data['role'],
                full_name=user_data['full_name'],
                email=user_data['email']
            )
            user.set_password(user_data['password'])
            db.session.add(user)
        
        db.session.commit()
        print(f"✓ Created {len(users_data)} demo users")
        
        # Get the created users
        hq_user = User.query.filter_by(username='hq_user1').first()
        branch_manager = User.query.filter_by(username='branch_manager1').first()
        sales_manager1 = User.query.filter_by(username='sales_manager1').first()
        sales_manager2 = User.query.filter_by(username='sales_manager2').first()
        
        # Create demo companies
        companies_data = [
            {
                'name': 'ABC Manufacturing Ltd.',
                'address': '123 Industrial Ave, Manufacturing District',
                'municipality': 'Springfield',
                'industry': 'Manufacturing',
                'revenue': 2500000,
                'num_employees': 45,
                'profit_loss': 340000,
                'status': 'Assigned',
                'assigned_branch': branch_manager.id,
                'assigned_to': sales_manager1.id,
                'suggested_products': json.dumps(['Business Loan', 'Line of Credit'])
            },
            {
                'name': 'Tech Solutions Inc.',
                'address': '456 Innovation Blvd, Tech Park',
                'municipality': 'Tech City',
                'industry': 'Technology',
                'revenue': 1800000,
                'num_employees': 28,
                'profit_loss': 280000,
                'status': 'Suspect',
                'assigned_branch': branch_manager.id,
                'assigned_to': sales_manager2.id,
                'suggested_products': json.dumps(['Credit Card', 'Investment Services'])
            },
            {
                'name': 'Green Energy Corp.',
                'address': '789 Solar Way, Clean Energy Zone',
                'municipality': 'Greenville',
                'industry': 'Energy',
                'revenue': 3200000,
                'num_employees': 67,
                'profit_loss': 450000,
                'status': 'Prospect',
                'assigned_branch': branch_manager.id,
                'assigned_to': sales_manager1.id,
                'suggested_products': json.dumps(['Business Loan', 'Bank Guarantee'])
            },
            {
                'name': 'Retail Plus Co.',
                'address': '321 Commerce St, Shopping District',
                'municipality': 'Shoptown',
                'industry': 'Retail',
                'revenue': 950000,
                'num_employees': 22,
                'profit_loss': -45000,
                'status': 'New',
                'suggested_products': json.dumps(['Savings Account', 'Line of Credit'])
            },
        ]
        
        for company_data in companies_data:
            company = Company(**company_data)
            db.session.add(company)
        
        db.session.commit()
        print(f"✓ Created {len(companies_data)} demo companies")
        
        # Create contact persons for companies
        companies = Company.query.all()
        contact_persons_data = []
        
        for i, company in enumerate(companies):
            # Add a decision maker for each company
            contact_persons_data.extend([
                {
                    'company_id': company.id,
                    'name': f'John Smith {i+1}',
                    'role': 'Decision Maker',
                    'position': 'CEO',
                    'email': f'ceo@company{i+1}.com',
                    'phone': f'+1-555-010{i+1}',
                    'is_primary': True,
                    'is_decision_maker': True
                },
                {
                    'company_id': company.id,
                    'name': f'Sarah Johnson {i+1}',
                    'role': 'Technical Contact',
                    'position': 'IT Manager',
                    'email': f'it@company{i+1}.com',
                    'phone': f'+1-555-020{i+1}',
                    'is_primary': False,
                    'is_decision_maker': False
                }
            ])
        
        for contact_data in contact_persons_data:
            contact = ContactPerson(**contact_data)
            db.session.add(contact)
        
        db.session.commit()
        print(f"✓ Created {len(contact_persons_data)} contact persons")
        
        # Create some demo activities
        activities_data = [
            {
                'company_id': companies[0].id,
                'user_id': sales_manager1.id,
                'action_type': 'status_change',
                'details': 'Status changed from New to Assigned',
                'old_value': 'New',
                'new_value': 'Assigned'
            },
            {
                'company_id': companies[1].id,
                'user_id': sales_manager2.id,
                'action_type': 'note',
                'details': 'Initial contact made with decision maker. They are interested in our credit card offerings.',
                'contact_channel': 'call',
                'contact_person_id': ContactPerson.query.filter_by(company_id=companies[1].id, is_decision_maker=True).first().id
            },
        ]
        
        for activity_data in activities_data:
            activity = Activity(**activity_data)
            db.session.add(activity)
        
        db.session.commit()
        print(f"✓ Created {len(activities_data)} demo activities")
        
        # Create demo suggestion rules
        rules_data = [
            {
                'product_name': 'Business Loan',
                'rule_name': 'High Revenue Manufacturing',
                'min_revenue': 1000000,
                'min_employees': 20,
                'required_industries': json.dumps(['manufacturing', 'construction']),
                'is_active': True
            },
            {
                'product_name': 'Credit Card',
                'rule_name': 'Tech Companies',
                'min_revenue': 500000,
                'required_industries': json.dumps(['technology', 'consulting']),
                'is_active': True
            },
        ]
        
        for rule_data in rules_data:
            rule = SuggestionRule(**rule_data)
            db.session.add(rule)
        
        db.session.commit()
        print(f"✓ Created {len(rules_data)} demo suggestion rules")
        
        print("\n✅ Database initialization completed successfully!")
        print("\n📋 Demo Login Credentials:")
        print("HQ User: hq_user1 / pass123")
        print("Branch Manager: branch_manager1 / pass123")
        print("Sales Manager 1: sales_manager1 / pass123")
        print("Sales Manager 2: sales_manager2 / pass123")

if __name__ == '__main__':
    init_database()