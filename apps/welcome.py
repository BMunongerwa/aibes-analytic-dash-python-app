"""
Welcome Page - Displays company info, user details, and dashboard statistics
Shows total stands and total square meters from the stands table
"""

import dash
from dash import dcc, html, callback, Input, Output, State, ctx
import dash_bootstrap_components as dbc
from flask import session
from sqlalchemy import create_engine, text
import pandas as pd
import logging
import plotly.graph_objs as go
from datetime import datetime, timedelta
import json

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_user_db_engine():
    """Get database engine from user session"""
    if 'db_connection_string' in session and session['db_connection_string']:
        try:
            conn_str = session['db_connection_string']
            if conn_str.startswith('mysql://'):
                conn_str = conn_str.replace('mysql://', 'mysql+pymysql://')
            engine = create_engine(conn_str, connect_args={'connect_timeout': 10})
            return engine
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            return None
    return None

def get_company_info():
    """Get company information from database"""
    try:
        engine = get_user_db_engine()
        if not engine:
            return {
                'company_name': 'AIBES DATA ANALYSIS',
                'logo_path': None
            }
        
        query = "SELECT company_name, logo_path FROM aibesinsights_company_settings WHERE id = 1"
        result = pd.read_sql(query, engine)
        engine.dispose()
        
        if not result.empty:
            row = result.iloc[0]
            return {
                'company_name': row['company_name'] or 'AIBES DATA ANALYSIS',
                'logo_path': row['logo_path']
            }
        else:
            return {
                'company_name': 'AIBES DATA ANALYSIS',
                'logo_path': None
            }
    except Exception as e:
        logger.error(f"Error getting company info: {e}")
        return {
            'company_name': 'AIBES DATA ANALYSIS',
            'logo_path': None
        }

def get_stands_statistics():
    """Get total stands count and total square meters from stands table"""
    try:
        engine = get_user_db_engine()
        if not engine:
            return {'total_stands': 0, 'total_sqm': 0, 'stands_sold': 0, 'sqm_sold': 0, 'total_value': 0, 'value_sold': 0, 'error': 'No database connection'}
        
        # Query to get stands statistics including sales data
        query = """
        SELECT 
            COUNT(*) as total_stands,
            COALESCE(SUM(s.size), 0) as total_sqm,
            COALESCE(SUM(s.sale_value), 0) as total_value,
            (SELECT COUNT(customer_id) FROM customer_accounts WHERE sale_type_id != 3 AND deleted = 0) as stands_sold,
            COALESCE((SELECT SUM(s2.size) FROM Stands s2 INNER JOIN customer_accounts ca ON s2.id = ca.stand_id WHERE ca.sale_type_id != 3 AND ca.deleted = 0), 0) as sqm_sold,
            COALESCE((SELECT SUM(s2.sale_value) FROM Stands s2 INNER JOIN customer_accounts ca ON s2.id = ca.stand_id WHERE ca.sale_type_id != 3 AND ca.deleted = 0), 0) as value_sold
        FROM Stands s
        """
        
        result = pd.read_sql(query, engine)
        engine.dispose()
        
        if not result.empty:
            row = result.iloc[0]
            total_stands = int(row['total_stands']) if row['total_stands'] else 0
            total_sqm = float(row['total_sqm']) if row['total_sqm'] else 0.0
            stands_sold = int(row['stands_sold']) if row['stands_sold'] else 0
            sqm_sold = float(row['sqm_sold']) if row['sqm_sold'] else 0.0
            total_value = float(row['total_value']) if row['total_value'] else 0.0
            value_sold = float(row['value_sold']) if row['value_sold'] else 0.0
            
            # Calculate percentages and remaining
            stands_percentage = (stands_sold / total_stands * 100) if total_stands > 0 else 0
            sqm_percentage = (sqm_sold / total_sqm * 100) if total_sqm > 0 else 0
            value_percentage = (value_sold / total_value * 100) if total_value > 0 else 0
            
            return {
                'total_stands': total_stands,
                'total_sqm': total_sqm,
                'stands_sold': stands_sold,
                'sqm_sold': sqm_sold,
                'total_value': total_value,
                'value_sold': value_sold,
                'stands_remaining': total_stands - stands_sold,
                'sqm_remaining': total_sqm - sqm_sold,
                'stands_percentage': stands_percentage,
                'sqm_percentage': sqm_percentage,
                'value_percentage': value_percentage,
                'error': None
            }
        else:
            return {'total_stands': 0, 'total_sqm': 0, 'stands_sold': 0, 'sqm_sold': 0, 'total_value': 0, 'value_sold': 0, 'error': 'No data found'}
    except Exception as e:
        logger.error(f"Error getting stands statistics: {e}")
        return {'total_stands': 0, 'total_sqm': 0, 'stands_sold': 0, 'sqm_sold': 0, 'total_value': 0, 'value_sold': 0, 'error': str(e)}

def get_projects_list():
    """Get list of all projects"""
    try:
        engine = get_user_db_engine()
        if not engine:
            return []
        
        query = "SELECT id, name FROM Projects ORDER BY name"
        result = pd.read_sql(query, engine)
        engine.dispose()
        
        if not result.empty:
            return [{"label": row['name'], "value": row['id']} for _, row in result.iterrows()]
        return []
    except Exception as e:
        logger.error(f"Error getting projects list: {e}")
        return []

