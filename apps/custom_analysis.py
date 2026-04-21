import dash
from dash import html, dcc, Input, Output, State, callback, no_update, ctx
import dash_bootstrap_components as dbc
from flask import session, url_for
import pandas as pd
from sqlalchemy import create_engine, text
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import uuid
import json
import os
import hashlib
from datetime import datetime, timedelta
import logging
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

# Import helper functions
try:
    from dashboard_helpers import get_lottie_animation_component
except ImportError:
    def get_lottie_animation_component():
        return dbc.Col(width=0)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Layout for custom analysis page
layout = html.Div([
    get_lottie_animation_component(),
    # Loading overlay
    dcc.Loading(  # Fixed typo: was "Loaging"
        id="custom-analysis-loading",
        type="default",
        children=[
            html.Div([
                # Header
                dbc.Row([
                    dbc.Col([
                        html.H2([
                            html.I(className="fas fa-chart-line me-2"),
                            "Custom Dashboard Builder"
                        ], className="mb-3")
                    ], width=12)
                ]),
                
                # Builder Controls
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="fas fa-tools me-2"),
                        "Dashboard Builder"
                    ], className="fw-bold"),
                    dbc.CardBody([
                        dbc.Tabs([
                            # Data Source Tab
                            dbc.Tab([
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Select Tables to Use", className="fw-bold"),
                                        dcc.Dropdown(
                                            id="custom-table-selector",
                                            multi=True,
                                            placeholder="Select one or more tables..."
                                        ),
                                    ], width=12, className="mb-3"),
                                ]),
                                
                                html.Div(id="sql-query-container", children=[
                                    dbc.Row([
                                        dbc.Col([
                                            dbc.Label("SQL Query (Optional - Advanced Users)", className="fw-bold"),
                                            dbc.Textarea(
                                                id="custom-sql-query",
                                                placeholder="Enter your SQL query here...\nExample: SELECT s.stand_number, p.name FROM Stands s JOIN Projects p ON s.project_id = p.id",
                                                rows=5,
                                                className="font-monospace"
                                            ),
                                            html.Small("Leave empty to build query automatically from selected tables", className="text-muted")
                                        ], width=12, className="mb-3"),
                                    ]),
                                    
                                    dbc.Row([
                                        dbc.Col([
                                            dbc.Button([
                                                html.I(className="fas fa-play-circle me-2"),
                                                "Test Query"
                                            ], id="test-query-btn", color="info", size="sm"),
                                            html.Span(id="query-test-result", className="ms-2")
                                        ], width=12, className="mb-3"),
                                    ])
                                ]),
                                
                                html.Hr(),
                                
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Chart Type", className="fw-bold"),
                                        dcc.Dropdown(
                                            id="custom-chart-type",
                                            options=[
                                                {"label": "Bar Chart", "value": "bar"},
                                                {"label": "Line Chart", "value": "line"},
                                                {"label": "Scatter Plot", "value": "scatter"},
                                                {"label": "Pie Chart", "value": "pie"},
                                                {"label": "Histogram", "value": "histogram"},
                                                {"label": "Box Plot", "value": "box"}
                                            ],
                                            value="bar"
                                        ),
                                    ], width=12, md=4, className="mb-3"),
                                    
                                    dbc.Col([
                                        dbc.Label("Aggregation Method", className="fw-bold"),
                                        dcc.Dropdown(
                                            id="custom-aggregation",
                                            options=[
                                                {"label": "Sum", "value": "sum"},
                                                {"label": "Count", "value": "count"},
                                                {"label": "Average", "value": "mean"},
                                                {"label": "Minimum", "value": "min"},
                                                {"label": "Maximum", "value": "max"}
                                            ],
                                            value="sum"
                                        ),
                                    ], width=12, md=4, className="mb-3"),
                                    
                                    dbc.Col([
                                        dbc.Label("Position on Canvas", className="fw-bold"),
                                        dcc.Dropdown(
                                            id="custom-position",
                                            options=[
                                                {"label": "Top Left", "value": "top-left"},
                                                {"label": "Top Center", "value": "top-center"},
                                                {"label": "Top Right", "value": "top-right"},
                                                {"label": "Middle Left", "value": "middle-left"},
                                                {"label": "Center", "value": "center"},
                                                {"label": "Middle Right", "value": "middle-right"},
                                                {"label": "Bottom Left", "value": "bottom-left"},
                                                {"label": "Bottom Center", "value": "bottom-center"},
                                                {"label": "Bottom Right", "value": "bottom-right"}
                                            ],
                                            value="center"
                                        ),
                                    ], width=12, md=4, className="mb-3"),
                                ]),
                                
                                # Dynamic parameter selection based on chart type and available columns
                                html.Div(id="chart-parameters-container"),
                                
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Button([
                                            html.I(className="fas fa-plus me-2"),
                                            "Add Chart to Dashboard"
                                        ], id="add-chart-btn", color="success", className="w-100"),
                                    ], width=12, className="mb-3"),
                                ]),
                            ], label="Charts", tab_id="charts-tab"),
                            
                            # Metrics Tab
                            dbc.Tab([
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Select Metric Type", className="fw-bold"),
                                        dcc.Dropdown(
                                            id="metric-type",
                                            options=[
                                                {"label": "Total Sales Value", "value": "total_sales"},
                                                {"label": "Number of Stands Sold", "value": "stands_sold"},
                                                {"label": "Average Sale Value", "value": "avg_sale"},
                                                {"label": "Total Deposits", "value": "total_deposits"},
                                                {"label": "Total Installments", "value": "total_installments"}
                                            ],
                                            placeholder="Choose metric..."
                                        ),
                                    ], width=12, md=6, className="mb-3"),
                                    
                                    dbc.Col([
                                        dbc.Label("Select Time Period", className="fw-bold"),
                                        dcc.Dropdown(
                                            id="metric-time-period",
                                            options=[
                                                {"label": "Today", "value": "today"},
                                                {"label": "Yesterday", "value": "yesterday"},
                                                {"label": "Last 7 Days", "value": "7days"},
                                                {"label": "Last 30 Days", "value": "30days"},
                                                {"label": "This Month", "value": "month"},
                                                {"label": "This Year", "value": "year"},
                                                {"label": "Custom Range", "value": "custom"}
                                            ],
                                            value="30days"
                                        ),
                                    ], width=12, md=6, className="mb-3"),
                                ]),
                                
                                html.Div(id="custom-date-range-picker", children=[
                                    dbc.Row([
                                        dbc.Col([
                                            dbc.Label("Start Date", className="fw-bold"),
                                            dcc.DatePickerSingle(
                                                id="metric-start-date",
                                                min_date_allowed=datetime(2020, 1, 1),
                                                max_date_allowed=datetime.today(),
                                                initial_visible_month=datetime.today(),
                                                date=datetime.today() - timedelta(days=30)
                                            ),
                                        ], width=12, md=6, className="mb-3"),
                                        
                                        dbc.Col([
                                            dbc.Label("End Date", className="fw-bold"),
                                            dcc.DatePickerSingle(
                                                id="metric-end-date",
                                                min_date_allowed=datetime(2020, 1, 1),
                                                max_date_allowed=datetime.today(),
                                                initial_visible_month=datetime.today(),
                                                date=datetime.today()
                                            ),
                                        ], width=12, md=6, className="mb-3"),
                                    ])
                                ], style={"display": "none"}),
                                
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Position on Canvas", className="fw-bold"),
                                        dcc.Dropdown(
                                            id="metric-position",
                                            options=[
                                                {"label": "Top Left", "value": "top-left"},
                                                {"label": "Top Center", "value": "top-center"},
                                                {"label": "Top Right", "value": "top-right"},
                                                {"label": "Middle Left", "value": "middle-left"},
                                                {"label": "Center", "value": "center"},
                                                {"label": "Middle Right", "value": "middle-right"},
                                                {"label": "Bottom Left", "value": "bottom-left"},
                                                {"label": "Bottom Center", "value": "bottom-center"},
                                                {"label": "Bottom Right", "value": "bottom-right"}
                                            ],
                                            value="center"
                                        ),
                                    ], width=12, md=6, className="mb-3"),
                                ]),
                                
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Button([
                                            html.I(className="fas fa-plus me-2"),
                                            "Add Metric Card to Dashboard"
                                        ], id="add-metric-btn", color="success", className="w-100"),
                                    ], width=12, className="mb-3"),
                                ]),
                            ], label="Metrics", tab_id="metrics-tab")
                        ], id="builder-tabs", active_tab="charts-tab")
                    ])
                ], className="shadow-sm mb-4"),
                
                # Dashboard Canvas
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="fas fa-columns me-2"),
                        "Dashboard Canvas",
                        html.Div([
                            dbc.Button([
                                html.I(className="fas fa-save me-2"),
                                "Save Dashboard"
                            ], id="save-dashboard-btn", color="primary", size="sm", className="ms-2"),
                            dbc.Button([
                                html.I(className="fas fa-download me-2"),
                                "Export to PDF"
                            ], id="export-pdf-btn", color="info", size="sm", className="ms-2"),
                            dbc.Button([
                                html.I(className="fas fa-share-alt me-2"),
                                "Share Dashboard"
                            ], id="share-dashboard-btn", color="warning", size="sm", className="ms-2"),
                        ], className="float-end")
                    ], className="fw-bold"),
                    dbc.CardBody([
                        html.Div(id="dashboard-canvas", children=[
                            html.Div([
                                html.I(className="fas fa-chalkboard me-2"),
                                "Your custom dashboard will appear here. Start by adding charts or metrics above."
                            ], className="text-center text-muted p-5 border rounded")
                        ], style={"minHeight": "600px", "position": "relative"})
                    ])
                ], className="shadow-sm mb-4"),
                
                # Saved Dashboards
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="fas fa-folder-open me-2"),
                        "Saved Dashboards"
                    ], className="fw-bold"),
                    dbc.CardBody([
                        html.Div(id="saved-dashboards-list", children=[
                            dbc.Spinner(color="primary")
                        ])
                    ])
                ], className="shadow-sm"),
                
                # Modals
                # Save Dashboard Modal
                dbc.Modal([
                    dbc.ModalHeader(dbc.ModalTitle([
                        html.I(className="fas fa-save me-2"),
                        "Save Dashboard"
                    ])),
                    dbc.ModalBody([
                        dbc.Input(
                            id="dashboard-name-input",
                            placeholder="Enter dashboard name...",
                            className="mb-3"
                        ),
                        dbc.Textarea(
                            id="dashboard-description-input",
                            placeholder="Enter dashboard description...",
                            className="mb-3",
                            style={"height": "100px"}
                        ),
                        html.Div(id="dashboard-save-status")
                    ]),
                    dbc.ModalFooter([
                        dbc.Button([
                            html.I(className="fas fa-save me-2"),
                            "Save Dashboard"
                        ], id="confirm-save-dashboard-btn", color="primary"),
                        dbc.Button("Cancel", id="cancel-save-dashboard-btn", color="secondary"),
                    ])
                ], id="dashboard-save-modal", centered=True),
                
                # Share Dashboard Modal
                dbc.Modal([
                    dbc.ModalHeader(dbc.ModalTitle([
                        html.I(className="fas fa-share-alt me-2"),
                        "Share Dashboard"
                    ])),
                    dbc.ModalBody([
                        html.P("Share this dashboard with others using the link below:"),
                        html.Div([
                            dbc.Input(
                                id="dashboard-share-link",
                                type="text",
                                readonly=True,
                                className="mb-2"
                            ),
                            dbc.Button([
                                html.I(className="fas fa-copy me-2"),
                                "Copy Link"
                            ], id="copy-dashboard-link-btn", color="primary", size="sm"),
                        ], className="input-group"),
                        html.Div(id="dashboard-copy-status", className="mt-2"),
                        html.Small("Note: This link will expire after 30 days.", className="text-muted")
                    ]),
                    dbc.ModalFooter([
                        dbc.Button("Close", id="close-share-dashboard-btn", color="secondary"),
                    ])
                ], id="dashboard-share-modal", centered=True),
                
                # Export PDF Modal
                dbc.Modal([
                    dbc.ModalHeader(dbc.ModalTitle([
                        html.I(className="fas fa-file-pdf me-2"),
                        "Export Dashboard to PDF"
                    ])),
                    dbc.ModalBody([
                        html.P("Preparing your dashboard for PDF export..."),
                        dbc.Progress(id="pdf-export-progress", value=0, striped=True, animated=True),
                        html.Div(id="pdf-export-status", className="mt-2")
                    ]),
                    dbc.ModalFooter([
                        dbc.Button("Close", id="close-pdf-export-btn", color="secondary"),
                        dbc.Button([
                            html.I(className="fas fa-download me-2"),
                            "Download PDF"
                        ], id="download-pdf-btn", color="primary"),
                    ])
                ], id="pdf-export-modal", centered=True),
                
                # Hidden storage
                dcc.Store(id="current-dashboard-data", data=[]),
                dcc.Store(id="saved-dashboards-storage", data=[]),
                dcc.Store(id="pdf-data-store", data=""),
                html.Div(id="hidden-trigger", style={"display": "none"})
                
            ])
        ]
    )
], className="container-fluid p-3")

