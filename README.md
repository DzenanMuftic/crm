# Sales Pipeline Platform

A comprehensive Flask-based web platform for managing banking product sales pipelines. The platform enables HQ users to upload company data, apply rule-based analysis to suggest potential banking products, and manage the progression of companies from suspects to prospects to customers.

## Features

- **Multi-role authentication system** (HQ, Branch Manager, Sales Manager)
- **Excel/CSV data import** with flexible column mapping
- **Rule-based product suggestion engine** (configurable)
- **Complete CRM workflow** (Suspect → Prospect → Customer)
- **Activity logging and tracking**
- **Modern responsive UI** with Tailwind CSS
- **Role-based dashboards** with relevant metrics and actions

## Quick Start

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Installation

1. Clone or download the project files to your local machine

2. Create a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install required packages:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the application:
   ```bash
   python app.py
   ```

5. Open your web browser and navigate to:
   ```
   http://localhost:5000
   ```

## Demo Accounts

The system comes pre-loaded with demo users and sample data:

| Role | Username | Password | Description |
|------|----------|----------|-------------|
| **HQ User** | `hq_user1` | `pass123` | Full access to all features, data upload, rule management |
| **Branch Manager** | `branch_manager1` | `pass123` | Manage branch companies, assign to sales managers |
| **Sales Manager** | `sales_manager1` | `pass123` | Manage individual leads through the CRM workflow |

### Additional Demo Accounts
- **Branch Manager**: `branch_manager2` / `pass123`
- **Sales Managers**: `sales_manager2`, `sales_manager3` / `pass123`

## User Workflows

### HQ User Workflow
1. **Upload Company Data**: Import Excel/CSV files with company information
2. **Configure Rules**: Set up product suggestion rules based on company metrics
3. **Apply Suggestions**: Generate product recommendations for all companies
4. **Delegate Companies**: Assign companies to branch managers by municipality or criteria
5. **Monitor Progress**: View overall pipeline statistics and activities

### Branch Manager Workflow
1. **View Branch Dashboard**: See companies assigned to your branch
2. **Assign to Sales Team**: Delegate suspects to individual sales managers
3. **Monitor Team Performance**: Track each sales manager's conversion rates
4. **Review Activities**: Monitor team activities and progress

### Sales Manager Workflow
1. **Contact Suspects**: Call companies to identify decision makers
2. **Qualify Leads**: Mark suspects as qualified prospects or unqualified
3. **Schedule Meetings**: Set up meetings with decision makers
4. **Track Interactions**: Log meeting outcomes and notes
5. **Convert to Customers**: Record successful conversions with product details

## Data Import Format

When uploading company data, the system supports flexible column mapping. Your Excel/CSV file should contain:

### Required Column
- **Company Name** (or variations like "Name", "Business Name")

### Optional Columns
- **Address**: Company address
- **Municipality/City**: Location for branch assignment
- **Industry**: Business sector
- **Revenue**: Annual revenue (numbers only, currency symbols will be removed)
- **Employees**: Number of employees
- **Profit/Loss**: Profit or loss amount (positive for profit, negative for loss)

### Example Data Format
```csv
Company Name,Address,Municipality,Industry,Revenue,Employees,Profit/Loss
Tech Solutions Inc,123 Business Ave,Austin,Technology,250000,8,50000
BuildRight Construction,456 Builder St,Houston,Construction,800000,25,-20000
Green Foods Market,789 Organic St,Austin,Retail,180000,12,25000
```

## Product Suggestions

The platform includes a rule-based suggestion engine with default rules for:

- **Business Loans**: For high-revenue companies or those needing cash flow
- **Credit Cards**: For medium-sized profitable companies  
- **Bank Guarantees**: For construction and trade companies

Rules can be customized by HQ users based on:
- Revenue range
- Employee count
- Profit/loss status
- Industry type

## Technology Stack

- **Backend**: Flask (Python)
- **Database**: SQLite (easily upgradeable to PostgreSQL/MySQL)
- **ORM**: SQLAlchemy with Flask-SQLAlchemy
- **Authentication**: Flask-Login
- **Frontend**: HTML5, Tailwind CSS, JavaScript
- **Data Processing**: Pandas, OpenPyXL
- **Templates**: Jinja2

## Project Structure

```
sales_pipeline_platform/
├── app.py                 # Main Flask application
├── models.py             # Database models
├── auth.py               # Authentication blueprint
├── main.py               # HQ functionality blueprint
├── branch.py             # Branch manager blueprint  
├── sales.py              # Sales manager blueprint
├── data_processing.py    # Excel import and rules engine
├── init_data.py          # Demo data initialization
├── templates/            # HTML templates
│   ├── base.html
│   ├── login.html
│   ├── hq_dashboard.html
│   ├── branch_dashboard.html
│   ├── sales_dashboard.html
│   ├── lead_details.html
│   ├── upload.html
│   └── profile.html
├── uploads/              # Temporary file storage
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## Database Schema

### Users Table
- ID, Username, Password Hash, Role, Full Name, Email, Created Date

### Companies Table  
- ID, Name, Address, Municipality, Industry, Revenue, Employees, Profit/Loss
- Status, Assignment fields, Meeting details, Customer information
- Timestamps, Suggested products

### Activities Table
- ID, Company ID, User ID, Action Type, Details, Old/New values, Timestamp

### Suggestion Rules Table
- ID, Product Name, Rule criteria (revenue, employees, profit, industry)
- Active status, Creation date

## Security Features

- **Role-based access control**: Users can only access appropriate features
- **Session management**: Secure login/logout with Flask-Login
- **CSRF protection**: Forms protected against cross-site request forgery  
- **Input validation**: Server-side validation of all form inputs
- **File upload security**: Restricted file types and size limits

## Customization

### Adding New User Roles
1. Update the `User` model in `models.py`
2. Create new blueprint file for the role
3. Add role-specific templates
4. Register blueprint in `app.py`

### Extending Suggestion Rules
1. Modify `SuggestionRule` model for new criteria
2. Update `evaluate_rule()` function in `data_processing.py`
3. Add UI controls in rules management templates

### Database Migration
The platform uses Flask-Migrate for database changes:
```bash
flask db init      # Initialize migrations (first time)
flask db migrate   # Create migration after model changes  
flask db upgrade   # Apply migrations to database
```

## Production Deployment

For production deployment:

1. **Environment Variables**:
   ```bash
   export SECRET_KEY="your-secure-secret-key"
   export DATABASE_URL="postgresql://user:pass@localhost/sales_db"
   ```

2. **Database**: Upgrade to PostgreSQL or MySQL
3. **Web Server**: Use Gunicorn + Nginx
4. **Security**: Enable HTTPS, update CSRF settings
5. **Monitoring**: Add logging and error tracking

## Support

This is a demonstration platform showcasing modern web development practices with Flask. The codebase is well-documented and modular, making it easy to understand, maintain, and extend.

## License

This project is created for demonstration purposes. Feel free to use, modify, and extend it for your own projects.