def get_stands_by_project(project_id=None):
    """Get stands availability and reservation by project"""
    try:
        engine = get_user_db_engine()
        if not engine:
            return pd.DataFrame()
        
        if project_id:
            query = """
            SELECT 
                p.name as project_name,
                SUM(CASE WHEN s.available = 1 THEN 1 ELSE 0 END) as available_stands,
                SUM(CASE WHEN s.available = 0 THEN 1 ELSE 0 END) as reserved_stands,
                COALESCE(SUM(CASE WHEN s.available = 1 THEN s.size ELSE 0 END), 0) as available_sqm,
                COALESCE(SUM(CASE WHEN s.available = 0 THEN s.size ELSE 0 END), 0) as reserved_sqm,
                COALESCE(SUM(CASE WHEN s.available = 1 THEN s.sale_value ELSE 0 END), 0) as available_value,
                COALESCE(SUM(CASE WHEN s.available = 0 THEN s.sale_value ELSE 0 END), 0) as reserved_value
            FROM Stands s
            INNER JOIN Projects p ON s.project_id = p.id
            WHERE s.project_id = %s
            GROUP BY p.id, p.name
            """
            result = pd.read_sql(query, engine, params=(project_id,))
        else:
            query = """
            SELECT 
                p.name as project_name,
                SUM(CASE WHEN s.available = 1 THEN 1 ELSE 0 END) as available_stands,
                SUM(CASE WHEN s.available = 0 THEN 1 ELSE 0 END) as reserved_stands,
                COALESCE(SUM(CASE WHEN s.available = 1 THEN s.size ELSE 0 END), 0) as available_sqm,
                COALESCE(SUM(CASE WHEN s.available = 0 THEN s.size ELSE 0 END), 0) as reserved_sqm,
                COALESCE(SUM(CASE WHEN s.available = 1 THEN s.sale_value ELSE 0 END), 0) as available_value,
                COALESCE(SUM(CASE WHEN s.available = 0 THEN s.sale_value ELSE 0 END), 0) as reserved_value
            FROM Stands s
            INNER JOIN Projects p ON s.project_id = p.id
            GROUP BY p.id, p.name
            ORDER BY p.name
            """
            result = pd.read_sql(query, engine)
        
        engine.dispose()
        return result
    except Exception as e:
        logger.error(f"Error getting stands by project: {e}")
        return pd.DataFrame()