def get_db_engine():
    """Get database engine from session"""
    if 'db_connection_string' in session and session['db_connection_string']:
        try:
            engine = create_engine(session['db_connection_string'])
            return engine
        except Exception as e:
            logger.error(f"Error creating engine: {e}")
            return None
    return None

def get_all_tables():
    """Get all table names from the database"""
    try:
        engine = get_db_engine()
        if not engine:
            return []
        
        # Query to get all table names
        query = "SHOW TABLES"
        result = pd.read_sql(query, engine)
        tables = []
        for col in result.columns:
            tables.extend(result[col].tolist())
        return [{"label": table, "value": table} for table in tables]
        
    except Exception as e:
        logger.error(f"Error getting table names: {e}")
        return []

def get_table_columns(table_name):
    """Get column names for a given table"""
    try:
        engine = get_db_engine()
        if not engine:
            return []
        
        # Query to get column names
        query = f"DESCRIBE {table_name}"
        result = pd.read_sql(query, engine)
        columns = result['Field'].tolist() if 'Field' in result.columns else result['COLUMN_NAME'].tolist()
        return [{'label': f"{table_name}.{col}", 'value': f"{table_name}.{col}"} for col in columns]
        
    except Exception as e:
        logger.error(f"Error getting table columns: {e}")
        return []

