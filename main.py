from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os
import pandas as pd
from models import Company, User, Activity, SuggestionRule, db
from auth import role_required
from data_processing import process_excel_upload, apply_suggestion_rules
from datetime import datetime

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_hq():
        return redirect(url_for('main.hq_dashboard'))
    elif current_user.is_branch_manager():
        return redirect(url_for('branch.dashboard'))
    elif current_user.is_sales_manager():
        return redirect(url_for('sales.dashboard'))
    else:
        flash('Invalid user role.', 'error')
        return redirect(url_for('auth.logout'))

@main_bp.route('/hq')
@login_required
@role_required(['HQ'])
def hq_dashboard():
    # Get summary statistics
    total_companies = Company.query.count()
    new_companies = Company.query.filter_by(status='New').count()
    suspects = Company.query.filter(Company.status.in_(['Assigned', 'Suspect'])).count()
    prospects = Company.query.filter_by(status='Prospect').count()
    customers = Company.query.filter_by(status='Customer').count()
    unqualified = Company.query.filter_by(status='Unqualified').count()
    
    # Get recent activities
    recent_activities = Activity.query.order_by(Activity.timestamp.desc()).limit(10).all()
    
    # Get companies by municipality for assignment
    municipalities = db.session.query(Company.municipality, db.func.count(Company.id))\
                                .filter(Company.status == 'New')\
                                .group_by(Company.municipality)\
                                .all()
    
    # Get branch managers for assignment
    branch_managers = User.query.filter_by(role='BranchManager').all()
    
    stats = {
        'total_companies': total_companies,
        'new_companies': new_companies,
        'suspects': suspects,
        'prospects': prospects,
        'customers': customers,
        'unqualified': unqualified
    }
    
    return render_template('hq_dashboard.html', 
                         stats=stats, 
                         recent_activities=recent_activities,
                         municipalities=municipalities,
                         branch_managers=branch_managers)

@main_bp.route('/upload', methods=['GET', 'POST'])
@login_required
@role_required(['HQ'])
def upload_data():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected.', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected.', 'error')
            return redirect(request.url)
        
        if file and (file.filename.endswith('.xlsx') or file.filename.endswith('.xls') or file.filename.endswith('.csv')):
            filename = secure_filename(file.filename)
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            try:
                # Process the uploaded file
                companies_added = process_excel_upload(file_path)
                
                # Apply suggestion rules to new companies
                apply_suggestion_rules()
                
                flash(f'Successfully imported {companies_added} companies.', 'success')
                
                # Clean up uploaded file
                os.remove(file_path)
                
                return redirect(url_for('main.hq_dashboard'))
                
            except Exception as e:
                flash(f'Error processing file: {str(e)}', 'error')
                if os.path.exists(file_path):
                    os.remove(file_path)
        else:
            flash('Please upload an Excel (.xlsx, .xls) or CSV file.', 'error')
    
    return render_template('upload.html')

@main_bp.route('/companies')
@login_required
@role_required(['HQ'])
def view_companies():
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', '')
    municipality_filter = request.args.get('municipality', '')
    
    query = Company.query
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if municipality_filter:
        query = query.filter_by(municipality=municipality_filter)
    
    companies = query.paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Get unique municipalities and statuses for filters
    municipalities = db.session.query(Company.municipality).distinct().all()
    statuses = db.session.query(Company.status).distinct().all()
    
    return render_template('companies.html', 
                         companies=companies, 
                         municipalities=[m[0] for m in municipalities if m[0]],
                         statuses=[s[0] for s in statuses if s[0]],
                         current_status=status_filter,
                         current_municipality=municipality_filter)

@main_bp.route('/assign_companies', methods=['POST'])
@login_required
@role_required(['HQ'])
def assign_companies():
    company_ids = request.form.getlist('company_ids[]')
    branch_manager_id = request.form.get('branch_manager_id')
    
    if not company_ids or not branch_manager_id:
        flash('Please select companies and a branch manager.', 'error')
        return redirect(url_for('main.view_companies'))
    
    branch_manager = User.query.get(branch_manager_id)
    if not branch_manager or not branch_manager.is_branch_manager():
        flash('Invalid branch manager selected.', 'error')
        return redirect(url_for('main.view_companies'))
    
    try:
        companies_updated = 0
        for company_id in company_ids:
            company = Company.query.get(company_id)
            if company and company.status == 'New':
                company.assigned_branch = branch_manager_id
                company.status = 'Assigned'
                
                # Log activity
                activity = Activity(
                    company_id=company.id,
                    user_id=current_user.id,
                    action_type='assignment',
                    details=f'Assigned to branch manager {branch_manager.full_name or branch_manager.username}',
                    old_value='New',
                    new_value='Assigned'
                )
                db.session.add(activity)
                companies_updated += 1
        
        db.session.commit()
        flash(f'Successfully assigned {companies_updated} companies to {branch_manager.full_name or branch_manager.username}.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error assigning companies: {str(e)}', 'error')
    
    return redirect(url_for('main.view_companies'))