def save_report_to_database(report_title, report_html, report_pdf_bytes, project_id=None, stats_data=None):
    """Save report to aibesanalytics_reports table"""
    try:
        engine = get_user_db_engine()
        if not engine:
            logger.error("No database connection for saving report")
            return None
        
        # Get username from session
        username = session.get('username', 'Unknown User')
        
        # Prepare data to insert
        report_data = {
            'title': report_title,
            'report_type': 'Welcome Summary',
            'description': f"Welcome page summary report for project {project_id or 'All'}",
            'generated_by': username,
            'generated_date': datetime.now(),
            'project_id': project_id,
            'report_content': report_html,
            'report_pdf': report_pdf_bytes,
            'status': 'completed',
            'summary_data': json.dumps(stats_data) if stats_data else None
        }
        
        # Insert into database
        with engine.connect() as conn:
            # Check if table exists, if not create it
            try:
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS aibesanalytics_reports (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        title VARCHAR(255),
                        report_type VARCHAR(100),
                        description TEXT,
                        generated_by VARCHAR(100),
                        generated_date DATETIME,
                        project_id INT,
                        report_content LONGTEXT,
                        report_pdf LONGBLOB,
                        status VARCHAR(50),
                        summary_data JSON,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                conn.commit()
            except Exception as e:
                logger.info(f"Table already exists or error: {e}")
            
            # Insert report
            insert_query = text("""
                INSERT INTO aibesanalytics_reports 
                (title, report_type, description, generated_by, generated_date, project_id, report_content, report_pdf, status, summary_data)
                VALUES (:title, :report_type, :description, :generated_by, :generated_date, :project_id, :report_content, :report_pdf, :status, :summary_data)
            """)
            
            result = conn.execute(insert_query, report_data)
            conn.commit()
            report_id = result.lastrowid
            
        engine.dispose()
        return report_id
    except Exception as e:
        logger.error(f"Error saving report to database: {e}")
        return None

def get_reports_history():
    """Get list of recent reports for the logged-in user"""
    try:
        engine = get_user_db_engine()
        if not engine:
            return []
        
        username = session.get('username', 'Unknown User')
        query = """
        SELECT id, title, generated_date, project_id, report_type
        FROM aibesanalytics_reports
        WHERE generated_by = %s
        ORDER BY generated_date DESC
        LIMIT 20
        """
        result = pd.read_sql(query, engine, params=(username,))
        engine.dispose()
        
        if result.empty:
            return []
        
        options = []
        for _, row in result.iterrows():
            label = f"{row['title']} - {row['generated_date'].strftime('%Y-%m-%d %H:%M')}"
            options.append({"label": label, "value": row['id']})
        
        return options
    except Exception as e:
        logger.error(f"Error getting reports history: {e}")
        return []

def get_report_by_id(report_id):
    """Get a specific report by ID"""
    try:
        engine = get_user_db_engine()
        if not engine:
            return None
        
        query = """
        SELECT id, title, report_html, report_pdf, generated_date, summary_data
        FROM aibesanalytics_reports
        WHERE id = %s
        """
        result = pd.read_sql(query, engine, params=(report_id,))
        engine.dispose()
        
        if result.empty:
            return None
        
        row = result.iloc[0]
        return {
            'id': row['id'],
            'title': row['title'],
            'html': row['report_html'],
            'pdf': row['report_pdf'],
            'date': row['generated_date'],
            'summary_data': json.loads(row['summary_data']) if row['summary_data'] else None
        }
    except Exception as e:
        logger.error(f"Error getting report: {e}")
        return None

def get_stands_trend_data(project_id=None):
    """Get yearly trend data for stands over time"""
    try:
        engine = get_user_db_engine()
        if not engine:
            return pd.DataFrame()
        
        group_by = 'YEAR(ca.registration_date)'
        period_select = 'YEAR(ca.registration_date) as period'
        
        # Build WHERE clause
        where_clause = ''
        params = []
        if project_id:
            where_clause = 'WHERE s.project_id = %s'
            params.append(project_id)
        
        if where_clause:
            where_clause += ' AND ca.sale_type_id != 3 AND ca.deleted = 0'
        else:
            where_clause = 'WHERE ca.sale_type_id != 3 AND ca.deleted = 0'
        
        query = f"""
        SELECT 
            {period_select},
            COUNT(DISTINCT ca.customer_id) as cumulative_sales,
            COALESCE(SUM(s.size), 0) as cumulative_sqm
        FROM Stands s
        LEFT JOIN customer_accounts ca ON s.id = ca.stand_id
        {where_clause}
        GROUP BY {group_by}
        ORDER BY period ASC
        """
        
        if params:
            result = pd.read_sql(query, engine, params=tuple(params))
        else:
            result = pd.read_sql(query, engine)
        
        engine.dispose()
        return result
    except Exception as e:
        logger.error(f"Error getting trend data: {e}")
        return pd.DataFrame()

# Define the layout
layout = html.Div([
    dcc.Interval(id='welcome-refresh-interval', interval=300000, n_intervals=0),  # Refresh every 5 minutes
    dcc.Store(id='welcome-stats-store', data={}),
    
    dbc.Container([
        # Welcome Header Section
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        dbc.Row([
                            # Logo and Company Info
                            dbc.Col([
                                html.Div([
                                    html.I(className="fas fa-building", style={
                                        "fontSize": "3rem",
                                        "color": "#052c58e0",
                                        "marginBottom": "1rem"
                                    }),
                                ], className="text-center mb-3"),
                                html.H3(id="company-name-display", children="AIBES DATA ANALYSIS", className="text-center mb-3"),
                            ], md=4, className="text-center border-end"),
                            
                            # Welcome Message
                            dbc.Col([
                                html.H2([
                                    "Welcome ",
                                    html.Span(id="welcome-username", children="User", style={"color": "#0defdc"})
                                ], className="mb-3"),
                                html.P([
                                    "Welcome to your AIBES Analytics Platform. ",
                                    "Here you can view your company overview and key statistics."
                                ], className="lead text-muted mb-0"),
                            ], md=8, className="d-flex flex-column justify-content-center"),
                        ], className="align-items-center")
                    ])
                ], className="shadow-sm mb-4", style={"backgroundColor": "#f8f9fa"})
            ], width=12)
        ], className="mt-4 mb-4"),
        
        # Key Statistics Section
        dbc.Row([
            # Total Stands Card
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.Div([
                            html.I(className="fas fa-chart-bar", style={
                                "fontSize": "2.5rem",
                                "color": "#0defdc"
                            })
                        ], className="text-center mb-3"),
                        html.H6("Total Stands in System", className="card-title text-center text-muted"),
                        html.H2(id="total-stands-display", children="0", className="text-center font-weight-bold mb-0", 
                               style={"color": "#0defdc", "fontSize": "2.5rem"}),
                    ], className="text-center py-4")
                ], className="shadow-sm", style={"backgroundColor": "#f8f9fa", "border": "none"})
            ], md=6, className="mb-4"),
            
            # Total Square Meters Card
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.Div([
                            html.I(className="fas fa-ruler-combined", style={
                                "fontSize": "2.5rem",
                                "color": "#075E54"
                            })
                        ], className="text-center mb-3"),
                        html.H6("Total Square Meters", className="card-title text-center text-muted"),
                        html.H2(id="total-sqm-display", children="0.00", className="text-center font-weight-bold mb-0", 
                               style={"color": "#075E54", "fontSize": "2.5rem"}),
                        html.P("m²", className="text-center text-muted mt-2 mb-0"),
                    ], className="text-center py-4")
                ], className="shadow-sm", style={"backgroundColor": "#f8f9fa", "border": "none"})
            ], md=6, className="mb-4"),
        ], className="mb-4"),

        # Stands Comparison Section
        dbc.Row([
            # Stands Sold vs Remaining
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="fas fa-home me-2"),
                        "Stands Analysis"
                    ], className="bg-light text-dark"),
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                html.H6("Stands Sold", className="text-muted mb-1"),
                                html.H4(id="stands-sold-display", children="0", className="mb-1", style={"color": "#28a745"}),
                                html.P(id="stands-sold-percentage", children="0%", className="text-success mb-3", style={"fontSize": "0.9rem"}),
                            ], md=6),
                            dbc.Col([
                                html.H6("Stands Remaining", className="text-muted mb-1"),
                                html.H4(id="stands-remaining-display", children="0", className="mb-1", style={"color": "#dc3545"}),
                                html.P(id="stands-remaining-percentage", children="0%", className="text-danger mb-3", style={"fontSize": "0.9rem"}),
                            ], md=6),
                        ]),
                        dbc.Progress(id="stands-progress", value=0, style={"height": "25px"}),
                    ])
                ], className="shadow-sm")
            ], md=6, className="mb-4"),

            # Square Meters Sold vs Remaining
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="fas fa-ruler-combined me-2"),
                        "Square Meters Analysis"
                    ], className="bg-light text-dark"),
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                html.H6("m² Sold", className="text mb-1"),
                                html.H4(id="sqm-sold-display", children="0.00", className="mb-1", style={"color": "#28a745"}),
                                html.P(id="sqm-sold-percentage", children="0%", className="text-success mb-3", style={"fontSize": "0.9rem"}),
                            ], md=6),
                            dbc.Col([
                                html.H6("m² Remaining", className="text mb-1"),
                                html.H4(id="sqm-remaining-display", children="0.00", className="mb-1", style={"color": "#dc3545"}),
                                html.P(id="sqm-remaining-percentage", children="0%", className="text-danger mb-3", style={"fontSize": "0.9rem"}),
                            ], md=6),
                        ]),
                        dbc.Progress(id="sqm-progress", value=0, style={"height": "25px"}),
                    ])
                ], className="shadow-sm")
            ], md=6, className="mb-4"),
        ], className="mb-4"),

        # Value Analysis Section
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="fas fa-dollar-sign me-2"),
                        "Financial Analysis"
                    ], className="bg-light text-dark"),
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                html.H6("Total Value (All Stands)", className="mb-1"),
                                html.H4(id="total-value-display", children="0.00", className="mb-1", style={"color": "#0defdc"}),
                            ], md=6, className="mb-3"),
                            dbc.Col([
                                html.H6("Value Sold", className="mb-1"),
                                html.H4(id="value-sold-display", children="0.00", className="mb-1", style={"color": "#28a745"}),
                                html.P(id="value-sold-percentage", children="0%", className="text-success mb-0", style={"fontSize": "0.9rem"}),
                            ], md=6, className="mb-3"),
                        ]),
                        html.Hr(className="my-3"),
                        dbc.Row([
                            dbc.Col([
                                html.H6("Value Remaining", className="mb-1"),
                                html.H4(id="value-remaining-display", children="0.00", className="mb-0", style={"color": "#dc3545"}),
                            ], md=6),
                        ]),
                        dbc.Progress(id="value-progress", value=0, style={"height": "25px", "marginTop": "15px"}),
                    ])
                ], className="shadow-sm")
            ], width=12, className="mb-4"),
        ], className="mb-4"),
        
        # Charts and Analysis Section
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="fas fa-chart-pie me-2"),
                        "Stands & Square Meters Analysis"
                    ], className="bg-light text-dark"),
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Filter by Project", className="fw-bold"),
                                dcc.Dropdown(
                                    id='welcome-project-filter',
                                    options=[{"label": "All Projects", "value": "all"}],
                                    value="all",
                                    className="mb-3"
                                ),
                            ], md=4),
                            dbc.Col([
                                html.Div(id='project-filter-placeholder')
                            ], md=8)
                        ]),
                        dbc.Row([
                            dbc.Col([
                                dcc.Graph(id='welcome-stands-chart')
                            ], md=6, className="mb-3"),
                            dbc.Col([
                                dcc.Graph(id='welcome-sqm-chart')
                            ], md=6, className="mb-3"),
                        ]),
                    ])
                ], className="shadow-sm")
            ], width=12, className="mb-4"),
        ], className="mb-4"),

        # Trend Analysis Section
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="fas fa-chart-line me-2"),
                        "Sales Trend Analysis"
                    ], className="bg-light text-dark"),
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Project", className="fw-bold"),
                                dcc.Dropdown(
                                    id='welcome-trend-project-filter',
                                    options=[{"label": "All Projects", "value": "all"}],
                                    value="all",
                                    className="mb-3"
                                ),
                            ], md=12),
                        ]),
                        dcc.Graph(id='welcome-trend-chart')
                    ])
                ], className="shadow-sm")
            ], width=12, className="mb-4"),
        ], className="mb-4"),

        # Report Generation Section
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="fas fa-file-pdf me-2"),
                        "Generate Welcome Summary Report"
                    ], className="bg-light fw-bold"),
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Select Project", className="fw-bold"),
                                dcc.Dropdown(
                                    id='welcome-report-project',
                                    options=[{"label": "All Projects", "value": "all"}],
                                    value="all"
                                ),
                            ], md=6),
                            dbc.Col([
                                html.Div(style={"paddingTop": "32px"}),
                                dbc.Button([
                                    html.I(className="fas fa-download me-2"),
                                    "Generate & Save Report"
                                ], id="welcome-generate-report-btn", color="success", className="w-100")
                            ], md=6)
                        ]),
                        html.Hr(),
                        dbc.Alert(
                            id='welcome-report-status',
                            children="Click the button to generate a summary report",
                            color="info",
                            className="mb-0 mt-3",
                            is_open=True
                        ),
                        html.Div(id='welcome-report-download', style={"display": "none"}),
                        
                        # Report Preview Section
                        html.Hr(),
                        html.H5("Recent Reports", className="mt-4 mb-3"),
                        dbc.Row([
                            dbc.Col([
                                dcc.Dropdown(
                                    id='welcome-report-history',
                                    placeholder="Select a report to preview...",
                                    className="mb-3"
                                ),
                            ], md=9),
                            dbc.Col([
                                dbc.Button([
                                    html.I(className="fas fa-eye me-2"),
                                    "Preview"
                                ], id="welcome-preview-report-btn", color="info", className="w-100")
                            ], md=3)
                        ]),
                        dbc.Modal([
                            dbc.ModalHeader(
                                dbc.ModalTitle("Report Preview", className="fw-bold"),
                                close_button=True
                            ),
                            dbc.ModalBody(
                                id='welcome-report-preview-content',
                                style={"maxHeight": "70vh", "overflow-y": "auto"}
                            ),
                            dbc.ModalFooter([
                                dbc.Button("Close", id="welcome-preview-close-btn", color="secondary"),
                                dbc.Button([
                                    html.I(className="fas fa-download me-2"),
                                    "Download PDF"
                                ], id="welcome-download-report-btn", color="success")
                            ])
                        ],
                            id="welcome-report-preview-modal",
                            size="lg",
                            centered=True,
                            scrollable=True
                        ),
                        html.Div(id='welcome-report-pdf-download', style={"display": "none"}),
                    ])
                ], className="shadow-sm")
            ], width=12, className="mb-4"),
        ], className="mb-4"),
        
        # Quick Actions
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="fas fa-rocket me-2"),
                        "Quick Actions"
                    ], className="bg-light"),
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                dbc.Button([
                                    html.I(className="fas fa-chart-line me-2"),
                                    "Dashboard"
                                ], href="/apps/dashboard", color="primary", className="w-100 mb-2")
                            ], md=6, className="mb-3"),
                            dbc.Col([
                                dbc.Button([
                                    html.I(className="fas fa-map-marked-alt me-2"),
                                    "Land Bank"
                                ], href="/apps/land_bank_analysis", color="info", className="w-100 mb-2")
                            ], md=6, className="mb-3"),
                        ]),
                        dbc.Row([
                            dbc.Col([
                                dbc.Button([
                                    html.I(className="fas fa-bar-chart me-2"),
                                    "Sales Analysis"
                                ], href="/apps/sales_analysis", color="success", className="w-100 mb-2")
                            ], md=6, className="mb-3"),
                            dbc.Col([
                                dbc.Button([
                                    html.I(className="fas fa-file-pdf me-2"),
                                    "Reports"
                                ], href="/apps/reports_view", color="warning", className="w-100 mb-2")
                            ], md=6, className="mb-3"),
                        ]),
                    ])
                ], className="shadow-sm")
            ], width=12)
        ], className="mb-4"),
        
        # Information Section
        dbc.Row([
            dbc.Col([
                dbc.Alert([
                    html.I(className="fas fa-info-circle me-2"),
                    "Your dashboard data is automatically updated. Statistics are recalculated every 5 minutes."
                ], color="info", className="mb-0")
            ], width=12)
        ])
        
    ], fluid=True, className="py-4")
])