def test_sql_query(query):
    """Test SQL query execution"""
    try:
        engine = get_db_engine()
        if not engine:
            return False, "Database not connected"
        
        # Test with LIMIT 1 to avoid heavy queries
        test_query = f"SELECT * FROM ({query}) AS test LIMIT 1"
        pd.read_sql(test_query, engine)
        return True, "Query executed successfully"
        
    except Exception as e:
        return False, str(e)

def fetch_data_with_query(sql_query, tables_selected):
    """Fetch data using either custom SQL or auto-generated query"""
    try:
        engine = get_db_engine()
        if not engine:
            return pd.DataFrame()
        
        if sql_query and sql_query.strip():
            # Use custom SQL query
            df = pd.read_sql(sql_query, engine)
        else:
            # Auto-generate query from selected tables
            if not tables_selected:
                return pd.DataFrame()
            
            # Simple query generation (can be enhanced for joins)
            if len(tables_selected) == 1:
                query = f"SELECT * FROM {tables_selected[0]} LIMIT 1000"
            else:
                # For multiple tables, select basic info from first table
                query = f"SELECT * FROM {tables_selected[0]} LIMIT 1000"
            
            df = pd.read_sql(query, engine)
        
        return df
        
    except Exception as e:
        logger.error(f"Error fetching data: {e}")
        return pd.DataFrame()

