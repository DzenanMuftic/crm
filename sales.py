from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import Company, User, Activity, ContactPerson, db
from auth import role_required
from datetime import datetime

sales_bp = Blueprint('sales', __name__)

@sales_bp.route('/dashboard')
@login_required
@role_required(['SalesManager'])
def dashboard():
    # Get companies assigned to this sales manager
    my_companies = Company.query.filter_by(assigned_to=current_user.id)
    
    # Count by status
    total_assigned = my_companies.count()
    suspects = my_companies.filter_by(status='Suspect').count()
    prospects = my_companies.filter_by(status='Prospect').count()
    customers = my_companies.filter_by(status='Customer').count()
    unqualified = my_companies.filter_by(status='Unqualified').count()
    
    # Get companies that need action (suspects not yet contacted, meetings scheduled, etc.)
    need_contact = my_companies.filter_by(status='Suspect').all()
    upcoming_meetings = my_companies.filter(
        Company.meeting_scheduled.isnot(None),
        Company.meeting_scheduled >= datetime.utcnow()
    ).order_by(Company.meeting_scheduled).all()
    
    # Recent activities by this sales manager
    recent_activities = Activity.query.filter_by(user_id=current_user.id)\
                                     .order_by(Activity.timestamp.desc())\
                                     .limit(10).all()
    
    stats = {
        'total_assigned': total_assigned,
        'suspects': suspects,
        'prospects': prospects,
        'customers': customers,
        'unqualified': unqualified
    }
    
    return render_template('sales_dashboard.html',
                         stats=stats,
                         need_contact=need_contact,
                         upcoming_meetings=upcoming_meetings,
                         recent_activities=recent_activities)

