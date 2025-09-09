from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import Company, User, Activity, db
from auth import role_required
from datetime import datetime

branch_bp = Blueprint('branch', __name__)

@branch_bp.route('/dashboard')
@login_required
@role_required(['BranchManager'])
def dashboard():
    # Get companies assigned to this branch
    branch_companies = Company.query.filter_by(assigned_branch=current_user.id)
    
    # Count by status
    total_assigned = branch_companies.count()
    suspects = branch_companies.filter(Company.status.in_(['Assigned', 'Suspect'])).count()
    prospects = branch_companies.filter_by(status='Prospect').count()
    customers = branch_companies.filter_by(status='Customer').count()
    unqualified = branch_companies.filter_by(status='Unqualified').count()
    
    # Get sales managers under this branch
    sales_managers = User.query.filter_by(role='SalesManager').all()
    
    # Get companies that can be assigned (assigned to branch but not to sales manager)
    assignable_companies = Company.query.filter_by(
        assigned_branch=current_user.id,
        assigned_to=None
    ).filter(Company.status.in_(['Assigned', 'Suspect'])).all()
    
    # Get recent activities for this branch
    branch_company_ids = [c.id for c in branch_companies.all()]
    recent_activities = Activity.query.filter(
        Activity.company_id.in_(branch_company_ids)
    ).order_by(Activity.timestamp.desc()).limit(10).all()
    
    # Get performance stats for each sales manager
    sales_performance = []
    for sm in sales_managers:
        sm_companies = Company.query.filter_by(assigned_to=sm.id, assigned_branch=current_user.id)
        perf = {
            'manager': sm,
            'total': sm_companies.count(),
            'suspects': sm_companies.filter(Company.status.in_(['Assigned', 'Suspect'])).count(),
            'prospects': sm_companies.filter_by(status='Prospect').count(),
            'customers': sm_companies.filter_by(status='Customer').count(),
            'unqualified': sm_companies.filter_by(status='Unqualified').count()
        }
        if perf['total'] > 0:
            sales_performance.append(perf)
    
    stats = {
        'total_assigned': total_assigned,
        'suspects': suspects,
        'prospects': prospects,
        'customers': customers,
        'unqualified': unqualified
    }
    
    return render_template('branch_dashboard.html',
                         stats=stats,
                         assignable_companies=assignable_companies,
                         sales_managers=sales_managers,
                         recent_activities=recent_activities,
                         sales_performance=sales_performance)

@branch_bp.route('/companies')
@login_required
@role_required(['BranchManager'])
def view_companies():
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', '')
    sales_manager_filter = request.args.get('sales_manager', '')
    
    query = Company.query.filter_by(assigned_branch=current_user.id)
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if sales_manager_filter:
        if sales_manager_filter == 'unassigned':
            query = query.filter_by(assigned_to=None)
        else:
            query = query.filter_by(assigned_to=sales_manager_filter)
    
    companies = query.paginate(page=page, per_page=20, error_out=False)
    
    # Get sales managers for filter
    sales_managers = User.query.filter_by(role='SalesManager').all()
    
    # Get unique statuses for filter
    branch_companies = Company.query.filter_by(assigned_branch=current_user.id)
    statuses = db.session.query(Company.status).filter(
        Company.id.in_([c.id for c in branch_companies.all()])
    ).distinct().all()
    
    return render_template('branch_companies.html',
                         companies=companies,
                         sales_managers=sales_managers,
                         statuses=[s[0] for s in statuses if s[0]],
                         current_status=status_filter,
                         current_sales_manager=sales_manager_filter)

@branch_bp.route('/assign_to_sales', methods=['POST'])
@login_required
@role_required(['BranchManager'])
def assign_to_sales():
    company_ids = request.form.getlist('company_ids[]')
    sales_manager_id = request.form.get('sales_manager_id')
    
    if not company_ids or not sales_manager_id:
        flash('Please select companies and a sales manager.', 'error')
        return redirect(url_for('branch.dashboard'))
    
    sales_manager = User.query.get(sales_manager_id)
    if not sales_manager or not sales_manager.is_sales_manager():
        flash('Invalid sales manager selected.', 'error')
        return redirect(url_for('branch.dashboard'))
    
    try:
        companies_updated = 0
        for company_id in company_ids:
            company = Company.query.get(company_id)
            if (company and company.assigned_branch == current_user.id and 
                company.assigned_to is None and 
                company.status in ['Assigned', 'Suspect']):
                
                company.assigned_to = sales_manager_id
                company.status = 'Suspect'
                
                # Log activity
                activity = Activity(
                    company_id=company.id,
                    user_id=current_user.id,
                    action_type='assignment',
                    details=f'Assigned to sales manager {sales_manager.full_name or sales_manager.username}',
                    old_value=company.status,
                    new_value='Suspect'
                )
                db.session.add(activity)
                companies_updated += 1
        
        db.session.commit()
        flash(f'Successfully assigned {companies_updated} companies to {sales_manager.full_name or sales_manager.username}.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error assigning companies: {str(e)}', 'error')
    
    return redirect(url_for('branch.dashboard'))

@branch_bp.route('/company/<int:company_id>')
@login_required
@role_required(['BranchManager'])
def view_company_details(company_id):
    company = Company.query.get_or_404(company_id)
    
    # Ensure this company belongs to current branch manager
    if company.assigned_branch != current_user.id:
        flash('You do not have permission to view this company.', 'error')
        return redirect(url_for('branch.dashboard'))
    
    # Get activities for this company
    activities = Activity.query.filter_by(company_id=company.id).order_by(
        Activity.timestamp.desc()
    ).all()
    
    return render_template('company_details.html', company=company, activities=activities)

@branch_bp.route('/reports')
@login_required
@role_required(['BranchManager'])
def reports():
    # Generate branch performance report
    branch_companies = Company.query.filter_by(assigned_branch=current_user.id)
    
    # Overall stats
    total_companies = branch_companies.count()
    conversion_rate = 0
    if total_companies > 0:
        customers = branch_companies.filter_by(status='Customer').count()
        conversion_rate = (customers / total_companies) * 100
    
    # Sales manager performance
    sales_managers = User.query.filter_by(role='SalesManager').all()
    performance_data = []
    
    for sm in sales_managers:
        sm_companies = Company.query.filter_by(assigned_to=sm.id, assigned_branch=current_user.id)
        sm_total = sm_companies.count()
        
        if sm_total > 0:
            sm_customers = sm_companies.filter_by(status='Customer').count()
            sm_conversion = (sm_customers / sm_total) * 100
            
            performance_data.append({
                'manager': sm,
                'total_companies': sm_total,
                'customers': sm_customers,
                'conversion_rate': sm_conversion,
                'suspects': sm_companies.filter(Company.status.in_(['Assigned', 'Suspect'])).count(),
                'prospects': sm_companies.filter_by(status='Prospect').count(),
                'unqualified': sm_companies.filter_by(status='Unqualified').count()
            })
    
    return render_template('branch_reports.html',
                         total_companies=total_companies,
                         conversion_rate=conversion_rate,
                         performance_data=performance_data)