# Callback to load company info and user data
@callback(
    [Output('company-name-display', 'children'),
     Output('welcome-username', 'children'),
     Output('welcome-stats-store', 'data')],
    [Input('welcome-refresh-interval', 'n_intervals')],
    prevent_initial_call=False
)
def load_welcome_data(n_intervals):
    """Load company info, username, and stands statistics"""
    # Get company info
    company_info = get_company_info()
    company_name = company_info.get('company_name', 'AIBES DATA ANALYSIS')
    
    # Get username from session
    username = session.get('user_data', {}).get('username', 'User')
    
    # Get stands statistics
    stats = get_stands_statistics()
    
    return company_name, username, stats

# Callback to update statistics display
@callback(
    [Output('total-stands-display', 'children'),
     Output('total-sqm-display', 'children'),
     Output('stands-sold-display', 'children'),
     Output('stands-remaining-display', 'children'),
     Output('stands-sold-percentage', 'children'),
     Output('stands-remaining-percentage', 'children'),
     Output('stands-progress', 'value'),
     Output('sqm-sold-display', 'children'),
     Output('sqm-remaining-display', 'children'),
     Output('sqm-sold-percentage', 'children'),
     Output('sqm-remaining-percentage', 'children'),
     Output('sqm-progress', 'value'),
     Output('total-value-display', 'children'),
     Output('value-sold-display', 'children'),
     Output('value-remaining-display', 'children'),
     Output('value-sold-percentage', 'children'),
     Output('value-progress', 'value')],
    [Input('welcome-stats-store', 'data')],
    prevent_initial_call=False
)
def update_statistics_display(stats_data):
    """Update all statistics displays"""
    if not stats_data:
        return ["0"] * 17
    
    total_stands = stats_data.get('total_stands', 0)
    total_sqm = stats_data.get('total_sqm', 0)
    stands_sold = stats_data.get('stands_sold', 0)
    stands_remaining = stats_data.get('stands_remaining', 0)
    stands_percentage = stats_data.get('stands_percentage', 0)
    
    sqm_sold = stats_data.get('sqm_sold', 0)
    sqm_remaining = stats_data.get('sqm_remaining', 0)
    sqm_percentage = stats_data.get('sqm_percentage', 0)
    
    total_value = stats_data.get('total_value', 0)
    value_sold = stats_data.get('value_sold', 0)
    value_percentage = stats_data.get('value_percentage', 0)
    value_remaining = total_value - value_sold
    
    # Ensure percentages are numeric and in valid range (0-100)
    stands_percentage = float(stands_percentage) if stands_percentage else 0
    stands_percentage = min(100, max(0, stands_percentage))
    
    sqm_percentage = float(sqm_percentage) if sqm_percentage else 0
    sqm_percentage = min(100, max(0, sqm_percentage))
    
    value_percentage = float(value_percentage) if value_percentage else 0
    value_percentage = min(100, max(0, value_percentage))
    
    # Format values
    total_sqm_formatted = f"{total_sqm:,.2f}"
    sqm_sold_formatted = f"{sqm_sold:,.2f}"
    sqm_remaining_formatted = f"{sqm_remaining:,.2f}"
    
    total_value_formatted = f"{total_value:,.2f}"
    value_sold_formatted = f"{value_sold:,.2f}"
    value_remaining_formatted = f"{value_remaining:,.2f}"
    
    stands_sold_pct = f"{stands_percentage:.1f}%"
    stands_remaining_pct = f"{100 - stands_percentage:.1f}%"
    
    sqm_sold_pct = f"{sqm_percentage:.1f}%"
    sqm_remaining_pct = f"{100 - sqm_percentage:.1f}%"
    
    value_sold_pct = f"{value_percentage:.1f}%"
    
    return [
        str(total_stands),
        total_sqm_formatted,
        str(stands_sold),
        str(stands_remaining),
        stands_sold_pct,
        stands_remaining_pct,
        stands_percentage,
        sqm_sold_formatted,
        sqm_remaining_formatted,
        sqm_sold_pct,
        sqm_remaining_pct,
        sqm_percentage,
        total_value_formatted,
        value_sold_formatted,
        value_remaining_formatted,
        value_sold_pct,
        value_percentage
    ]