@sales_bp.route('/leads')
@login_required
@role_required(['SalesManager'])
def view_leads():
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', '')
    
    query = Company.query.filter_by(assigned_to=current_user.id)
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    companies = query.order_by(Company.updated_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Get unique statuses for filter
    my_companies = Company.query.filter_by(assigned_to=current_user.id)
    statuses = db.session.query(Company.status).filter(
        Company.id.in_([c.id for c in my_companies.all()])
    ).distinct().all()
    
    return render_template('sales_leads.html',
                         companies=companies,
                         statuses=[s[0] for s in statuses if s[0]],
                         current_status=status_filter)

@sales_bp.route('/lead/<int:company_id>')
@login_required
@role_required(['SalesManager'])
def view_lead_details(company_id):
    company = Company.query.get_or_404(company_id)
    
    # Ensure this company is assigned to current sales manager
    if company.assigned_to != current_user.id:
        flash('You do not have permission to view this company.', 'error')
        return redirect(url_for('sales.dashboard'))
    
    # Get activities for this company
    activities = Activity.query.filter_by(company_id=company.id)\
                              .order_by(Activity.timestamp.desc())\
                              .all()
    
    # Get contact persons for this company
    contact_persons = ContactPerson.query.filter_by(company_id=company.id)\
                                         .order_by(ContactPerson.is_primary.desc(), 
                                                 ContactPerson.is_decision_maker.desc(),
                                                 ContactPerson.name.asc())\
                                         .all()
    
    return render_template('lead_details.html', 
                         company=company, 
                         activities=activities,
                         contact_persons=contact_persons)

@sales_bp.route('/update_status/<int:company_id>', methods=['POST'])
@login_required
@role_required(['SalesManager'])
def update_status(company_id):
    company = Company.query.get_or_404(company_id)
    
    # Ensure this company is assigned to current sales manager
    if company.assigned_to != current_user.id:
        flash('You do not have permission to update this company.', 'error')
        return redirect(url_for('sales.dashboard'))
    
    old_status = company.status
    new_status = request.form.get('new_status')
    
    if not new_status:
        flash('Please select a status.', 'error')
        return redirect(url_for('sales.view_lead_details', company_id=company_id))
    
    try:
        company.status = new_status
        
        # Handle specific status changes
        if new_status == 'Unqualified':
            company.unqualified_reason = request.form.get('unqualified_reason', '')
            if not company.unqualified_reason:
                flash('Please provide a reason for marking as unqualified.', 'error')
                return redirect(url_for('sales.view_lead_details', company_id=company_id))
        
        elif new_status == 'Qualified' or new_status == 'Prospect':
            # Moving from Suspect to Prospect (qualified)
            if new_status == 'Qualified':
                new_status = 'Prospect'  # Convert to standard status
            company.decision_maker_name = request.form.get('decision_maker_name', '')
            company.decision_maker_contact = request.form.get('decision_maker_contact', '')
        
        elif new_status == 'Customer':
            # Converting to customer
            company.customer_product = request.form.get('customer_product', '')
            deal_value = request.form.get('deal_value', '')
            if deal_value:
                company.customer_deal_value = float(deal_value)
            company.customer_date = datetime.utcnow()
        
        # Log the activity
        details = f'Status changed from {old_status} to {new_status}'
        if new_status == 'Unqualified':
            details += f' - Reason: {company.unqualified_reason}'
        elif new_status == 'Customer' and company.customer_product:
            details += f' - Product: {company.customer_product}'
        
        activity = Activity(
            company_id=company.id,
            user_id=current_user.id,
            action_type='status_change',
            details=details,
            old_value=old_status,
            new_value=new_status
        )
        db.session.add(activity)
        
        company.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash(f'Successfully updated status to {new_status}.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating status: {str(e)}', 'error')
    
    return redirect(url_for('sales.view_lead_details', company_id=company_id))

@sales_bp.route('/schedule_meeting/<int:company_id>', methods=['POST'])
@login_required
@role_required(['SalesManager'])
def schedule_meeting(company_id):
    company = Company.query.get_or_404(company_id)
    
    # Ensure this company is assigned to current sales manager
    if company.assigned_to != current_user.id:
        flash('You do not have permission to update this company.', 'error')
        return redirect(url_for('sales.dashboard'))
    
    meeting_date = request.form.get('meeting_date')
    meeting_time = request.form.get('meeting_time')
    
    if not meeting_date or not meeting_time:
        flash('Please provide both meeting date and time.', 'error')
        return redirect(url_for('sales.view_lead_details', company_id=company_id))
    
    try:
        # Combine date and time
        meeting_datetime = datetime.strptime(f"{meeting_date} {meeting_time}", "%Y-%m-%d %H:%M")
        company.meeting_scheduled = meeting_datetime
        
        # Log the activity
        activity = Activity(
            company_id=company.id,
            user_id=current_user.id,
            action_type='meeting_scheduled',
            details=f'Meeting scheduled for {meeting_datetime.strftime("%Y-%m-%d %H:%M")}',
            new_value=meeting_datetime.strftime("%Y-%m-%d %H:%M")
        )
        db.session.add(activity)
        
        company.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Meeting scheduled successfully.', 'success')
        
    except ValueError:
        flash('Invalid date or time format.', 'error')
    except Exception as e:
        db.session.rollback()
        flash(f'Error scheduling meeting: {str(e)}', 'error')
    
    return redirect(url_for('sales.view_lead_details', company_id=company_id))

@sales_bp.route('/add_note/<int:company_id>', methods=['POST'])
@login_required
@role_required(['SalesManager'])
def add_note(company_id):
    company = Company.query.get_or_404(company_id)
    
    # Ensure this company is assigned to current sales manager
    if company.assigned_to != current_user.id:
        flash('You do not have permission to update this company.', 'error')
        return redirect(url_for('sales.dashboard'))
    
    note = request.form.get('note')
    contact_channel = request.form.get('contact_channel')
    contact_person_id = request.form.get('contact_person_id')
    
    if not note:
        flash('Please enter a note.', 'error')
        return redirect(url_for('sales.view_lead_details', company_id=company_id))
    
    # Validate contact person belongs to this company if provided
    contact_person = None
    if contact_person_id:
        contact_person = ContactPerson.query.filter_by(
            id=contact_person_id, 
            company_id=company.id
        ).first()
        if not contact_person:
            flash('Invalid contact person selected.', 'error')
            return redirect(url_for('sales.view_lead_details', company_id=company_id))
    
    try:
        # Log the activity
        activity = Activity(
            company_id=company.id,
            user_id=current_user.id,
            action_type='note',
            details=note,
            contact_channel=contact_channel,
            contact_person_id=contact_person.id if contact_person else None
        )
        db.session.add(activity)
        
        company.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Note added successfully.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding note: {str(e)}', 'error')
    
    return redirect(url_for('sales.view_lead_details', company_id=company_id))

@sales_bp.route('/meeting_outcome/<int:company_id>', methods=['POST'])
@login_required
@role_required(['SalesManager'])
def meeting_outcome(company_id):
    company = Company.query.get_or_404(company_id)
    
    # Ensure this company is assigned to current sales manager
    if company.assigned_to != current_user.id:
        flash('You do not have permission to update this company.', 'error')
        return redirect(url_for('sales.dashboard'))
    
    meeting_notes = request.form.get('meeting_notes')
    
    if not meeting_notes:
        flash('Please enter meeting notes.', 'error')
        return redirect(url_for('sales.view_lead_details', company_id=company_id))
    
    try:
        # Update meeting notes
        company.meeting_notes = meeting_notes
        
        # Clear the scheduled meeting since it's completed
        company.meeting_scheduled = None
        
        # Log the activity
        activity = Activity(
            company_id=company.id,
            user_id=current_user.id,
            action_type='meeting_completed',
            details=f'Meeting completed. Notes: {meeting_notes}'
        )
        db.session.add(activity)
        
        company.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Meeting outcome recorded successfully.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error recording meeting outcome: {str(e)}', 'error')
    
    return redirect(url_for('sales.view_lead_details', company_id=company_id))

@sales_bp.route('/my_performance')
@login_required
@role_required(['SalesManager'])
def my_performance():
    # Calculate performance metrics
    my_companies = Company.query.filter_by(assigned_to=current_user.id)
    
    total_assigned = my_companies.count()
    customers = my_companies.filter_by(status='Customer').count()
    prospects = my_companies.filter_by(status='Prospect').count()
    unqualified = my_companies.filter_by(status='Unqualified').count()
    
    conversion_rate = 0
    if total_assigned > 0:
        conversion_rate = (customers / total_assigned) * 100
    
    # Customer breakdown by product
    customer_companies = my_companies.filter_by(status='Customer').all()
    product_breakdown = {}
    total_deal_value = 0
    
    for company in customer_companies:
        if company.customer_product:
            product_breakdown[company.customer_product] = product_breakdown.get(company.customer_product, 0) + 1
        if company.customer_deal_value:
            total_deal_value += company.customer_deal_value
    
    # Recent activities
    recent_activities = Activity.query.filter_by(user_id=current_user.id)\
                                     .order_by(Activity.timestamp.desc())\
                                     .limit(20).all()
    
    performance_data = {
        'total_assigned': total_assigned,
        'customers': customers,
        'prospects': prospects,
        'unqualified': unqualified,
        'conversion_rate': conversion_rate,
        'product_breakdown': product_breakdown,
        'total_deal_value': total_deal_value
    }
    
    return render_template('sales_performance.html',
                         performance_data=performance_data,
                         recent_activities=recent_activities)

@sales_bp.route('/add_contact_person/<int:company_id>', methods=['POST'])
@login_required
@role_required(['SalesManager'])
def add_contact_person(company_id):
    company = Company.query.get_or_404(company_id)
    
    # Ensure this company is assigned to current sales manager
    if company.assigned_to != current_user.id:
        flash('You do not have permission to update this company.', 'error')
        return redirect(url_for('sales.dashboard'))
    
    name = request.form.get('name')
    role = request.form.get('role')
    email = request.form.get('email')
    phone = request.form.get('phone')
    mobile = request.form.get('mobile')
    position = request.form.get('position')
    department = request.form.get('department')
    is_decision_maker = request.form.get('is_decision_maker') == 'on'
    notes = request.form.get('notes')
    
    if not name:
        flash('Contact person name is required.', 'error')
        return redirect(url_for('sales.view_lead_details', company_id=company_id))
    
    try:
        # If this is set as a decision maker, unset any existing decision makers
        if is_decision_maker:
            existing_decision_makers = ContactPerson.query.filter_by(
                company_id=company.id, 
                is_decision_maker=True
            ).all()
            for dm in existing_decision_makers:
                dm.is_decision_maker = False
        
        contact_person = ContactPerson(
            company_id=company.id,
            name=name,
            role=role,
            email=email,
            phone=phone,
            mobile=mobile,
            position=position,
            department=department,
            is_decision_maker=is_decision_maker,
            notes=notes
        )
        
        # Set as primary contact if it's the first contact for this company
        if company.contact_persons.count() == 0:
            contact_person.is_primary = True
        
        db.session.add(contact_person)
        
        # Log the activity
        activity = Activity(
            company_id=company.id,
            user_id=current_user.id,
            action_type='contact_added',
            details=f'Added contact person: {name} ({role})'
        )
        db.session.add(activity)
        
        company.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Contact person added successfully.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding contact person: {str(e)}', 'error')
    
    return redirect(url_for('sales.view_lead_details', company_id=company_id))

@sales_bp.route('/edit_contact_person/<int:contact_person_id>', methods=['POST'])
@login_required
@role_required(['SalesManager'])
def edit_contact_person(contact_person_id):
    contact_person = ContactPerson.query.get_or_404(contact_person_id)
    company = contact_person.company
    
    # Ensure this company is assigned to current sales manager
    if company.assigned_to != current_user.id:
        flash('You do not have permission to update this company.', 'error')
        return redirect(url_for('sales.dashboard'))
    
    old_name = contact_person.name
    contact_person.name = request.form.get('name') or contact_person.name
    contact_person.role = request.form.get('role')
    contact_person.email = request.form.get('email')
    contact_person.phone = request.form.get('phone')
    contact_person.mobile = request.form.get('mobile')
    contact_person.position = request.form.get('position')
    contact_person.department = request.form.get('department')
    contact_person.notes = request.form.get('notes')
    
    is_decision_maker = request.form.get('is_decision_maker') == 'on'
    
    try:
        # If this is set as a decision maker, unset any existing decision makers
        if is_decision_maker and not contact_person.is_decision_maker:
            existing_decision_makers = ContactPerson.query.filter_by(
                company_id=company.id, 
                is_decision_maker=True
            ).all()
            for dm in existing_decision_makers:
                dm.is_decision_maker = False
        
        contact_person.is_decision_maker = is_decision_maker
        contact_person.updated_at = datetime.utcnow()
        
        # Log the activity
        activity = Activity(
            company_id=company.id,
            user_id=current_user.id,
            action_type='contact_updated',
            details=f'Updated contact person: {contact_person.name}'
        )
        db.session.add(activity)
        
        company.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Contact person updated successfully.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating contact person: {str(e)}', 'error')
    
    return redirect(url_for('sales.view_lead_details', company_id=company.id))

@sales_bp.route('/delete_contact_person/<int:contact_person_id>', methods=['POST'])
@login_required
@role_required(['SalesManager'])
def delete_contact_person(contact_person_id):
    contact_person = ContactPerson.query.get_or_404(contact_person_id)
    company = contact_person.company
    
    # Ensure this company is assigned to current sales manager
    if company.assigned_to != current_user.id:
        flash('You do not have permission to update this company.', 'error')
        return redirect(url_for('sales.dashboard'))
    
    try:
        contact_name = contact_person.name
        
        # Log the activity before deletion
        activity = Activity(
            company_id=company.id,
            user_id=current_user.id,
            action_type='contact_deleted',
            details=f'Deleted contact person: {contact_name}'
        )
        db.session.add(activity)
        
        db.session.delete(contact_person)
        company.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Contact person deleted successfully.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting contact person: {str(e)}', 'error')
    
    return redirect(url_for('sales.view_lead_details', company_id=company.id))