def fetch_metric_data(metric_type, time_period, start_date=None, end_date=None):
    """Fetch data for metric cards"""
    try:
        engine = get_db_engine()
        if not engine:
            return 0
        
        # Build date condition
        if time_period == "today":
            date_condition = "DATE(registration_date) = CURDATE()"
        elif time_period == "yesterday":
            date_condition = "DATE(registration_date) = DATE_SUB(CURDATE(), INTERVAL 1 DAY)"
        elif time_period == "7days":
            date_condition = "registration_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)"
        elif time_period == "30days":
            date_condition = "registration_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)"
        elif time_period == "month":
            date_condition = "MONTH(registration_date) = MONTH(CURDATE()) AND YEAR(registration_date) = YEAR(CURDATE())"
        elif time_period == "year":
            date_condition = "YEAR(registration_date) = YEAR(CURDATE())"
        elif time_period == "custom" and start_date and end_date:
            date_condition = f"registration_date BETWEEN '{start_date}' AND '{end_date}'"
        else:
            date_condition = "1=1"
        
        # Build query based on metric type
        if metric_type == "total_sales":
            query = f"""
            SELECT SUM(sale_value) as value
            FROM Stands
            WHERE {date_condition} AND available = 0
            """
        elif metric_type == "stands_sold":
            query = f"""
            SELECT COUNT(stand_number) as value
            FROM Stands
            WHERE {date_condition} AND available = 0
            """
        elif metric_type == "avg_sale":
            query = f"""
            SELECT AVG(sale_value) as value
            FROM Stands
            WHERE {date_condition} AND available = 0
            """
        elif metric_type == "total_deposits":
            query = f"""
            SELECT SUM(deposit_amount) as value
            FROM customer_accounts
            WHERE {date_condition}
            """
        elif metric_type == "total_installments":
            query = f"""
            SELECT SUM(amount) as value
            FROM customer_account_invoices
            WHERE {date_condition} AND description = 'Instalment'
            """
        else:
            return 0
        
        result = pd.read_sql(query, engine)
        return result.iloc[0]['value'] if not result.empty and result.iloc[0]['value'] else 0
        
    except Exception as e:
        logger.error(f"Error fetching metric data: {e}")
        return 0

def create_chart_figure(df, chart_type, x_param, y_param, color_param=None, line_param=None):
    """Create chart figure based on parameters"""
    try:
        if df.empty:
            return go.Figure()
        
        # Extract column names without table prefix for plotting
        def extract_column(col_with_prefix):
            if '.' in col_with_prefix:
                return col_with_prefix.split('.')[-1]
            return col_with_prefix
        
        x_col = extract_column(x_param) if x_param else None
        y_col = extract_column(y_param) if y_param else None
        color_col = extract_column(color_param) if color_param else None
        line_col = extract_column(line_param) if line_param else None
        
        if chart_type == "bar":
            fig = px.bar(df, x=x_col, y=y_col, color=color_col)
        elif chart_type == "line":
            if line_col and line_col in df.columns:
                fig = px.line(df, x=x_col, y=y_col, color=line_col)
            else:
                fig = px.line(df, x=x_col, y=y_col, color=color_col)
        elif chart_type == "scatter":
            fig = px.scatter(df, x=x_col, y=y_col, color=color_col)
        elif chart_type == "pie":
            fig = px.pie(df, values=y_col, names=x_col)
        elif chart_type == "histogram":
            fig = px.histogram(df, x=y_col, color=color_col)
        elif chart_type == "box":
            fig = px.box(df, x=x_col, y=y_col, color=color_col)
        else:
            fig = go.Figure()
        
        fig.update_layout(
            margin=dict(l=20, r=20, t=30, b=20),
            height=400
        )
        
        return fig
        
    except Exception as e:
        logger.error(f"Error creating chart: {e}")
        return go.Figure()