# Callback to populate project filters on page load
@callback(
    [Output('welcome-project-filter', 'options'),
     Output('welcome-trend-project-filter', 'options'),
     Output('welcome-report-project', 'options')],
    [Input('welcome-refresh-interval', 'n_intervals')],
    prevent_initial_call=False
)
def update_project_filters(n_intervals):
    """Update project filter dropdown options"""
    projects = get_projects_list()
    options = [{"label": "All Projects", "value": "all"}] + projects
    return options, options, options

# Callback to update stands and sqm charts
@callback(
    [Output('welcome-stands-chart', 'figure'),
     Output('welcome-sqm-chart', 'figure')],
    [Input('welcome-project-filter', 'value')],
    prevent_initial_call=False
)
def update_stands_charts(project_id):
    """Update stands availability and sqm charts"""
    try:
        # Convert 'all' to None for the function
        proj_id = None if project_id == 'all' else project_id
        data = get_stands_by_project(proj_id)
        
        if data.empty:
            empty_fig = go.Figure()
            empty_fig.add_annotation(text="No data available")
            return empty_fig, empty_fig
        
        # Stands chart
        stands_fig = go.Figure(data=[
            go.Bar(x=data['project_name'], y=data['available_stands'], name='Available', marker_color='#28a745'),
            go.Bar(x=data['project_name'], y=data['reserved_stands'], name='Reserved', marker_color='#dc3545')
        ])
        stands_fig.update_layout(
            title="Stands Availability Status",
            barmode='stack',
            xaxis_title="Project",
            yaxis_title="Number of Stands",
            hovermode='x unified',
            showlegend=True,
            template="plotly_white",
            height=400
        )
        
        # Square meters chart
        sqm_fig = go.Figure(data=[
            go.Bar(x=data['project_name'], y=data['available_sqm'], name='Available (m²)', marker_color='#17a2b8'),
            go.Bar(x=data['project_name'], y=data['reserved_sqm'], name='Reserved (m²)', marker_color='#fd7e14')
        ])
        sqm_fig.update_layout(
            title="Square Meters Availability Status",
            barmode='stack',
            xaxis_title="Project",
            yaxis_title="Square Meters (m²)",
            hovermode='x unified',
            showlegend=True,
            template="plotly_white",
            height=400
        )
        
        return stands_fig, sqm_fig
    except Exception as e:
        logger.error(f"Error updating charts: {e}")
        empty_fig = go.Figure()
        empty_fig.add_annotation(text=f"Error: {str(e)}")
        return empty_fig, empty_fig