@main_bp.route('/rules')
@login_required
@role_required(['HQ'])
def manage_rules():
    rules = SuggestionRule.query.all()
    return render_template('rules.html', rules=rules)

@main_bp.route('/rules/add', methods=['GET', 'POST'])
@login_required
@role_required(['HQ'])
def add_rule():
    if request.method == 'POST':
        try:
            rule = SuggestionRule(
                product_name=request.form.get('product_name'),
                rule_name=request.form.get('rule_name'),
                min_revenue=float(request.form.get('min_revenue') or 0),
                max_revenue=float(request.form.get('max_revenue') or float('inf')),
                min_employees=int(request.form.get('min_employees') or 0),
                max_employees=int(request.form.get('max_employees') or 10000),
                min_profit=float(request.form.get('min_profit') or float('-inf')),
                max_profit=float(request.form.get('max_profit') or float('inf')),
                is_active=bool(request.form.get('is_active'))
            )
            
            # Handle industries
            industries = request.form.getlist('industries')
            if industries:
                rule.set_required_industries_list(industries)
            
            db.session.add(rule)
            db.session.commit()
            
            flash('Rule added successfully.', 'success')
            return redirect(url_for('main.manage_rules'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding rule: {str(e)}', 'error')
    
    return render_template('add_rule.html')

@main_bp.route('/assign_by_municipality', methods=['POST'])
@login_required
@role_required(['HQ'])
def assign_by_municipality():
    municipality = request.form.get('municipality')
    branch_manager_id = request.form.get('branch_manager_id')
    
    if not municipality or not branch_manager_id:
        flash('Please select both municipality and branch manager.', 'error')
        return redirect(url_for('main.hq_dashboard'))
    
    branch_manager = User.query.get(branch_manager_id)
    if not branch_manager or not branch_manager.is_branch_manager():
        flash('Invalid branch manager selected.', 'error')
        return redirect(url_for('main.hq_dashboard'))
    
    try:
        companies = Company.query.filter_by(municipality=municipality, status='New').all()
        companies_updated = 0
        
        for company in companies:
            company.assigned_branch = branch_manager_id
            company.status = 'Assigned'
            
            # Log activity
            activity = Activity(
                company_id=company.id,
                user_id=current_user.id,
                action_type='assignment',
                details=f'Assigned to branch manager {branch_manager.full_name or branch_manager.username}',
                old_value='New',
                new_value='Assigned'
            )
            db.session.add(activity)
            companies_updated += 1
        
        db.session.commit()
        flash(f'Successfully assigned {companies_updated} companies in {municipality} to {branch_manager.full_name or branch_manager.username}.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error assigning companies: {str(e)}', 'error')
    
    return redirect(url_for('main.hq_dashboard'))

@main_bp.route('/apply_rules', methods=['POST'])
@login_required
@role_required(['HQ'])
def apply_rules():
    try:
        companies_updated = apply_suggestion_rules()
        flash(f'Applied suggestion rules to {companies_updated} companies.', 'success')
    except Exception as e:
        flash(f'Error applying rules: {str(e)}', 'error')
    
    return redirect(url_for('main.hq_dashboard'))

@main_bp.route('/deploy_crm_agent', methods=['POST'])
@login_required
@role_required(['HQ'])
def deploy_crm_agent():
    """Deploy CRM agent file to remote server"""
    try:
        import subprocess
        import os
        
        # Change to the app directory to ensure the script can find the files
        app_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Run the deployment script
        result = subprocess.run(
            ['python3', 'deploy_crm_agent.py'],
            cwd=app_dir,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            flash('CRM Agent file successfully deployed to remote server!', 'success')
        else:
            error_msg = result.stderr or result.stdout or 'Unknown deployment error'
            flash(f'Deployment failed: {error_msg}', 'error')
            
    except subprocess.TimeoutExpired:
        flash('Deployment timed out. Please check server connectivity.', 'error')
    except Exception as e:
        flash(f'Deployment error: {str(e)}', 'error')
    
    return redirect(url_for('main.hq_dashboard'))