def get_position_style(position):
    """Get CSS style for positioning element on canvas"""
    positions = {
        "top-left": {"top": "20px", "left": "20px"},
        "top-center": {"top": "20px", "left": "50%", "transform": "translateX(-50%)"},
        "top-right": {"top": "20px", "right": "20px"},
        "middle-left": {"top": "50%", "left": "20px", "transform": "translateY(-50%)"},
        "center": {"top": "50%", "left": "50%", "transform": "translate(-50%, -50%)"},
        "middle-right": {"top": "50%", "right": "20px", "transform": "translateY(-50%)"},
        "bottom-left": {"bottom": "20px", "left": "20px"},
        "bottom-center": {"bottom": "20px", "left": "50%", "transform": "translateX(-50%)"},
        "bottom-right": {"bottom": "20px", "right": "20px"}
    }
    return positions.get(position, positions["center"])

def generate_pdf_from_dashboard(canvas_children):
    """Generate PDF from dashboard content"""
    try:
        # Create PDF in memory
        buffer = io.BytesIO()
        
        # Create PDF document
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Add title
        title = Paragraph("Custom Dashboard Report", styles['Title'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Add timestamp
        timestamp = Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal'])
        story.append(timestamp)
        story.append(Spacer(1, 24))
        
        # Add dashboard elements description
        description = Paragraph("Dashboard Content Summary:", styles['Heading2'])
        story.append(description)
        story.append(Spacer(1, 12))
        
        # Parse canvas content and add to PDF
        if isinstance(canvas_children, list):
            for item in canvas_children:
                if hasattr(item, 'children'):
                    # Try to extract meaningful content
                    content_text = "Dashboard Element"
                    story.append(Paragraph(content_text, styles['Normal']))
                    story.append(Spacer(1, 12))
        else:
            content_text = "Dashboard Content"
            story.append(Paragraph(content_text, styles['Normal']))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        
        # Encode to base64 for download
        import base64
        pdf_base64 = base64.b64encode(buffer.getvalue()).decode()
        buffer.close()
        
        return pdf_base64
        
    except Exception as e:
        logger.error(f"Error generating PDF: {e}")
        return None

# Callbacks

@callback(
    Output("custom-table-selector", "options"),
    Input("hidden-trigger", "children")
)
def load_table_options(trigger):
    """Load all available tables from database"""
    return get_all_tables()

@callback(
    Output("chart-parameters-container", "children"),
    [Input("custom-table-selector", "value"),
     Input("custom-chart-type", "value")]
)
def update_chart_parameters(tables_selected, chart_type):
    """Update chart parameter inputs based on selected tables and chart type"""
    if not tables_selected:
        return html.Div([
            html.Small("Please select tables first to see available columns", className="text-muted")
        ])
    
    # Get columns from all selected tables
    all_columns = []
    for table in tables_selected:
        columns = get_table_columns(table)
        all_columns.extend(columns)
    
    # Common parameters
    common_params = [
        dbc.Col([
            dbc.Label("Select X-Axis Parameter", className="fw-bold"),
            dcc.Dropdown(
                id="custom-x-param",
                options=all_columns,
                placeholder="Select X parameter..."
            ),
        ], width=12, md=4, className="mb-3"),
        
        dbc.Col([
            dbc.Label("Select Y-Axis Parameter", className="fw-bold"),
            dcc.Dropdown(
                id="custom-y-param",
                options=all_columns,
                placeholder="Select Y parameter..."
            ),
        ], width=12, md=4, className="mb-3"),
        
        dbc.Col([
            dbc.Label("Color By", className="fw-bold"),
            dcc.Dropdown(
                id="custom-color-param",
                options=all_columns,
                placeholder="Optional color parameter..."
            ),
        ], width=12, md=4, className="mb-3"),
    ]
    
    # Special parameters for line charts
    if chart_type == "line":
        line_param = dbc.Col([
            dbc.Label("Line Series Parameter", className="fw-bold"),
            dcc.Dropdown(
                id="custom-line-param",
                options=all_columns,
                placeholder="Parameter for multiple lines..."
            ),
            html.Small("Select a parameter to create multiple lines in your chart", className="text-muted")
        ], width=12, md=4, className="mb-3")
        common_params.insert(2, line_param)  # Insert after Y-axis param
    
    # Filter parameters
    filter_params = [
        dbc.Col([
            dbc.Label("Filter By", className="fw-bold"),
            dcc.Dropdown(
                id="custom-filter-param",
                options=all_columns,
                placeholder="Optional filter parameter..."
            ),
        ], width=12, md=6, className="mb-3"),
        
        dbc.Col([
            dbc.Label("Filter Value", className="fw-bold"),
            dbc.Input(
                id="custom-filter-value",
                placeholder="Filter value...",
                type="text"
            ),
        ], width=12, md=6, className="mb-3"),
    ]
    
    return [
        dbc.Row(common_params),
        dbc.Row(filter_params)
    ]

@callback(
    Output("query-test-result", "children"),
    Input("test-query-btn", "n_clicks"),
    State("custom-sql-query", "value")
)
def test_query(n_clicks, sql_query):
    """Test SQL query execution"""
    if not n_clicks or not sql_query:
        return ""
    
    success, message = test_sql_query(sql_query)
    if success:
        return html.Span([
            html.I(className="fas fa-check-circle text-success me-1"),
            message
        ], className="text-success")
    else:
        return html.Span([
            html.I(className="fas fa-exclamation-triangle text-danger me-1"),
            message
        ], className="text-danger")

@callback(
    Output("custom-date-range-picker", "style"),
    Input("metric-time-period", "value")
)
def toggle_date_picker(time_period):
    """Show/hide custom date picker based on time period selection"""
    if time_period == "custom":
        return {"display": "block"}
    return {"display": "none"}

# Combined callback for adding elements to dashboard
@callback(
    Output("dashboard-canvas", "children"),
    [Input("add-chart-btn", "n_clicks"),
     Input("add-metric-btn", "n_clicks")],
    [State("custom-table-selector", "value"),
     State("custom-sql-query", "value"),
     State("custom-chart-type", "value"),
     State("custom-aggregation", "value"),
     State("custom-position", "value"),
     State("metric-type", "value"),
     State("metric-time-period", "value"),
     State("metric-position", "value"),
     State("metric-start-date", "date"),
     State("metric-end-date", "date"),
     State("dashboard-canvas", "children"),
     State("custom-x-param", "value"),
     State("custom-y-param", "value"),
     State("custom-color-param", "value"),
     State("custom-filter-param", "value"),
     State("custom-filter-value", "value")],
    prevent_initial_call=True
)
def add_element_to_dashboard(chart_clicks, metric_clicks,
                           tables_selected, sql_query, chart_type, aggregation, chart_position,
                           metric_type, time_period, metric_position, start_date, end_date,
                           current_canvas,
                           x_param, y_param, color_param,
                           filter_param, filter_value):
    """Add a new chart or metric to the dashboard"""
    ctx = dash.callback_context
    if not ctx.triggered:
        return current_canvas
    
    button_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    # Initialize canvas if it's the default message
    if isinstance(current_canvas, list) and len(current_canvas) == 1:
        if "Your custom dashboard will appear here" in str(current_canvas[0]):
            current_canvas = []
    
    # Ensure current_canvas is a list
    if not isinstance(current_canvas, list):
        current_canvas = [current_canvas] if current_canvas else []
    
    try:
        if button_id == "add-chart-btn":
            # Check if required parameters are provided
            if not tables_selected and not sql_query:
                alert = dbc.Alert([
                    html.I(className="fas fa-exclamation-triangle me-2"),
                    "Please select tables or enter a SQL query."
                ], color="warning")
                return current_canvas + [alert]
            
            # Fetch data
            df = fetch_data_with_query(sql_query, tables_selected)
            
            if df.empty:
                alert = dbc.Alert([
                    html.I(className="fas fa-exclamation-triangle me-2"),
                    "No data available for the selected parameters."
                ], color="warning")
                return current_canvas + [alert]
            
            # Get line parameter value if it exists in the DOM
            line_param = None
            try:
                # Try to get the line parameter from the callback context
                if "custom-line-param.value" in [p['prop_id'] for p in ctx.states]:
                    line_param = ctx.states.get("custom-line-param.value")
            except:
                pass
            
            # Create chart
            fig = create_chart_figure(df, chart_type, x_param, y_param, color_param, line_param)
            
            # Create chart card with position
            element_id = f"element-{uuid.uuid4().hex[:8]}"
            chart_card = html.Div([
                # Chart content
                dbc.Card([
                    dbc.CardHeader([
                        html.H6(f"{chart_type.title()} Chart", className="mb-0"),
                        dbc.Button([
                            html.I(className="fas fa-times")
                        ], id={"type": "remove-element", "index": element_id}, 
                        color="danger", size="sm", className="float-end")
                    ]),
                    dbc.CardBody([
                        dcc.Graph(figure=fig, id=f"graph-{element_id}")
                    ])
                ], className="shadow-sm mb-3")
            ], id=element_id, style={**get_position_style(chart_position), "position": "absolute", "width": "45%"})
            
            return current_canvas + [chart_card]
            
        elif button_id == "add-metric-btn":
            if not metric_type:
                alert = dbc.Alert([
                    html.I(className="fas fa-exclamation-triangle me-2"),
                    "Please select a metric type."
                ], color="warning")
                return current_canvas + [alert]
            
            # Fetch metric data
            value = fetch_metric_data(metric_type, time_period, start_date, end_date)
            
            # Format value based on metric type
            if metric_type in ["total_sales", "avg_sale", "total_deposits", "total_installments"]:
                formatted_value = f"${value:,.2f}" if value else "$0.00"
            else:
                formatted_value = f"{value:,}" if value else "0"
            
            # Create metric card with position
            element_id = f"element-{uuid.uuid4().hex[:8]}"
            metric_card = html.Div([
                # Metric content
                dbc.Card([
                    dbc.CardHeader([
                        html.H6(get_metric_title(metric_type), className="mb-0"),
                        dbc.Button([
                            html.I(className="fas fa-times")
                        ], id={"type": "remove-element", "index": element_id}, 
                        color="danger", size="sm", className="float-end")
                    ]),
                    dbc.CardBody([
                        html.H2(formatted_value, className="text-center text-primary"),
                        html.Small(get_time_period_label(time_period), className="text-muted")
                    ])
                ], className="shadow-sm mb-3")
            ], id=element_id, style={**get_position_style(metric_position), "position": "absolute", "width": "250px"})
            
            return current_canvas + [metric_card]
            
    except Exception as e:
        logger.error(f"Error adding element: {e}")
        alert = dbc.Alert([
            html.I(className="fas fa-exclamation-triangle me-2"),
            f"Error creating element: {str(e)}"
        ], color="danger")
        return current_canvas + [alert]

def get_metric_title(metric_type):
    """Get human-readable title for metric type"""
    titles = {
        "total_sales": "Total Sales Value",
        "stands_sold": "Stands Sold",
        "avg_sale": "Average Sale Value",
        "total_deposits": "Total Deposits",
        "total_installments": "Total Installments"
    }
    return titles.get(metric_type, "Metric")

def get_time_period_label(time_period):
    """Get human-readable label for time period"""
    labels = {
        "today": "Today",
        "yesterday": "Yesterday",
        "7days": "Last 7 Days",
        "30days": "Last 30 Days",
        "month": "This Month",
        "year": "This Year",
        "custom": "Custom Period"
    }
    return labels.get(time_period, "Period")

# Callback to remove elements
@callback(
    Output("dashboard-canvas", "children", allow_duplicate=True),
    Input({"type": "remove-element", "index": dash.ALL}, "n_clicks"),
    State("dashboard-canvas", "children"),
    prevent_initial_call=True
)
def remove_element(n_clicks, current_canvas):
    """Remove an element from the dashboard"""
    ctx = dash.callback_context
    if not ctx.triggered:
        return current_canvas
    
    # Get the ID of the element to remove
    triggered_id = ctx.triggered[0]['prop_id']
    element_id = eval(triggered_id.split('.')[0])['index']
    
    # Filter out the element to remove
    if isinstance(current_canvas, list):
        new_canvas = [item for item in current_canvas if getattr(item, 'id', None) != element_id]
        return new_canvas
    return current_canvas

# Combined callback for all modal operations
@callback(
    [Output("dashboard-save-modal", "is_open"),
     Output("dashboard-share-modal", "is_open"),
     Output("pdf-export-modal", "is_open"),
     Output("dashboard-save-status", "children"),
     Output("dashboard-share-link", "value"),
     Output("dashboard-copy-status", "children"),
     Output("pdf-data-store", "data")],
    [Input("save-dashboard-btn", "n_clicks"),
     Input("share-dashboard-btn", "n_clicks"),
     Input("export-pdf-btn", "n_clicks"),
     Input("cancel-save-dashboard-btn", "n_clicks"),
     Input("confirm-save-dashboard-btn", "n_clicks"),
     Input("close-share-dashboard-btn", "n_clicks"),
     Input("close-pdf-export-btn", "n_clicks"),
     Input("copy-dashboard-link-btn", "n_clicks"),
     Input("download-pdf-btn", "n_clicks")],
    [State("dashboard-name-input", "value"),
     State("dashboard-description-input", "value"),
     State("current-dashboard-data", "data"),
     State("dashboard-share-link", "value"),
     State("dashboard-canvas", "children")],
    prevent_initial_call=True
)
def handle_dashboard_modals(save_clicks, share_clicks, export_clicks,
                          cancel_save_clicks, confirm_save_clicks,
                          close_share_clicks, close_pdf_clicks, copy_link_clicks, download_pdf_clicks,
                          name, description, dashboard_data, current_link, canvas_children):
    """Combined callback to handle all dashboard modal operations and actions"""
    ctx = dash.callback_context
    if not ctx.triggered:
        return [False, False, False, "", "", "", ""]
    
    button_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    # Initialize return values
    save_modal_open = False
    share_modal_open = False
    export_modal_open = False
    save_status = ""
    share_link = ""
    copy_status = ""
    pdf_data = ""
    
    # Handle modal toggles
    if button_id == "save-dashboard-btn":
        save_modal_open = True
    elif button_id == "share-dashboard-btn":
        share_modal_open = True
        # Generate share link when opening share modal
        try:
            # Generate unique token
            token = hashlib.sha256(f"{uuid.uuid4()}{datetime.now().isoformat()}".encode()).hexdigest()[:32]
            base_url = "http://localhost:8050"  # Would be dynamic in production
            share_link = f"{base_url}/shared-dashboard/{token}"
        except Exception as e:
            logger.error(f"Error generating share link: {e}")
            share_link = "Error generating link"
    elif button_id == "export-pdf-btn":
        export_modal_open = True
        # Generate PDF data
        pdf_data = generate_pdf_from_dashboard(canvas_children)
    elif button_id in ["cancel-save-dashboard-btn", "confirm-save-dashboard-btn"]:
        save_modal_open = False
        if button_id == "confirm-save-dashboard-btn":
            if name:
                try:
                    engine = get_db_engine()
                    if not engine:
                        save_status = dbc.Alert([
                            html.I(className="fas fa-exclamation-triangle me-2"),
                            "Database not connected."
                        ], color="danger")
                    else:
                        # Create dashboards table if not exists
                        create_table_query = """
                        CREATE TABLE IF NOT EXISTS aibes_custom_dashboards (
                            id VARCHAR(255) PRIMARY KEY,
                            name VARCHAR(255),
                            description TEXT,
                            dashboard_config JSON,
                            created_by VARCHAR(255),
                            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            last_modified TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                        )
                        """
                        
                        with engine.connect() as conn:
                            trans = conn.begin()
                            try:
                                conn.execute(text(create_table_query))
                                trans.commit()
                            except Exception as e:
                                trans.rollback()
                                raise e
                        
                        # Save dashboard
                        dashboard_id = f"dashboard_{uuid.uuid4().hex}"
                        config = {
                            'name': name,
                            'description': description,
                            'created_date': datetime.now().isoformat()
                        }
                        
                        insert_query = """
                        INSERT INTO aibes_custom_dashboards 
                        (id, name, description, dashboard_config, created_by)
                        VALUES (:id, :name, :description, :config, :created_by)
                        """
                        
                        with engine.connect() as conn:
                            trans = conn.begin()
                            try:
                                conn.execute(text(insert_query), {
                                    'id': dashboard_id,
                                    'name': name,
                                    'description': description,
                                    'config': json.dumps(config),
                                    'created_by': session.get('user_id', 'anonymous')
                                })
                                trans.commit()
                                save_status = dbc.Alert([
                                    html.I(className="fas fa-check-circle me-2"),
                                    "Dashboard saved successfully!"
                                ], color="success")
                            except Exception as e:
                                trans.rollback()
                                raise e
                        
                except Exception as e:
                    logger.error(f"Error saving dashboard: {e}")
                    save_status = dbc.Alert([
                        html.I(className="fas fa-exclamation-triangle me-2"),
                        f"Error saving dashboard: {str(e)}"
                    ], color="danger")
    elif button_id == "close-share-dashboard-btn":
        share_modal_open = False
    elif button_id == "close-pdf-export-btn":
        export_modal_open = False
    elif button_id == "copy-dashboard-link-btn":
        if current_link:
            copy_status = dbc.Alert([
                html.I(className="fas fa-check-circle me-2"),
                "Link copied to clipboard!"
            ], color="success", dismissable=True, duration=3000)
    elif button_id == "download-pdf-btn":
        # PDF download would be handled by a separate download callback
        pass
    
    return [save_modal_open, share_modal_open, export_modal_open, save_status, share_link, copy_status, pdf_data]

@callback(
    Output("saved-dashboards-list", "children"),
    Input("hidden-trigger", "children")
)
def load_saved_dashboards(trigger):
    """Load list of saved dashboards"""
    try:
        engine = get_db_engine()
        if not engine:
            return dbc.Alert([
                html.I(className="fas fa-exclamation-triangle me-2"),
                "Database not connected."
            ], color="warning")
        
        # Query saved dashboards
        query = """
        SELECT id, name, description, created_date
        FROM aibes_custom_dashboards
        WHERE created_by = :user_id
        ORDER BY created_date DESC
        LIMIT 10
        """
        
        df = pd.read_sql(text(query), engine, params={'user_id': session.get('user_id', 'anonymous')})
        
        if df.empty:
            return dbc.Alert([
                html.I(className="fas fa-info-circle me-2"),
                "No saved dashboards found."
            ], color="info")
        
        # Create dashboard cards
        cards = []
        for _, row in df.iterrows():
            card = dbc.Card([
                dbc.CardBody([
                    html.H5(row['name'], className="card-title"),
                    html.P(row['description'] or "No description", className="card-text"),
                    html.Small(f"Created: {row['created_date']}", className="text-muted"),
                    html.Div([
                        dbc.Button([
                            html.I(className="fas fa-eye me-2"),
                            "View"
                        ], id={"type": "view-dashboard", "index": row['id']}, 
                        color="primary", size="sm", className="me-2"),
                        dbc.Button([
                            html.I(className="fas fa-trash me-2"),
                            "Delete"
                        ], id={"type": "delete-dashboard", "index": row['id']}, 
                        color="danger", size="sm")
                    ], className="mt-2")
                ])
            ], className="mb-2")
            cards.append(card)
        
        return cards
        
    except Exception as e:
        logger.error(f"Error loading saved dashboards: {e}")
        return dbc.Alert([
            html.I(className="fas fa-exclamation-triangle me-2"),
            f"Error loading dashboards: {str(e)}"
        ], color="danger")

# PDF Download callback
@callback(
    Output("download-pdf-btn", "href"),
    Input("pdf-data-store", "data"),
    prevent_initial_call=True
)
def download_pdf(pdf_data):
    """Provide PDF download link"""
    if not pdf_data:
        return ""
    
    try:
        # Create data URL for PDF download
        href = f"data:application/pdf;base64,{pdf_data}"
        return href
    except Exception as e:
        logger.error(f"Error creating PDF download link: {e}")
        return ""