# Callback to update trend chart
@callback(
    Output('welcome-trend-chart', 'figure'),
    [Input('welcome-trend-project-filter', 'value')],
    prevent_initial_call=False
)
def update_trend_chart(project_id):
    """Update trend analysis chart"""
    try:
        proj_id = None if project_id == 'all' else project_id
        trend_data = get_stands_trend_data(proj_id)
        
        if trend_data.empty:
            empty_fig = go.Figure()
            empty_fig.add_annotation(text="No trend data available")
            return empty_fig
        
        fig = go.Figure()
        
        # Add cumulative sales line
        fig.add_trace(go.Scatter(
            x=trend_data['period'],
            y=trend_data['cumulative_sales'],
            name='Cumulative Sales',
            mode='lines+markers',
            yaxis='y',
            marker_color='#0defdc'
        ))
        
        # Add cumulative sqm line on secondary y-axis
        fig.add_trace(go.Scatter(
            x=trend_data['period'],
            y=trend_data['cumulative_sqm'],
            name='Cumulative m²',
            mode='lines+markers',
            yaxis='y2',
            marker_color='#075E54'
        ))
        
        fig.update_layout(
            title="Yearly Sales Trend",
            xaxis_title="Year",
            yaxis_title="Number of Sales",
            yaxis2=dict(
                title="Square Meters (m²)",
                overlaying="y",
                side="right"
            ),
            hovermode='x unified',
            template="plotly_white",
            height=400,
            showlegend=True
        )
        
        return fig
    except Exception as e:
        logger.error(f"Error updating trend chart: {e}")
        empty_fig = go.Figure()
        empty_fig.add_annotation(text=f"Error: {str(e)}")
        return empty_fig

