from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'HQ', 'BranchManager', 'SalesManager'
    email = db.Column(db.String(120), unique=True)
    full_name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    assigned_companies = db.relationship('Company', foreign_keys='Company.assigned_to', backref='assigned_user', lazy='dynamic')
    branch_companies = db.relationship('Company', foreign_keys='Company.assigned_branch', backref='branch_manager', lazy='dynamic')
    activities = db.relationship('Activity', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_hq(self):
        return self.role == 'HQ'
    
    def is_branch_manager(self):
        return self.role == 'BranchManager'
    
    def is_sales_manager(self):
        return self.role == 'SalesManager'
    
    def __repr__(self):
        return f'<User {self.username}>'

class Company(db.Model):
    __tablename__ = 'companies'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    address = db.Column(db.Text)
    municipality = db.Column(db.String(100))
    industry = db.Column(db.String(100))
    revenue = db.Column(db.Float)
    num_employees = db.Column(db.Integer)
    profit_loss = db.Column(db.Float)  # Positive for profit, negative for loss
    
    # Status tracking
    status = db.Column(db.String(20), default='New')  # New, Assigned, Suspect, Unqualified, Qualified, Prospect, Customer
    
    # Assignments
    assigned_branch = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Branch Manager ID
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Sales Manager ID
    
    # Suggestions and tracking
    suggested_products = db.Column(db.Text)  # JSON string of suggested products
    decision_maker_name = db.Column(db.String(100))
    decision_maker_contact = db.Column(db.String(100))
    
    # Meeting and outcome tracking
    meeting_scheduled = db.Column(db.DateTime)
    meeting_notes = db.Column(db.Text)
    unqualified_reason = db.Column(db.Text)
    customer_product = db.Column(db.String(100))  # Product they became customer for
    customer_deal_value = db.Column(db.Float)
    customer_date = db.Column(db.DateTime)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    activities = db.relationship('Activity', backref='company', lazy='dynamic', cascade='all, delete-orphan')
    contact_persons = db.relationship('ContactPerson', backref='company', lazy='dynamic', cascade='all, delete-orphan')
    
    def get_suggested_products_list(self):
        if self.suggested_products:
            import json
            try:
                return json.loads(self.suggested_products)
            except:
                return []
        return []
    
    def set_suggested_products_list(self, products_list):
        import json
        self.suggested_products = json.dumps(products_list)
    
    def __repr__(self):
        return f'<Company {self.name}>'

class Activity(db.Model):
    __tablename__ = 'activities'
    
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action_type = db.Column(db.String(50), nullable=False)  # 'status_change', 'note', 'meeting_scheduled', etc.
    details = db.Column(db.Text)
    old_value = db.Column(db.String(200))
    new_value = db.Column(db.String(200))
    contact_channel = db.Column(db.String(50))  # 'call', 'email', 'meeting', 'in_person', 'preparation'
    contact_person_id = db.Column(db.Integer, db.ForeignKey('contact_persons.id'))  # Which contact person was contacted
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Activity {self.action_type} for Company {self.company_id}>'

class ContactPerson(db.Model):
    __tablename__ = 'contact_persons'
    
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(100))  # 'Decision Maker', 'Technical Contact', 'Financial Contact', 'Administrative Contact', etc.
    email = db.Column(db.String(120))
    phone = db.Column(db.String(50))
    mobile = db.Column(db.String(50))
    position = db.Column(db.String(100))  # Job title/position in company
    department = db.Column(db.String(100))
    is_primary = db.Column(db.Boolean, default=False)  # Primary contact for this company
    is_decision_maker = db.Column(db.Boolean, default=False)  # Is this person a decision maker
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    activities = db.relationship('Activity', backref='contact_person', lazy='dynamic')
    
    def __repr__(self):
        return f'<ContactPerson {self.name} at {self.company_id}>'

class SuggestionRule(db.Model):
    __tablename__ = 'suggestion_rules'
    
    id = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(50), nullable=False)  # 'Loan', 'Credit Card', 'Bank Guarantee'
    rule_name = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    
    # Rule parameters (can be extended as needed)
    min_revenue = db.Column(db.Float)
    max_revenue = db.Column(db.Float)
    min_employees = db.Column(db.Integer)
    max_employees = db.Column(db.Integer)
    min_profit = db.Column(db.Float)
    max_profit = db.Column(db.Float)
    required_industries = db.Column(db.Text)  # JSON array of industries
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def get_required_industries_list(self):
        if self.required_industries:
            import json
            try:
                return json.loads(self.required_industries)
            except:
                return []
        return []
    
    def set_required_industries_list(self, industries_list):
        import json
        self.required_industries = json.dumps(industries_list)
    
    def __repr__(self):
        return f'<SuggestionRule {self.product_name}: {self.rule_name}>'