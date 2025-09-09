import pandas as pd
import json
from models import Company, SuggestionRule, Activity, db
from datetime import datetime

def process_excel_upload(file_path):
    """
    Process uploaded Excel/CSV file and import company data
    Returns the number of companies added
    """
    try:
        # Try to read as Excel first, then CSV
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
        
        # Clean column names (lowercase and strip whitespace)
        df.columns = df.columns.str.lower().str.strip()
        
        # Define column mappings (flexible matching)
        column_mappings = {
            'name': ['name', 'company_name', 'company name', 'business_name', 'business name'],
            'address': ['address', 'location', 'street', 'address1'],
            'municipality': ['municipality', 'city', 'town', 'location', 'region'],
            'industry': ['industry', 'sector', 'business_type', 'type', 'category'],
            'revenue': ['revenue', 'sales', 'turnover', 'income', 'annual_revenue'],
            'num_employees': ['employees', 'num_employees', 'employee_count', 'staff', 'workforce'],
            'profit_loss': ['profit', 'profit_loss', 'net_income', 'earnings', 'pnl', 'p&l']
        }
        
        # Find matching columns
        mapped_columns = {}
        for field, possible_names in column_mappings.items():
            for col_name in df.columns:
                if any(possible in col_name for possible in possible_names):
                    mapped_columns[field] = col_name
                    break
        
        # Ensure we have at least company name
        if 'name' not in mapped_columns:
            raise ValueError("Could not find company name column. Please ensure your file has a column with 'name' or 'company name'.")
        
        companies_added = 0
        
        for index, row in df.iterrows():
            try:
                # Extract data with fallback to None
                company_data = {}
                
                for field, column in mapped_columns.items():
                    value = row.get(column)
                    if pd.notna(value):
                        if field in ['revenue', 'profit_loss']:
                            # Convert to float, handle currency symbols
                            if isinstance(value, str):
                                value = value.replace('$', '').replace(',', '').replace('€', '').replace('£', '')
                            try:
                                company_data[field] = float(value)
                            except (ValueError, TypeError):
                                company_data[field] = None
                        elif field == 'num_employees':
                            # Convert to int
                            try:
                                company_data[field] = int(float(value))
                            except (ValueError, TypeError):
                                company_data[field] = None
                        else:
                            # String fields
                            company_data[field] = str(value).strip()
                    else:
                        company_data[field] = None
                
                # Check if company already exists
                existing_company = Company.query.filter_by(name=company_data.get('name')).first()
                if existing_company:
                    continue  # Skip duplicates
                
                # Create new company
                company = Company(
                    name=company_data.get('name'),
                    address=company_data.get('address'),
                    municipality=company_data.get('municipality'),
                    industry=company_data.get('industry'),
                    revenue=company_data.get('revenue'),
                    num_employees=company_data.get('num_employees'),
                    profit_loss=company_data.get('profit_loss'),
                    status='New'
                )
                
                db.session.add(company)
                companies_added += 1
                
            except Exception as e:
                print(f"Error processing row {index}: {e}")
                continue
        
        db.session.commit()
        return companies_added
        
    except Exception as e:
        db.session.rollback()
        raise ValueError(f"Error processing file: {str(e)}")

def apply_suggestion_rules():
    """
    Apply suggestion rules to all companies that don't have suggestions yet
    Returns the number of companies updated
    """
    # Get active rules
    rules = SuggestionRule.query.filter_by(is_active=True).all()
    
    if not rules:
        return 0
    
    # Get companies without suggestions or new companies
    companies = Company.query.filter(
        (Company.suggested_products.is_(None)) | (Company.suggested_products == '')
    ).all()
    
    companies_updated = 0
    
    for company in companies:
        suggestions = []
        
        for rule in rules:
            if evaluate_rule(company, rule):
                suggestions.append(rule.product_name)
        
        if suggestions:
            company.set_suggested_products_list(suggestions)
            companies_updated += 1
    
    if companies_updated > 0:
        db.session.commit()
    
    return companies_updated

def evaluate_rule(company, rule):
    """
    Evaluate if a company matches a suggestion rule
    Returns True if the company matches the rule criteria
    """
    try:
        # Check revenue criteria
        if rule.min_revenue is not None and (company.revenue is None or company.revenue < rule.min_revenue):
            return False
        
        if rule.max_revenue is not None and rule.max_revenue != float('inf'):
            if company.revenue is None or company.revenue > rule.max_revenue:
                return False
        
        # Check employee count criteria
        if rule.min_employees is not None and (company.num_employees is None or company.num_employees < rule.min_employees):
            return False
        
        if rule.max_employees is not None and rule.max_employees != 10000:
            if company.num_employees is None or company.num_employees > rule.max_employees:
                return False
        
        # Check profit criteria
        if rule.min_profit is not None and rule.min_profit != float('-inf'):
            if company.profit_loss is None or company.profit_loss < rule.min_profit:
                return False
        
        if rule.max_profit is not None and rule.max_profit != float('inf'):
            if company.profit_loss is None or company.profit_loss > rule.max_profit:
                return False
        
        # Check industry criteria
        required_industries = rule.get_required_industries_list()
        if required_industries and company.industry:
            industry_match = False
            for req_industry in required_industries:
                if req_industry.lower() in company.industry.lower():
                    industry_match = True
                    break
            if not industry_match:
                return False
        
        return True
        
    except Exception as e:
        print(f"Error evaluating rule {rule.id} for company {company.id}: {e}")
        return False

def create_default_suggestion_rules():
    """
    Create default suggestion rules if none exist
    """
    if SuggestionRule.query.count() > 0:
        return
    
    default_rules = [
        {
            'product_name': 'Loan',
            'rule_name': 'High Revenue Growth Companies',
            'min_revenue': 100000,
            'min_employees': 5,
            'min_profit': -50000,  # Allow some loss for growing companies
            'is_active': True
        },
        {
            'product_name': 'Credit Card',
            'rule_name': 'Medium Size Profitable Companies',
            'min_revenue': 50000,
            'max_revenue': 500000,
            'min_employees': 2,
            'max_employees': 50,
            'min_profit': 0,
            'is_active': True
        },
        {
            'product_name': 'Bank Guarantee',
            'rule_name': 'Construction and Trade Companies',
            'min_revenue': 200000,
            'min_employees': 10,
            'required_industries': json.dumps(['construction', 'trade', 'import', 'export', 'contractor']),
            'is_active': True
        },
        {
            'product_name': 'Loan',
            'rule_name': 'Loss-Making Companies Needing Cash Flow',
            'min_revenue': 200000,
            'max_profit': -10000,  # Companies with losses
            'min_employees': 5,
            'is_active': True
        }
    ]
    
    for rule_data in default_rules:
        rule = SuggestionRule(**rule_data)
        db.session.add(rule)
    
    db.session.commit()