# Callback to generate report
@callback(
    [Output('welcome-report-status', 'children'),
     Output('welcome-report-status', 'color'),
     Output('welcome-report-download', 'children'),
     Output('welcome-report-history', 'options')],
    [Input('welcome-generate-report-btn', 'n_clicks')],
    [State('welcome-report-project', 'value')],
    prevent_initial_call=True
)
def generate_summary_report(n_clicks, project_id):
    """Generate summary report in PDF and store in database"""
    try:
        if not n_clicks:
            return "Click the button to generate a summary report", "info", "", []
        
        # Get data for report
        proj_id = None if project_id == 'all' else project_id
        data = get_stands_by_project(proj_id)
        stats = get_stands_statistics()
        trend_data = get_stands_trend_data(proj_id)
        
        if data.empty:
            return "No data available for report generation", "warning", "", get_reports_history()
        
        # Generate PDF content
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import inch
        import io
        from base64 import b64encode
        
        # Create PDF in memory
        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Company info
        company_info = get_company_info()
        story.append(Paragraph(f"<b>{company_info['company_name']}</b>", styles['Title']))
        story.append(Paragraph("Welcome Summary Report", styles['Heading2']))
        story.append(Paragraph(f"<i>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>", styles['Normal']))
        story.append(Spacer(1, 0.3*inch))
        
        # Summary statistics
        story.append(Paragraph("<b>Overall Statistics</b>", styles['Heading3']))
        summary_data = [
            ["Metric", "Value"],
            ["Total Stands", str(stats['total_stands'])],
            ["Stands Sold", str(stats['stands_sold'])],
            ["Stands Remaining", str(stats['stands_remaining'])],
            ["Total m²", f"{stats['total_sqm']:,.2f}"],
            ["m² Sold", f"{stats['sqm_sold']:,.2f}"],
            ["m² Remaining", f"{stats['sqm_remaining']:,.2f}"],
            ["Total Value", f"{stats['total_value']:,.2f}"],
            ["Value Sold", f"{stats['value_sold']:,.2f}"],
        ]
        summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#052c58')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Project details
        story.append(Paragraph("<b>Project Details</b>", styles['Heading3']))
        project_data = [["Project", "Available", "Reserved", "Available m²", "Reserved m²", "Available Value"]]
        for _, row in data.iterrows():
            project_data.append([
                row['project_name'],
                str(row['available_stands']),
                str(row['reserved_stands']),
                f"{row['available_sqm']:,.2f}",
                f"{row['reserved_sqm']:,.2f}",
                f"{row['available_value']:,.2f}"
            ])
        
        project_table = Table(project_data, colWidths=[1.3*inch, 0.9*inch, 0.9*inch, 1.1*inch, 1.1*inch, 1.1*inch])
        project_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#052c58')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        story.append(project_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Yearly trend summary
        if not trend_data.empty:
            story.append(PageBreak())
            story.append(Paragraph("<b>Yearly Sales Trend Summary</b>", styles['Heading3']))
            trend_summary = [["Year", "Sales", "Square Meters (m²)"]]
            for _, row in trend_data.iterrows():
                trend_summary.append([
                    str(row['period']),
                    str(int(row['cumulative_sales'])),
                    f"{row['cumulative_sqm']:,.2f}"
                ])
            trend_table = Table(trend_summary, colWidths=[1.5*inch, 2*inch, 2*inch])
            trend_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#052c58')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            story.append(trend_table)
        
        # Build PDF
        doc.build(story)
        pdf_buffer.seek(0)
        pdf_bytes = pdf_buffer.getvalue()
        
        # Generate HTML report for preview
        report_html = f"""
        <div class="report-preview">
            <h2>{company_info['company_name']}</h2>
            <h3>Welcome Summary Report</h3>
            <p><i>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i></p>
            
            <h4>Overall Statistics</h4>
            <table class="table table-striped">
                <tr><th>Metric</th><th>Value</th></tr>
                <tr><td>Total Stands</td><td>{stats['total_stands']}</td></tr>
                <tr><td>Stands Sold</td><td>{stats['stands_sold']}</td></tr>
                <tr><td>Stands Remaining</td><td>{stats['stands_remaining']}</td></tr>
                <tr><td>Total m²</td><td>{stats['total_sqm']:,.2f}</td></tr>
                <tr><td>m² Sold</td><td>{stats['sqm_sold']:,.2f}</td></tr>
                <tr><td>m² Remaining</td><td>{stats['sqm_remaining']:,.2f}</td></tr>
            </table>
            
            <h4>Project Details</h4>
            <table class="table table-striped">
                <tr><th>Project</th><th>Available</th><th>Reserved</th><th>Available m²</th><th>Reserved m²</th></tr>
        """
        
        for _, row in data.iterrows():
            report_html += f"""
                <tr>
                    <td>{row['project_name']}</td>
                    <td>{row['available_stands']}</td>
                    <td>{row['reserved_stands']}</td>
                    <td>{row['available_sqm']:,.2f}</td>
                    <td>{row['reserved_sqm']:,.2f}</td>
                </tr>
            """
        
        report_html += "</table></div>"
        
        # Save to database
        report_title = f"Welcome Summary - {project_id or 'All Projects'}"
        report_id = save_report_to_database(
            report_title,
            report_html,
            pdf_bytes,
            project_id,
            stats
        )
        
        if report_id:
            report_status = f"Report generated and saved successfully (ID: {report_id}) at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            return (
                report_status,
                "success",
                dcc.send_bytes(pdf_bytes, "welcome_summary_report.pdf"),
                get_reports_history()
            )
        else:
            # Still generate download even if DB save fails
            report_status = f"Report generated successfully at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} (DB save failed)"
            return (
                report_status,
                "warning",
                dcc.send_bytes(pdf_bytes, "welcome_summary_report.pdf"),
                get_reports_history()
            )
            
    except Exception as e:
        logger.error(f"Error in report generation callback: {e}")
        return f"Error: {str(e)}", "danger", "", get_reports_history()

# Callback to update report history dropdown
@callback(
    Output('welcome-report-history', 'options'),
    [Input('welcome-report-project', 'value')],
    prevent_initial_call=False
)
def update_report_history(project_id):
    """Update report history dropdown"""
    try:
        return get_reports_history()
    except Exception as e:
        logger.error(f"Error updating report history: {e}")
        return []

# Callback to preview report
@callback(
    [Output('welcome-report-preview-modal', 'is_open'),
     Output('welcome-report-preview-content', 'children')],
    [Input('welcome-preview-report-btn', 'n_clicks'),
     Input('welcome-preview-close-btn', 'n_clicks')],
    [State('welcome-report-history', 'value'),
     State('welcome-report-preview-modal', 'is_open')],
    prevent_initial_call=True
)
def preview_report(preview_clicks, close_clicks, report_id, is_open):
    """Preview selected report"""
    try:
        if ctx.triggered_id == 'welcome-preview-close-btn':
            return False, ""
        
        if not report_id:
            return True, html.Alert("Please select a report to preview", color="warning")
        
        # Get report from database (adjust query based on your table structure)
        engine = get_user_db_engine()
        if not engine:
            return True, html.Alert("Database connection error", color="danger")
        
        query = """
        SELECT id, title, report_content, generated_date
        FROM aibesanalytics_reports
        WHERE id = %s
        """
        result = pd.read_sql(query, engine, params=(report_id,))
        engine.dispose()
        
        if result.empty:
            return True, html.Alert("Report not found", color="warning")
        
        row = result.iloc[0]
        report_html = row['report_content']
        
        # Return HTML content
        preview_content = dcc.Markdown(f"""
        # {row['title']}
        *Generated: {row['generated_date']}*
        
        {report_html}
        """)
        
        return True, html.Div([
            html.H5(row['title']),
            html.Small(f"Generated: {row['generated_date']}"),
            html.Hr(),
            dcc.Markdown(report_html, className="report-html")
        ])
        
    except Exception as e:
        logger.error(f"Error previewing report: {e}")
        return True, html.Alert(f"Error: {str(e)}", color="danger")

# Callback to download report from preview
@callback(
    Output('welcome-report-pdf-download', 'children'),
    [Input('welcome-download-report-btn', 'n_clicks')],
    [State('welcome-report-history', 'value')],
    prevent_initial_call=True
)
def download_report_pdf(n_clicks, report_id):
    """Download PDF from report preview"""
    try:
        if not report_id:
            return ""
        
        engine = get_user_db_engine()
        if not engine:
            return ""
        
        query = """
        SELECT id, title, report_pdf
        FROM aibesanalytics_reports
        WHERE id = %s
        """
        result = pd.read_sql(query, engine, params=(report_id,))
        engine.dispose()
        
        if result.empty or result.iloc[0]['report_pdf'] is None:
            return ""
        
        pdf_bytes = result.iloc[0]['report_pdf']
        filename = f"report_{report_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        
        return dcc.send_bytes(pdf_bytes, filename)
        
    except Exception as e:
        logger.error(f"Error downloading report: {e}")
        return ""

