import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, callback, ctx, State, dash_table
from flask import session
from sqlalchemy import create_engine
import pandas as pd
import plotly.graph_objs as go
import datetime
import calendar
import dash

# Import helper functions
try:
    from dashboard_helpers import get_lottie_animation_component
except ImportError:
    def get_lottie_animation_component():
        return dbc.Col(width=0)

# Function to get user-specific database engine
def get_user_db_engine():
    if 'db_connection_string' in session and session['db_connection_string']:
        try:
            engine = create_engine(session['db_connection_string'])
            return engine
        except Exception as e:
            print(f"Database connection error: {e}")
            return None
    return None

layout = html.Div([ 
    get_lottie_animation_component(),
    dbc.Container([
        # Filter Section 
        dbc.Row([
            dbc.Col([
                html.Div([
                    dbc.Button([
                        html.I(className="fas fa-filter me-1"),
                        "Show Filters"
                    ], id="sales-filter-toggle-btn", color="primary", size="sm", className="btn-sm"),
                ], className="d-flex align-items-center justify-content-end mb-3")
            ], width=12)
        ]),
        
        dbc.Collapse([
            dbc.Card([
                dbc.CardBody([
                    dbc.Row([
                        # Year Filter
                        dbc.Col([
                            html.Div([
                                html.Small([
                                    html.I(className="fas fa-calendar-alt me-1"),
                                    "Select Year"
                                ], className="text-muted mb-1 d-block fw-bold"),
                                dcc.Dropdown(
                                    id="sales-year-dropdown",
                                    options=[
                                        {'label': str(year), 'value': year} 
                                        for year in range(datetime.datetime.now().year, datetime.datetime.now().year - 5, -1)
                                    ],
                                    value=datetime.datetime.now().year,
                                    clearable=False,
                                    className="modern-dropdown",
                                )
                            ], style={"display": "inline-block", "width": "150px"})
                        ], width=12, md=3, className="mb-3 mb-md-0"),
                        
                        # Month Filter
                        dbc.Col([
                            html.Div([
                                html.Small([
                                    html.I(className="fas fa-calendar me-1"),
                                    "Select Month"
                                ], className="text-muted mb-1 d-block fw-bold"),
                                dcc.Dropdown(
                                    id="sales-month-dropdown",
                                    options=[
                                        {'label': 'All Months', 'value': 0},
                                        {'label': 'January', 'value': 1},
                                        {'label': 'February', 'value': 2},
                                        {'label': 'March', 'value': 3},
                                        {'label': 'April', 'value': 4},
                                        {'label': 'May', 'value': 5},
                                        {'label': 'June', 'value': 6},
                                        {'label': 'July', 'value': 7},
                                        {'label': 'August', 'value': 8},
                                        {'label': 'September', 'value': 9},
                                        {'label': 'October', 'value': 10},
                                        {'label': 'November', 'value': 11},
                                        {'label': 'December', 'value': 12}
                                    ],
                                    value=0,
                                    clearable=False,
                                    className="modern-dropdown",
                                )
                            ])
                        ], width=12, md=3, className="mb-3 mb-md-0"),
                        
                        # Week Filter - Updated to match settings.py format
                        dbc.Col([
                            html.Div([
                                html.Small([
                                    html.I(className="fas fa-calendar-week me-1"),
                                    "Select Week"
                                ], className="text-muted mb-1 d-block fw-bold"),
                                dcc.Dropdown(
                                    id="sales-week-dropdown",
                                    options=[],
                                    placeholder="Select week",
                                    className="modern-dropdown"
                                )
                            ])
                        ], width=12, md=3, className="mb-3 mb-md-0"),
                        
                        # Refresh Button
                        dbc.Col([
                            html.Div([
                                dbc.Button([
                                    html.I(className="fas fa-sync me-2"),
                                    "Refresh Analysis"
                                ], id="refresh-sales-button", color="primary", className="w-100")
                            ], className="d-flex align-items-end")
                        ], width=12, md=3)
                    ], className="g-3 align-items-end")
                ], style={"minHeight": "300px", "paddingBottom": "20px"})
            ], className="shadow-sm mb-4")
        ], id="sales-filter-collapse", is_open=False),
        
        # Metric Cards
        dbc.Row([
            dbc.Col([
                    html.Div([
                        dbc.Card(
                            dbc.CardBody([
                                dbc.Row([
                                    dbc.Col([
                                        html.Div("Total Sales", className="text-muted text-uppercase fw-bold mb-1", style={"fontSize": "0.7rem", "letterSpacing": "0.05rem"}),
                                        html.H3(id="total-sales", children="0", className="fw-bold text-dark mb-0", style={"fontSize": "1.4rem"}),
                                        html.Div([
                                            html.Small("Combined sales value",className="text-muted me-2"),        
                                        ], className="d-flex align-items-center mt-2")
                                    ]),
                                    dbc.Col([
                                        html.Div([
                                            dbc.Button(html.I(className="fas fa-info-circle"), id= "total-sales-info", color="link", size="sm", className="p-0 mt-1"),
                                        ], className="d-flex justify-content-center")

                                    ], width="auto")
                                ], align="center", className="no-gutters")
                            ]),
                            className="border shadow-lg h-100 py-2 bg-white",
                            style={"borderRadius": "0px"}
                        )
                    ], )
                ], width=12, md=6, lg=3, className="mb-4"),

            dbc.Col([
                    html.Div([
                        dbc.Card(
                            dbc.CardBody([
                                dbc.Row([
                                    dbc.Col([
                                        html.Div("Total Stands Sold", className="text-muted text-uppercase fw-bold mb-1", style={"fontSize": "0.7rem", "letterSpacing": "0.05rem"}),
                                        html.H3(id="total-stands-sold", children="0", className="fw-bold text-dark mb-0"),
                                        html.Div([
                                            html.Small("Number of stands sold",className="text-muted me-2"),        
                                        ], className="d-flex align-items-center mt-2")
                                    ]),
                                    dbc.Col([
                                        html.Div([
                                            dbc.Button(html.I(className="fas fa-info-circle"), id= "total-stands-info", color="link", size="sm", className="p-0 mt-1"),
                                        ], className="d-flex justify-content-center")

                                    ], width="auto")
                                ], align="center", className="no-gutters")
                            ]),
                            className="border shadow-lg h-100 py-2 bg-white",
                            style={"borderRadius": "0px"}
                        )
                    ], )
                ], width=12, md=6, lg=3, className="mb-4"),

            dbc.Col([
                    html.Div([
                        dbc.Card(
                            dbc.CardBody([
                                dbc.Row([
                                    dbc.Col([
                                        html.Div("Average Sale Value", className="text-muted text-uppercase fw-bold mb-1", style={"fontSize": "0.7rem", "letterSpacing": "0.05rem"}),
                                        html.H3(id="average-sale-value", children="0", className="fw-bold text-dark mb-0"),
                                        html.Div([
                                            html.Small("Per stand average",className="text-muted me-2"),        
                                        ], className="d-flex align-items-center mt-2")
                                    ]),
                                    dbc.Col([
                                        html.Div([
                                            dbc.Button(html.I(className="fas fa-info-circle"), id= "average-sale-info", color="link", size="sm", className="p-0 mt-1"),
                                        ], className="d-flex justify-content-center")

                                    ], width="auto")
                                ], align="center", className="no-gutters")
                            ]),
                            className="border shadow-lg h-100 py-2 bg-white",
                            style={"borderRadius": "0px"}
                        )
                    ], )
                ], width=12, md=6, lg=3, className="mb-4"),

            dbc.Col([
                    html.Div([
                        dbc.Card(
                            dbc.CardBody([
                                dbc.Row([
                                    dbc.Col([
                                        html.Div("Top Agent", className="text-muted text-uppercase fw-bold mb-1", style={"fontSize": "0.7rem", "letterSpacing": "0.05rem"}),
                                        html.H3(id="top-agent", children="0", className="fw-bold text-dark mb-0", style={"fontSize": "1.0rem"}),
                                        html.Div([
                                            html.Small("Highest performing agent",className="text-muted me-2"),        
                                        ], className="d-flex align-items-center mt-2")
                                    ]),
                                    dbc.Col([
                                        html.Div([
                                            dbc.Button(html.I(className="fas fa-info-circle"), id= "top-agent-info", color="link", size="sm", className="p-0 mt-1"),
                                        ], className="d-flex justify-content-center")

                                    ], width="auto")
                                ], align="center", className="no-gutters")
                            ]),
                            className="border shadow-lg h-100 py-2 bg-white",
                            style={"borderRadius": "0px"}
                        )
                    ], )
                ], width=12, md=6, lg=3, className="mb-4"),
        ], className="mb-4"),
        
        # Charts Row
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        dcc.Graph(id="project-sales-chart", style={"height": "400px"})
                    ])
                ], className="shadow-sm h-100 border", style={"borderRadius": "0px", "backgroundColor": "white", "overflow": "hidden"})
            ], width=12, lg=6),
            
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        dcc.Graph(id="agent-sales-chart", style={"height": "400px"})
                    ])
                ], className="shadow-sm h-100 border", style={"borderRadius": "0px", "backgroundColor": "white", "overflow": "hidden"})
            ], width=12, lg=6)
        ]),
        
        # Sales Targets vs Achieved Chart
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        dcc.Graph(id="targets-vs-achieved-chart", style={"height": "500px"})
                    ])
                ], className="shadow-sm h-100 border", style={"borderRadius": "0px", "backgroundColor": "white", "overflow": "hidden"})
            ], width=12)
        ])
    ], className="mt-4", fluid=True, style={"paddingTop": "20px"}),
    
    # Modals for detailed analysis
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Total Sales Analysis")),
        dbc.ModalBody(id="total-sales-modal-body"),
        dbc.ModalFooter(
            dbc.Button("Close", id="close-total-sales-modal", className="ml-auto")
        ),
    ], id="total-sales-modal", size="lg"),
    
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Total Stands Sold Analysis")),
        dbc.ModalBody(id="total-stands-modal-body"),
        dbc.ModalFooter(
            dbc.Button("Close", id="close-total-stands-modal", className="ml-auto")
        ),
    ], id="total-stands-modal", size="lg"),
    
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Average Sale Value Analysis")),
        dbc.ModalBody(id="average-sale-modal-body"),
        dbc.ModalFooter(
            dbc.Button("Close", id="close-average-sale-modal", className="ml-auto")
        ),
    ], id="average-sale-modal", size="lg"),
    
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Top Agent Analysis")),
        dbc.ModalBody(id="top-agent-modal-body"),
        dbc.ModalFooter(
            dbc.Button("Close", id="close-top-agent-modal", className="ml-auto")
        ),
    ], id="top-agent-modal", size="lg"),
    
    # Graph analysis modals
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Project Sales Comparison Analysis")),
        dbc.ModalBody(id="project-sales-modal-body"),
        dbc.ModalFooter(
            dbc.Button("Close", id="close-project-sales-modal", className="ml-auto")
        ),
    ], id="project-sales-modal", size="lg"),
    
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Agent Sales Analysis")),
        dbc.ModalBody(id="agent-sales-modal-body"),
        dbc.ModalFooter(
            dbc.Button("Close", id="close-agent-sales-modal", className="ml-auto")
        ),
    ], id="agent-sales-modal", size="lg"),
    
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Targets vs Achieved Analysis")),
        dbc.ModalBody(id="targets-achieved-modal-body"),
        dbc.ModalFooter(
            dbc.Button("Close", id="close-targets-achieved-modal", className="ml-auto")
        ),
    ], id="targets-achieved-modal", size="lg"),
])

# Modal open/close callbacks for metric cards
@callback(
    Output("total-sales-modal", "is_open"),
    [Input("total-sales-info", "n_clicks"),
     Input("close-total-sales-modal", "n_clicks")],
    [State("total-sales-modal", "is_open")],
)
def toggle_total_sales_modal(n1, n2, is_open):
    if n1 or n2:
        return not is_open
    return is_open

@callback(
    Output("total-stands-modal", "is_open"),
    [Input("total-stands-info", "n_clicks"),
     Input("close-total-stands-modal", "n_clicks")],
    [State("total-stands-modal", "is_open")],
)
def toggle_total_stands_modal(n1, n2, is_open):
    if n1 or n2:
        return not is_open
    return is_open

@callback(
    Output("average-sale-modal", "is_open"),
    [Input("average-sale-info", "n_clicks"),
     Input("close-average-sale-modal", "n_clicks")],
    [State("average-sale-modal", "is_open")],
)
def toggle_average_sale_modal(n1, n2, is_open):
    if n1 or n2:
        return not is_open
    return is_open

@callback(
    Output("top-agent-modal", "is_open"),
    [Input("top-agent-info", "n_clicks"),
     Input("close-top-agent-modal", "n_clicks")],
    [State("top-agent-modal", "is_open")],
)
def toggle_top_agent_modal(n1, n2, is_open):
    if n1 or n2:
        return not is_open
    return is_open

# Modal open/close callbacks for graphs
@callback(
    Output("project-sales-modal", "is_open"),
    [Input("project-sales-chart", "clickData"),
     Input("close-project-sales-modal", "n_clicks")],
    [State("project-sales-modal", "is_open")],
)
def toggle_project_sales_modal(clickData, n2, is_open):
    ctx = dash.callback_context
    if ctx.triggered:
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
        if trigger_id == "project-sales-chart" and clickData:
            return True
        elif trigger_id == "close-project-sales-modal":
            return False
    return is_open

@callback(
    Output("agent-sales-modal", "is_open"),
    [Input("agent-sales-chart", "clickData"),
     Input("close-agent-sales-modal", "n_clicks")],
    [State("agent-sales-modal", "is_open")],
)
def toggle_agent_sales_modal(clickData, n2, is_open):
    ctx = dash.callback_context
    if ctx.triggered:
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
        if trigger_id == "agent-sales-chart" and clickData:
            return True
        elif trigger_id == "close-agent-sales-modal":
            return False
    return is_open

@callback(
    Output("targets-achieved-modal", "is_open"),
    [Input("targets-vs-achieved-chart", "clickData"),
     Input("close-targets-achieved-modal", "n_clicks")],
    [State("targets-achieved-modal", "is_open")],
)
def toggle_targets_achieved_modal(clickData, n2, is_open):
    ctx = dash.callback_context
    if ctx.triggered:
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
        if trigger_id == "targets-vs-achieved-chart" and clickData:
            return True
        elif trigger_id == "close-targets-achieved-modal":
            return False
    return is_open

# Helper function to get previous period dates
def get_previous_period_dates(selected_year, selected_month, selected_week):
    """Get previous year/month/week for comparison"""
    if selected_week and selected_month and selected_month != 0:
        # Weekly comparison - previous week
        if selected_week > 1:
            prev_week = selected_week - 1
            prev_year = selected_year
        else:
            # Go to last week of previous month/year
            prev_year = selected_year
            prev_week = 4  # Approximate
        return prev_year, selected_month, prev_week
    elif selected_month and selected_month != 0:
        # Monthly comparison - previous month
        if selected_month > 1:
            prev_month = selected_month - 1
            prev_year = selected_year
        else:
            prev_month = 12
            prev_year = selected_year - 1
        return prev_year, prev_month, 0
    else:
        # Yearly comparison - previous year
        return selected_year - 1, 0, 0

def get_period_type(month, week):
    if week and month and month != 0:
        return "Week"
    elif month and month != 0:
        return "Month"
    else:
        return "Year"

# Modal content callbacks for metric cards
@callback(
    Output("total-sales-modal-body", "children"),
    [Input("total-sales-info", "n_clicks")],
    [State("sales-year-dropdown", "value"),
     State("sales-month-dropdown", "value"),
     State("sales-week-dropdown", "value")]
)
def update_total_sales_modal(n_clicks, selected_year, selected_month, selected_week):
    if not n_clicks:
        return ""
    
    engine = get_user_db_engine()
    if not engine:
        return "Database connection error"
    
    try:
        # Current period data
        if selected_week and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(selected_year, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {selected_year}"
        elif selected_month != 0:
            # Monthly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year}"
        
        where_clause = f"WHERE {date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Previous period data
        prev_year, prev_month, prev_week = get_previous_period_dates(selected_year, selected_month, selected_week)
        if prev_week and prev_month and prev_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year, prev_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (prev_week - 1) * days_per_week + 1
            end_day = min(prev_week * days_per_week, days_in_month)
            prev_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {prev_month} AND YEAR(ca.registration_date) = {prev_year}"
        elif prev_month and prev_month != 0:
            # Monthly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year} AND MONTH(ca.registration_date) = {prev_month}"
        else:
            # Yearly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year}"
        
        prev_where_clause = f"WHERE {prev_date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Previous year data
        prev_year_val = selected_year - 1
        if selected_week and selected_month and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year_val, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            prev_year_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {prev_year_val}"
        elif selected_month and selected_month != 0:
            # Monthly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val}"
        
        prev_year_where_clause = f"WHERE {prev_year_date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Get current period data
        current_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {where_clause}
        """
        current_df = pd.read_sql(current_query, engine)
        current_sales = float(current_df.iloc[0]['total_sales']) if not current_df.empty and current_df.iloc[0]['total_sales'] else 0
        current_stands = int(current_df.iloc[0]['total_stands']) if not current_df.empty and current_df.iloc[0]['total_stands'] else 0
        
        # Get previous period data
        prev_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {prev_where_clause}
        """
        prev_df = pd.read_sql(prev_query, engine)
        prev_sales = float(prev_df.iloc[0]['total_sales']) if not prev_df.empty and prev_df.iloc[0]['total_sales'] else 0
        prev_stands = int(prev_df.iloc[0]['total_stands']) if not prev_df.empty and prev_df.iloc[0]['total_stands'] else 0
        
        # Get previous year data
        prev_year_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {prev_year_where_clause}
        """
        prev_year_df = pd.read_sql(prev_year_query, engine)
        prev_year_sales = float(prev_year_df.iloc[0]['total_sales']) if not prev_year_df.empty and prev_year_df.iloc[0]['total_sales'] else 0
        prev_year_stands = int(prev_year_df.iloc[0]['total_stands']) if not prev_year_df.empty and prev_year_df.iloc[0]['total_stands'] else 0
        
        # Calculate changes and percentages
        period_change = current_sales - prev_sales
        period_percentage_change = ((period_change / prev_sales) * 100) if prev_sales != 0 else 0
        
        year_change = current_sales - prev_year_sales
        year_percentage_change = ((year_change / prev_year_sales) * 100) if prev_year_sales != 0 else 0
        
        # Create analysis content
        period_label = get_period_label(selected_year, selected_month, selected_week)
        prev_period_label = get_period_label(prev_year, prev_month, prev_week)
        
        content = [
            html.H5(f"Total Sales Analysis for {period_label}", className="mb-3"),
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Current Period", className="card-title"),
                            html.H4(f"${current_sales:,.2f}", className="text-primary"),
                            html.P(f"{current_stands:,} stands sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6(f"Previous {get_period_type(selected_month, selected_week)}", className="card-title"),
                            html.H4(f"${prev_sales:,.2f}", className="text-primary"),
                            html.P(f"{prev_stands:,} stands sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Previous Year", className="card-title"),
                            html.H4(f"${prev_year_sales:,.2f}", className="text-primary"),
                            html.P(f"{prev_year_stands:,} stands sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4)
            ]),
            html.Hr(),
            html.H6("Growth Analysis:", className="mt-3"),
            html.P([
                f"Change vs Previous {get_period_type(selected_month, selected_week)}: ",
                html.Span(f"${period_change:+,.2f}", className="fw-bold " + ("text-success" if period_change >= 0 else "text-danger")),
                html.Span(f" ({period_percentage_change:+.1f}%)", className="ms-1 " + ("text-success" if period_percentage_change >= 0 else "text-danger"))
            ]),
            html.P([
                "Change vs Previous Year: ",
                html.Span(f"${year_change:+,.2f}", className="fw-bold " + ("text-success" if year_change >= 0 else "text-danger")),
                html.Span(f" ({year_percentage_change:+.1f}%)", className="ms-1 " + ("text-success" if year_percentage_change >= 0 else "text-danger"))
            ]),
            html.Div([
                dbc.Progress(
                    value=max(0, min(100, abs(period_percentage_change))) if abs(period_percentage_change) <= 100 else 100,
                    label=f"{abs(period_percentage_change):.1f}%" if abs(period_percentage_change) <= 100 else "100%+",
                    striped=abs(period_percentage_change) > 50,
                    animated=abs(period_percentage_change) > 50,
                    color="success" if period_change >= 0 else "danger"
                )
            ], className="mt-2"),
            html.H6("Conclusion:", className="mt-3"),
            html.P(get_sales_conclusion("Total Sales", current_sales, prev_sales, period_change, period_percentage_change))
        ]
        
        return content
            
    except Exception as e:
        return f"Error generating analysis: {str(e)}"
    finally:
        if engine:
            engine.dispose()

@callback(
    Output("total-stands-modal-body", "children"),
    [Input("total-stands-info", "n_clicks")],
    [State("sales-year-dropdown", "value"),
     State("sales-month-dropdown", "value"),
     State("sales-week-dropdown", "value")]
)
def update_total_stands_modal(n_clicks, selected_year, selected_month, selected_week):
    if not n_clicks:
        return ""
    
    engine = get_user_db_engine()
    if not engine:
        return "Database connection error"
    
    try:
        # Current period data
        if selected_week and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(selected_year, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {selected_year}"
        elif selected_month != 0:
            # Monthly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year}"
        
        where_clause = f"WHERE {date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Previous period data
        prev_year, prev_month, prev_week = get_previous_period_dates(selected_year, selected_month, selected_week)
        if prev_week and prev_month and prev_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year, prev_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (prev_week - 1) * days_per_week + 1
            end_day = min(prev_week * days_per_week, days_in_month)
            prev_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {prev_month} AND YEAR(ca.registration_date) = {prev_year}"
        elif prev_month and prev_month != 0:
            # Monthly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year} AND MONTH(ca.registration_date) = {prev_month}"
        else:
            # Yearly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year}"
        
        prev_where_clause = f"WHERE {prev_date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Previous year data
        prev_year_val = selected_year - 1
        if selected_week and selected_month and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year_val, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            prev_year_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {prev_year_val}"
        elif selected_month and selected_month != 0:
            # Monthly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val}"
        
        prev_year_where_clause = f"WHERE {prev_year_date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Get current period data
        current_query = f"""
        SELECT COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {where_clause}
        """
        current_df = pd.read_sql(current_query, engine)
        current_stands = int(current_df.iloc[0]['total_stands']) if not current_df.empty and current_df.iloc[0]['total_stands'] else 0
        
        # Get previous period data
        prev_query = f"""
        SELECT COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {prev_where_clause}
        """
        prev_df = pd.read_sql(prev_query, engine)
        prev_stands = int(prev_df.iloc[0]['total_stands']) if not prev_df.empty and prev_df.iloc[0]['total_stands'] else 0
        
        # Get previous year data
        prev_year_query = f"""
        SELECT COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {prev_year_where_clause}
        """
        prev_year_df = pd.read_sql(prev_year_query, engine)
        prev_year_stands = int(prev_year_df.iloc[0]['total_stands']) if not prev_year_df.empty and prev_year_df.iloc[0]['total_stands'] else 0
        
        # Calculate changes and percentages
        period_change = current_stands - prev_stands
        period_percentage_change = ((period_change / prev_stands) * 100) if prev_stands != 0 else 0
        
        year_change = current_stands - prev_year_stands
        year_percentage_change = ((year_change / prev_year_stands) * 100) if prev_year_stands != 0 else 0
        
        # Create analysis content
        period_label = get_period_label(selected_year, selected_month, selected_week)
        prev_period_label = get_period_label(prev_year, prev_month, prev_week)
        
        content = [
            html.H5(f"Total Stands Sold Analysis for {period_label}", className="mb-3"),
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Current Period", className="card-title"),
                            html.H4(f"{current_stands:,}", className="text-primary"),
                            html.P("Stands Sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6(f"Previous {get_period_type(selected_month, selected_week)}", className="card-title"),
                            html.H4(f"{prev_stands:,}", className="text-primary"),
                            html.P("Stands Sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Previous Year", className="card-title"),
                            html.H4(f"{prev_year_stands:,}", className="text-primary"),
                            html.P("Stands Sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4)
            ]),
            html.Hr(),
            html.H6("Growth Analysis:", className="mt-3"),
            html.P([
                f"Change vs Previous {get_period_type(selected_month, selected_week)}: ",
                html.Span(f"{period_change:+,}", className="fw-bold " + ("text-success" if period_change >= 0 else "text-danger")),
                html.Span(f" ({period_percentage_change:+.1f}%)", className="ms-1 " + ("text-success" if period_percentage_change >= 0 else "text-danger"))
            ]),
            html.P([
                "Change vs Previous Year: ",
                html.Span(f"{year_change:+,}", className="fw-bold " + ("text-success" if year_change >= 0 else "text-danger")),
                html.Span(f" ({year_percentage_change:+.1f}%)", className="ms-1 " + ("text-success" if year_percentage_change >= 0 else "text-danger"))
            ]),
            html.Div([
                dbc.Progress(
                    value=max(0, min(100, abs(period_percentage_change))) if abs(period_percentage_change) <= 100 else 100,
                    label=f"{abs(period_percentage_change):.1f}%" if abs(period_percentage_change) <= 100 else "100%+",
                    striped=abs(period_percentage_change) > 50,
                    animated=abs(period_percentage_change) > 50,
                    color="success" if period_change >= 0 else "danger"
                )
            ], className="mt-2"),
            html.H6("Conclusion:", className="mt-3"),
            html.P(get_sales_conclusion("Total Stands", current_stands, prev_stands, period_change, period_percentage_change))
        ]
        
        return content
            
    except Exception as e:
        return f"Error generating analysis: {str(e)}"
    finally:
        if engine:
            engine.dispose()

@callback(
    Output("average-sale-modal-body", "children"),
    [Input("average-sale-info", "n_clicks")],
    [State("sales-year-dropdown", "value"),
     State("sales-month-dropdown", "value"),
     State("sales-week-dropdown", "value")]
)
def update_average_sale_modal(n_clicks, selected_year, selected_month, selected_week):
    if not n_clicks:
        return ""
    
    engine = get_user_db_engine()
    if not engine:
        return "Database connection error"
    
    try:
        # Current period data
        if selected_week and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(selected_year, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {selected_year}"
        elif selected_month != 0:
            # Monthly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year}"
        
        where_clause = f"WHERE {date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Previous period data
        prev_year, prev_month, prev_week = get_previous_period_dates(selected_year, selected_month, selected_week)
        if prev_week and prev_month and prev_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year, prev_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (prev_week - 1) * days_per_week + 1
            end_day = min(prev_week * days_per_week, days_in_month)
            prev_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {prev_month} AND YEAR(ca.registration_date) = {prev_year}"
        elif prev_month and prev_month != 0:
            # Monthly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year} AND MONTH(ca.registration_date) = {prev_month}"
        else:
            # Yearly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year}"
        
        prev_where_clause = f"WHERE {prev_date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Previous year data
        prev_year_val = selected_year - 1
        if selected_week and selected_month and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year_val, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            prev_year_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {prev_year_val}"
        elif selected_month and selected_month != 0:
            # Monthly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val}"
        
        prev_year_where_clause = f"WHERE {prev_year_date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Get current period data
        current_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {where_clause}
        """
        current_df = pd.read_sql(current_query, engine)
        current_sales = float(current_df.iloc[0]['total_sales']) if not current_df.empty and current_df.iloc[0]['total_sales'] else 0
        current_stands = int(current_df.iloc[0]['total_stands']) if not current_df.empty and current_df.iloc[0]['total_stands'] else 0
        current_average = current_sales / current_stands if current_stands > 0 else 0
        
        # Get previous period data
        prev_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {prev_where_clause}
        """
        prev_df = pd.read_sql(prev_query, engine)
        prev_sales = float(prev_df.iloc[0]['total_sales']) if not prev_df.empty and prev_df.iloc[0]['total_sales'] else 0
        prev_stands = int(prev_df.iloc[0]['total_stands']) if not prev_df.empty and prev_df.iloc[0]['total_stands'] else 0
        prev_average = prev_sales / prev_stands if prev_stands > 0 else 0
        
        # Get previous year data
        prev_year_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {prev_year_where_clause}
        """
        prev_year_df = pd.read_sql(prev_year_query, engine)
        prev_year_sales = float(prev_year_df.iloc[0]['total_sales']) if not prev_year_df.empty and prev_year_df.iloc[0]['total_sales'] else 0
        prev_year_stands = int(prev_year_df.iloc[0]['total_stands']) if not prev_year_df.empty and prev_year_df.iloc[0]['total_stands'] else 0
        prev_year_average = prev_year_sales / prev_year_stands if prev_year_stands > 0 else 0
        
        # Calculate changes and percentages
        period_change = current_average - prev_average
        period_percentage_change = ((period_change / prev_average) * 100) if prev_average != 0 else 0
        
        year_change = current_average - prev_year_average
        year_percentage_change = ((year_change / prev_year_average) * 100) if prev_year_average != 0 else 0
        
        # Create analysis content
        period_label = get_period_label(selected_year, selected_month, selected_week)
        prev_period_label = get_period_label(prev_year, prev_month, prev_week)
        
        content = [
            html.H5(f"Average Sale Value Analysis for {period_label}", className="mb-3"),
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Current Period", className="card-title"),
                            html.H4(f"${current_average:,.2f}", className="text-primary"),
                            html.P(f"From ${current_sales:,.2f} / {current_stands:,} stands", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6(f"Previous {get_period_type(selected_month, selected_week)}", className="card-title"),
                            html.H4(f"${prev_average:,.2f}", className="text-primary"),
                            html.P(f"From ${prev_sales:,.2f} / {prev_stands:,} stands", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Previous Year", className="card-title"),
                            html.H4(f"${prev_year_average:,.2f}", className="text-primary"),
                            html.P(f"From ${prev_year_sales:,.2f} / {prev_year_stands:,} stands", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4)
            ]),
            html.Hr(),
            html.H6("Growth Analysis:", className="mt-3"),
            html.P([
                f"Change vs Previous {get_period_type(selected_month, selected_week)}: ",
                html.Span(f"${period_change:+,.2f}", className="fw-bold " + ("text-success" if period_change >= 0 else "text-danger")),
                html.Span(f" ({period_percentage_change:+.1f}%)", className="ms-1 " + ("text-success" if period_percentage_change >= 0 else "text-danger"))
            ]),
            html.P([
                "Change vs Previous Year: ",
                html.Span(f"${year_change:+,.2f}", className="fw-bold " + ("text-success" if year_change >= 0 else "text-danger")),
                html.Span(f" ({year_percentage_change:+.1f}%)", className="ms-1 " + ("text-success" if year_percentage_change >= 0 else "text-danger"))
            ]),
            html.Div([
                dbc.Progress(
                    value=max(0, min(100, abs(period_percentage_change))) if abs(period_percentage_change) <= 100 else 100,
                    label=f"{abs(period_percentage_change):.1f}%" if abs(period_percentage_change) <= 100 else "100%+",
                    striped=abs(period_percentage_change) > 50,
                    animated=abs(period_percentage_change) > 50,
                    color="success" if period_change >= 0 else "danger"
                )
            ], className="mt-2"),
            html.H6("Conclusion:", className="mt-3"),
            html.P(get_sales_conclusion("Average Sale Value", current_average, prev_average, period_change, period_percentage_change))
        ]
        
        return content
            
    except Exception as e:
        return f"Error generating analysis: {str(e)}"
    finally:
        if engine:
            engine.dispose()

@callback(
    Output("top-agent-modal-body", "children"),
    [Input("top-agent-info", "n_clicks")],
    [State("sales-year-dropdown", "value"),
     State("sales-month-dropdown", "value"),
     State("sales-week-dropdown", "value")]
)
def update_top_agent_modal(n_clicks, selected_year, selected_month, selected_week):
    if not n_clicks:
        return ""
    
    engine = get_user_db_engine()
    if not engine:
        return "Database connection error"
    
    try:
        # Current period data
        if selected_week and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(selected_year, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {selected_year}"
        elif selected_month != 0:
            # Monthly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year}"
        
        where_clause = f"WHERE {date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3 AND ca.agent_name IS NOT NULL AND ca.agent_name != ''"
        
        # Previous period data
        prev_year, prev_month, prev_week = get_previous_period_dates(selected_year, selected_month, selected_week)
        if prev_week and prev_month and prev_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year, prev_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (prev_week - 1) * days_per_week + 1
            end_day = min(prev_week * days_per_week, days_in_month)
            prev_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {prev_month} AND YEAR(ca.registration_date) = {prev_year}"
        elif prev_month and prev_month != 0:
            # Monthly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year} AND MONTH(ca.registration_date) = {prev_month}"
        else:
            # Yearly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year}"
        
        prev_where_clause = f"WHERE {prev_date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3 AND ca.agent_name IS NOT NULL AND ca.agent_name != ''"
        
        # Previous year data
        prev_year_val = selected_year - 1
        if selected_week and selected_month and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year_val, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            prev_year_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {prev_year_val}"
        elif selected_month and selected_month != 0:
            # Monthly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val}"
        
        prev_year_where_clause = f"WHERE {prev_year_date_condition} AND ca.deleted = 0 AND ca.sale_type_id != 3 AND ca.agent_name IS NOT NULL AND ca.agent_name != ''"
        
        # Get current period data
        current_query = f"""
        SELECT 
            ca.agent_name,
            COUNT(*) AS stands_sold,
            SUM(ca.stand_value) AS total_sales
        FROM customer_accounts ca
        {where_clause}
        GROUP BY ca.agent_name
        ORDER BY total_sales DESC
        LIMIT 1
        """
        current_df = pd.read_sql(current_query, engine)
        if not current_df.empty:
            current_agent = str(current_df.iloc[0]['agent_name']) if current_df.iloc[0]['agent_name'] else "Unknown"
            current_sales = float(current_df.iloc[0]['total_sales']) if current_df.iloc[0]['total_sales'] else 0
            current_stands = int(current_df.iloc[0]['stands_sold']) if current_df.iloc[0]['stands_sold'] else 0
        else:
            current_agent = "N/A"
            current_sales = 0
            current_stands = 0
        
        # Get previous period data
        prev_query = f"""
        SELECT 
            ca.agent_name,
            COUNT(*) AS stands_sold,
            SUM(ca.stand_value) AS total_sales
        FROM customer_accounts ca
        {prev_where_clause}
        GROUP BY ca.agent_name
        ORDER BY total_sales DESC
        LIMIT 1
        """
        prev_df = pd.read_sql(prev_query, engine)
        if not prev_df.empty:
            prev_agent = str(prev_df.iloc[0]['agent_name']) if prev_df.iloc[0]['agent_name'] else "Unknown"
            prev_sales = float(prev_df.iloc[0]['total_sales']) if prev_df.iloc[0]['total_sales'] else 0
            prev_stands = int(prev_df.iloc[0]['stands_sold']) if prev_df.iloc[0]['stands_sold'] else 0
        else:
            prev_agent = "N/A"
            prev_sales = 0
            prev_stands = 0
        
        # Get previous year data
        prev_year_query = f"""
        SELECT 
            ca.agent_name,
            COUNT(*) AS stands_sold,
            SUM(ca.stand_value) AS total_sales
        FROM customer_accounts ca
        {prev_year_where_clause}
        GROUP BY ca.agent_name
        ORDER BY total_sales DESC
        LIMIT 1
        """
        prev_year_df = pd.read_sql(prev_year_query, engine)
        if not prev_year_df.empty:
            prev_year_agent = str(prev_year_df.iloc[0]['agent_name']) if prev_year_df.iloc[0]['agent_name'] else "Unknown"
            prev_year_sales = float(prev_year_df.iloc[0]['total_sales']) if prev_year_df.iloc[0]['total_sales'] else 0
            prev_year_stands = int(prev_year_df.iloc[0]['stands_sold']) if prev_year_df.iloc[0]['stands_sold'] else 0
        else:
            prev_year_agent = "N/A"
            prev_year_sales = 0
            prev_year_stands = 0
        
        # Create analysis content
        period_label = get_period_label(selected_year, selected_month, selected_week)
        prev_period_label = get_period_label(prev_year, prev_month, prev_week)
        
        content = [
            html.H5(f"Top Agent Analysis for {period_label}", className="mb-3"),
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Current Period Top Agent", className="card-title"),
                            html.H4(current_agent, className="text-primary"),
                            html.P(f"${current_sales:,.2f} from {current_stands:,} stands", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=12)
            ]),
            html.Hr(),
            html.H6("Comparison with Previous Periods:", className="mt-3"),
            html.Ul([
                html.Li(f"Previous {get_period_type(selected_month, selected_week)} Top Agent: {prev_agent} (${prev_sales:,.2f} from {prev_stands:,} stands)"),
                html.Li(f"Previous Year Top Agent: {prev_year_agent} (${prev_year_sales:,.2f} from {prev_year_stands:,} stands)")
            ]),
            html.H6("Conclusion:", className="mt-3"),
            html.P(get_agent_conclusion(current_agent, current_sales, prev_agent, prev_sales))
        ]
        
        return content
            
    except Exception as e:
        return f"Error generating analysis: {str(e)}"
    finally:
        if engine:
            engine.dispose()

# Modal content callbacks for graphs
@callback(
    Output("project-sales-modal-body", "children"),
    [Input("project-sales-chart", "clickData")],
    [State("sales-year-dropdown", "value"),
     State("sales-month-dropdown", "value"),
     State("sales-week-dropdown", "value")]
)
def update_project_sales_modal(clickData, selected_year, selected_month, selected_week):
    if not clickData:
        return ""
    
    engine = get_user_db_engine()
    if not engine:
        return "Database connection error"
    
    try:
        project_name = clickData['points'][0]['x']
        
        # Current period data
        if selected_week and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(selected_year, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {selected_year}"
        elif selected_month != 0:
            # Monthly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year}"
        
        # Get project ID
        project_query = f"SELECT id FROM Projects WHERE name = '{project_name}'"
        project_df = pd.read_sql(project_query, engine)
        if project_df.empty:
            return "Project not found"
        project_id = project_df.iloc[0]['id']
        
        where_clause = f"WHERE {date_condition} AND ca.project_id = {project_id} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Previous period data
        prev_year, prev_month, prev_week = get_previous_period_dates(selected_year, selected_month, selected_week)
        if prev_week and prev_month and prev_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year, prev_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (prev_week - 1) * days_per_week + 1
            end_day = min(prev_week * days_per_week, days_in_month)
            prev_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {prev_month} AND YEAR(ca.registration_date) = {prev_year}"
        elif prev_month and prev_month != 0:
            # Monthly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year} AND MONTH(ca.registration_date) = {prev_month}"
        else:
            # Yearly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year}"
        
        prev_where_clause = f"WHERE {prev_date_condition} AND ca.project_id = {project_id} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Previous year data
        prev_year_val = selected_year - 1
        if selected_week and selected_month and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year_val, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            prev_year_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {prev_year_val}"
        elif selected_month and selected_month != 0:
            # Monthly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val}"
        
        prev_year_where_clause = f"WHERE {prev_year_date_condition} AND ca.project_id = {project_id} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Get current period data
        current_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {where_clause}
        """
        current_df = pd.read_sql(current_query, engine)
        current_sales = float(current_df.iloc[0]['total_sales']) if not current_df.empty and current_df.iloc[0]['total_sales'] else 0
        current_stands = int(current_df.iloc[0]['total_stands']) if not current_df.empty and current_df.iloc[0]['total_stands'] else 0
        
        # Get previous period data
        prev_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {prev_where_clause}
        """
        prev_df = pd.read_sql(prev_query, engine)
        prev_sales = float(prev_df.iloc[0]['total_sales']) if not prev_df.empty and prev_df.iloc[0]['total_sales'] else 0
        prev_stands = int(prev_df.iloc[0]['total_stands']) if not prev_df.empty and prev_df.iloc[0]['total_stands'] else 0
        
        # Get previous year data
        prev_year_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {prev_year_where_clause}
        """
        prev_year_df = pd.read_sql(prev_year_query, engine)
        prev_year_sales = float(prev_year_df.iloc[0]['total_sales']) if not prev_year_df.empty and prev_year_df.iloc[0]['total_sales'] else 0
        prev_year_stands = int(prev_year_df.iloc[0]['total_stands']) if not prev_year_df.empty and prev_year_df.iloc[0]['total_stands'] else 0
        
        # Calculate changes and percentages
        period_change = current_sales - prev_sales
        period_percentage_change = ((period_change / prev_sales) * 100) if prev_sales != 0 else 0
        
        year_change = current_sales - prev_year_sales
        year_percentage_change = ((year_change / prev_year_sales) * 100) if prev_year_sales != 0 else 0
        
        # Create analysis content
        period_label = get_period_label(selected_year, selected_month, selected_week)
        prev_period_label = get_period_label(prev_year, prev_month, prev_week)
        
        content = [
            html.H5(f"Project Sales Analysis: {project_name}", className="mb-3"),
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Current Period", className="card-title"),
                            html.H4(f"${current_sales:,.2f}", className="text-primary"),
                            html.P(f"{current_stands:,} stands sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6(f"Previous {get_period_type(selected_month, selected_week)}", className="card-title"),
                            html.H4(f"${prev_sales:,.2f}", className="text-primary"),
                            html.P(f"{prev_stands:,} stands sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Previous Year", className="card-title"),
                            html.H4(f"${prev_year_sales:,.2f}", className="text-primary"),
                            html.P(f"{prev_year_stands:,} stands sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4)
            ]),
            html.Hr(),
            html.H6("Growth Analysis:", className="mt-3"),
            html.P([
                f"Change vs Previous {get_period_type(selected_month, selected_week)}: ",
                html.Span(f"${period_change:+,.2f}", className="fw-bold " + ("text-success" if period_change >= 0 else "text-danger")),
                html.Span(f" ({period_percentage_change:+.1f}%)", className="ms-1 " + ("text-success" if period_percentage_change >= 0 else "text-danger"))
            ]),
            html.P([
                "Change vs Previous Year: ",
                html.Span(f"${year_change:+,.2f}", className="fw-bold " + ("text-success" if year_change >= 0 else "text-danger")),
                html.Span(f" ({year_percentage_change:+.1f}%)", className="ms-1 " + ("text-success" if year_percentage_change >= 0 else "text-danger"))
            ]),
            html.Div([
                dbc.Progress(
                    value=max(0, min(100, abs(period_percentage_change))) if abs(period_percentage_change) <= 100 else 100,
                    label=f"{abs(period_percentage_change):.1f}%" if abs(period_percentage_change) <= 100 else "100%+",
                    striped=abs(period_percentage_change) > 50,
                    animated=abs(period_percentage_change) > 50,
                    color="success" if period_change >= 0 else "danger"
                )
            ], className="mt-2"),
            html.H6("Conclusion:", className="mt-3"),
            html.P(get_project_conclusion(project_name, current_sales, prev_sales, period_change, period_percentage_change))
        ]
        
        return content
            
    except Exception as e:
        return f"Error generating analysis: {str(e)}"
    finally:
        if engine:
            engine.dispose()

@callback(
    Output("agent-sales-modal-body", "children"),
    [Input("agent-sales-chart", "clickData")],
    [State("sales-year-dropdown", "value"),
     State("sales-month-dropdown", "value"),
     State("sales-week-dropdown", "value")]
)
def update_agent_sales_modal(clickData, selected_year, selected_month, selected_week):
    if not clickData:
        return ""
    
    engine = get_user_db_engine()
    if not engine:
        return "Database connection error"
    
    try:
        agent_name = clickData['points'][0]['label']
        
        # Current period data
        if selected_week and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(selected_year, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {selected_year}"
        elif selected_month != 0:
            # Monthly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year}"
        
        where_clause = f"WHERE {date_condition} AND ca.agent_name = '{agent_name}' AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Previous period data
        prev_year, prev_month, prev_week = get_previous_period_dates(selected_year, selected_month, selected_week)
        if prev_week and prev_month and prev_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year, prev_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (prev_week - 1) * days_per_week + 1
            end_day = min(prev_week * days_per_week, days_in_month)
            prev_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {prev_month} AND YEAR(ca.registration_date) = {prev_year}"
        elif prev_month and prev_month != 0:
            # Monthly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year} AND MONTH(ca.registration_date) = {prev_month}"
        else:
            # Yearly filter
            prev_date_condition = f"YEAR(ca.registration_date) = {prev_year}"
        
        prev_where_clause = f"WHERE {prev_date_condition} AND ca.agent_name = '{agent_name}' AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Previous year data
        prev_year_val = selected_year - 1
        if selected_week and selected_month and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(prev_year_val, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            prev_year_date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {prev_year_val}"
        elif selected_month and selected_month != 0:
            # Monthly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            prev_year_date_condition = f"YEAR(ca.registration_date) = {prev_year_val}"
        
        prev_year_where_clause = f"WHERE {prev_year_date_condition} AND ca.agent_name = '{agent_name}' AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Get current period data
        current_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {where_clause}
        """
        current_df = pd.read_sql(current_query, engine)
        current_sales = float(current_df.iloc[0]['total_sales']) if not current_df.empty and current_df.iloc[0]['total_sales'] else 0
        current_stands = int(current_df.iloc[0]['total_stands']) if not current_df.empty and current_df.iloc[0]['total_stands'] else 0
        
        # Get previous period data
        prev_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {prev_where_clause}
        """
        prev_df = pd.read_sql(prev_query, engine)
        prev_sales = float(prev_df.iloc[0]['total_sales']) if not prev_df.empty and prev_df.iloc[0]['total_sales'] else 0
        prev_stands = int(prev_df.iloc[0]['total_stands']) if not prev_df.empty and prev_df.iloc[0]['total_stands'] else 0
        
        # Get previous year data
        prev_year_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {prev_year_where_clause}
        """
        prev_year_df = pd.read_sql(prev_year_query, engine)
        prev_year_sales = float(prev_year_df.iloc[0]['total_sales']) if not prev_year_df.empty and prev_year_df.iloc[0]['total_sales'] else 0
        prev_year_stands = int(prev_year_df.iloc[0]['total_stands']) if not prev_year_df.empty and prev_year_df.iloc[0]['total_stands'] else 0
        
        # Calculate changes and percentages
        period_change = current_sales - prev_sales
        period_percentage_change = ((period_change / prev_sales) * 100) if prev_sales != 0 else 0
        
        year_change = current_sales - prev_year_sales
        year_percentage_change = ((year_change / prev_year_sales) * 100) if prev_year_sales != 0 else 0
        
        # Create analysis content
        period_label = get_period_label(selected_year, selected_month, selected_week)
        prev_period_label = get_period_label(prev_year, prev_month, prev_week)
        
        content = [
            html.H5(f"Agent Sales Analysis: {agent_name}", className="mb-3"),
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Current Period", className="card-title"),
                            html.H4(f"${current_sales:,.2f}", className="text-primary"),
                            html.P(f"{current_stands:,} stands sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6(f"Previous {get_period_type(selected_month, selected_week)}", className="card-title"),
                            html.H4(f"${prev_sales:,.2f}", className="text-primary"),
                            html.P(f"{prev_stands:,} stands sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Previous Year", className="card-title"),
                            html.H4(f"${prev_year_sales:,.2f}", className="text-primary"),
                            html.P(f"{prev_year_stands:,} stands sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=4)
            ]),
            html.Hr(),
            html.H6("Growth Analysis:", className="mt-3"),
            html.P([
                f"Change vs Previous {get_period_type(selected_month, selected_week)}: ",
                html.Span(f"${period_change:+,.2f}", className="fw-bold " + ("text-success" if period_change >= 0 else "text-danger")),
                html.Span(f" ({period_percentage_change:+.1f}%)", className="ms-1 " + ("text-success" if period_percentage_change >= 0 else "text-danger"))
            ]),
            html.P([
                "Change vs Previous Year: ",
                html.Span(f"${year_change:+,.2f}", className="fw-bold " + ("text-success" if year_change >= 0 else "text-danger")),
                html.Span(f" ({year_percentage_change:+.1f}%)", className="ms-1 " + ("text-success" if year_percentage_change >= 0 else "text-danger"))
            ]),
            html.Div([
                dbc.Progress(
                    value=max(0, min(100, abs(period_percentage_change))) if abs(period_percentage_change) <= 100 else 100,
                    label=f"{abs(period_percentage_change):.1f}%" if abs(period_percentage_change) <= 100 else "100%+",
                    striped=abs(period_percentage_change) > 50,
                    animated=abs(period_percentage_change) > 50,
                    color="success" if period_change >= 0 else "danger"
                )
            ], className="mt-2"),
            html.H6("Conclusion:", className="mt-3"),
            html.P(get_agent_conclusion(agent_name, current_sales, prev_sales, period_change, period_percentage_change))
        ]
        
        return content
            
    except Exception as e:
        return f"Error generating analysis: {str(e)}"
    finally:
        if engine:
            engine.dispose()

@callback(
    Output("targets-achieved-modal-body", "children"),
    [Input("targets-vs-achieved-chart", "clickData")],
    [State("sales-year-dropdown", "value"),
     State("sales-month-dropdown", "value"),
     State("sales-week-dropdown", "value")]
)
def update_targets_achieved_modal(clickData, selected_year, selected_month, selected_week):
    if not clickData:
        return ""
    
    engine = get_user_db_engine()
    if not engine:
        return "Database connection error"
    
    try:
        project_name = clickData['points'][0]['x']
        
        # Get target period information
        target_info = get_target_period_info(selected_year, selected_month, selected_week)
        
        # Get project targets
        project_targets_df = get_project_targets(
            engine, 
            target_info['target_type'], 
            target_info['target_year'], 
            target_info['target_month'], 
            target_info['target_week']
        )
        
        # Get project ID
        project_query = f"SELECT id FROM Projects WHERE name = '{project_name}'"
        project_df = pd.read_sql(project_query, engine)
        if project_df.empty:
            return "Project not found"
        project_id = project_df.iloc[0]['id']
        
        # Get current period data
        if selected_week and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(selected_year, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {selected_year}"
        elif selected_month != 0:
            # Monthly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year}"
        
        where_clause = f"WHERE {date_condition} AND ca.project_id = {project_id} AND ca.deleted = 0 AND ca.sale_type_id != 3"
        
        # Get actual sales data for the project
        actual_sales_query = f"""
        SELECT 
            COUNT(*) AS stands_sold,
            SUM(ca.stand_value) AS total_sales
        FROM customer_accounts ca
        {where_clause}
        """
        actual_sales_df = pd.read_sql(actual_sales_query, engine)
        if not actual_sales_df.empty:
            actual_sales = float(actual_sales_df.iloc[0]['total_sales']) if actual_sales_df.iloc[0]['total_sales'] else 0
            actual_stands = int(actual_sales_df.iloc[0]['stands_sold']) if actual_sales_df.iloc[0]['stands_sold'] else 0
        else:
            actual_sales = 0
            actual_stands = 0
        
        # Get target data
        target_row = project_targets_df[project_targets_df['project_id'] == project_id] if not project_targets_df.empty else pd.DataFrame()
        if not target_row.empty:
            target_sales = float(target_row.iloc[0]['sales_target']) if target_row.iloc[0]['sales_target'] else 0
            target_stands = int(target_row.iloc[0]['stands_target']) if target_row.iloc[0]['stands_target'] else 0
        else:
            target_sales = 0
            target_stands = 0
        
        # Calculate achievement percentages
        sales_achievement = ((actual_sales / target_sales) * 100) if target_sales > 0 else 0
        stands_achievement = ((actual_stands / target_stands) * 100) if target_stands > 0 else 0
        
        # Create analysis content
        period_label = get_period_label(selected_year, selected_month, selected_week)
        
        content = [
            html.H5(f"Targets vs Achieved Analysis: {project_name}", className="mb-3"),
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Actual Performance", className="card-title"),
                            html.H4(f"${actual_sales:,.2f}", className="text-primary"),
                            html.P(f"{actual_stands:,} stands sold", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=6),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Target Goals", className="card-title"),
                            html.H4(f"${target_sales:,.2f}", className="text-primary"),
                            html.P(f"{target_stands:,} stands targeted", className="text-muted")
                        ])
                    ], className="mb-3")
                ], width=6)
            ]),
            html.Hr(),
            html.H6("Achievement Analysis:", className="mt-3"),
            html.P([
                "Sales Achievement: ",
                html.Span(f"{sales_achievement:.1f}%", className="fw-bold " + ("text-success" if sales_achievement >= 100 else "text-warning" if sales_achievement >= 75 else "text-danger"))
            ]),
            html.P([
                "Stands Achievement: ",
                html.Span(f"{stands_achievement:.1f}%", className="fw-bold " + ("text-success" if stands_achievement >= 100 else "text-warning" if stands_achievement >= 75 else "text-danger"))
            ]),
            html.Div([
                dbc.Progress(
                    value=min(sales_achievement, 100),
                    label=f"{sales_achievement:.1f}%" if sales_achievement <= 100 else "Target Exceeded!",
                    striped=sales_achievement > 100,
                    animated=sales_achievement > 100,
                    color="success" if sales_achievement >= 100 else "warning" if sales_achievement >= 75 else "danger"
                )
            ], className="mt-2"),
            html.H6("Conclusion:", className="mt-3"),
            html.P(get_targets_conclusion(project_name, actual_sales, target_sales, sales_achievement))
        ]
        
        return content
            
    except Exception as e:
        return f"Error generating analysis: {str(e)}"
    finally:
        if engine:
            engine.dispose()

# Helper functions
def get_period_label(year, month, week):
    period = str(year)
    if month and month != 0:
        period += f" - {calendar.month_name[month]}"
        if week and week != 0:
            period += f" - Week {week}"
    return period

def get_sales_conclusion(metric_name, current_value, prev_value, change, percentage_change):
    if change > 0:
        return f"{metric_name} increased by ${abs(change):,.2f} ({percentage_change:+.1f}%) compared to the previous period, indicating positive growth."
    elif change < 0:
        return f"{metric_name} decreased by ${abs(change):,.2f} ({abs(percentage_change):.1f}%) compared to the previous period, which may require attention."
    else:
        return f"{metric_name} remained unchanged compared to the previous period."

def get_agent_conclusion(agent_name, current_sales, prev_sales, change=0, percentage_change=0):
    if change > 0:
        return f"{agent_name} performed well with ${current_sales:,.2f} in sales, showing {percentage_change:+.1f}% growth from the previous period."
    elif change < 0:
        return f"{agent_name} had ${current_sales:,.2f} in sales, which is a {abs(percentage_change):.1f}% decrease from the previous period."
    else:
        return f"{agent_name} maintained consistent performance with ${current_sales:,.2f} in sales."

def get_project_conclusion(project_name, current_sales, prev_sales, change, percentage_change):
    if change > 0:
        return f"{project_name} showed strong performance with ${current_sales:,.2f} in sales, representing {percentage_change:+.1f}% growth."
    elif change < 0:
        return f"{project_name} experienced a decline with ${current_sales:,.2f} in sales, a {abs(percentage_change):.1f}% decrease from the previous period."
    else:
        return f"{project_name} maintained steady performance with ${current_sales:,.2f} in sales."

def get_targets_conclusion(project_name, actual_sales, target_sales, achievement):
    if achievement >= 100:
        return f"{project_name} exceeded its sales target by ${(actual_sales - target_sales):,.2f}, achieving {achievement:.1f}% of goal."
    elif achievement >= 75:
        return f"{project_name} is on track to meet its target, having achieved {achievement:.1f}% of the ${target_sales:,.2f} goal."
    else:
        return f"{project_name} needs improvement to reach its target, currently at {achievement:.1f}% of the ${target_sales:,.2f} goal."

# Function to determine target period based on filters
def get_target_period_info(selected_year, selected_month, selected_week):
    """Determine the appropriate target period based on filters"""
    target_info = {
        'target_type': 'yearly',
        'target_year': selected_year,
        'target_month': None,
        'target_week': None
    }
    
    if selected_month != 0:  # Month selected
        if selected_week:  # Week selected
            target_info['target_type'] = 'weekly'
            target_info['target_month'] = selected_month
            target_info['target_week'] = selected_week
        else:  # Month only
            target_info['target_type'] = 'monthly'
            target_info['target_month'] = selected_month
    # If neither month nor week selected, it's yearly
    
    return target_info

# Function to get project targets from database
def get_project_targets(engine, target_type, target_year, target_month=None, target_week=None):
    """Get project targets from database based on target period"""
    try:
        # Query for project-specific targets with proper NULL handling
        if target_type == 'yearly':
            project_targets_query = """
            SELECT 
                pt.project_id,
                p.name as project_name,
                pt.sales_target,
                pt.stands_target
            FROM aibesinsights_project_targets pt
            LEFT JOIN Projects p ON pt.project_id = p.id
            WHERE pt.target_type = %s 
            AND pt.target_year = %s
            AND pt.target_month IS NULL
            AND pt.target_week IS NULL
            """
            params = (target_type, target_year)
        elif target_type == 'monthly':
            project_targets_query = """
            SELECT 
                pt.project_id,
                p.name as project_name,
                pt.sales_target,
                pt.stands_target
            FROM aibesinsights_project_targets pt
            LEFT JOIN Projects p ON pt.project_id = p.id
            WHERE pt.target_type = %s 
            AND pt.target_year = %s
            AND pt.target_month = %s
            AND pt.target_week IS NULL
            """
            params = (target_type, target_year, target_month)
        elif target_type == 'weekly':
            project_targets_query = """
            SELECT 
                pt.project_id,
                p.name as project_name,
                pt.sales_target,
                pt.stands_target
            FROM aibesinsights_project_targets pt
            LEFT JOIN Projects p ON pt.project_id = p.id
            WHERE pt.target_type = %s 
            AND pt.target_year = %s
            AND pt.target_month = %s
            AND pt.target_week = %s
            """
            params = (target_type, target_year, target_month, target_week)
        
        project_targets_df = pd.read_sql(project_targets_query, engine, params=params)
        return project_targets_df
    except Exception as e:
        print(f"Error getting project targets: {e}")
        return pd.DataFrame()

# Callback to toggle filter section
@callback(
    [Output("sales-filter-collapse", "is_open"),
     Output("sales-filter-toggle-btn", "children")],
    Input("sales-filter-toggle-btn", "n_clicks"),
    State("sales-filter-collapse", "is_open"),
    prevent_initial_call=False
)
def toggle_sales_filter_collapse(n_clicks, is_open):
    if n_clicks:
        new_state = not is_open
        button_text = [html.I(className="fas fa-filter me-1"), "Hide Filters"] if new_state else [html.I(className="fas fa-filter me-1"), "Show Filters"]
        return new_state, button_text
    return is_open, [html.I(className="fas fa-filter me-1"), "Show Filters"]

# Callback to populate week dropdown based on year and month (4 weeks per month)
@callback(
    Output("sales-week-dropdown", "options"),
    [Input("sales-year-dropdown", "value"),
     Input("sales-month-dropdown", "value")]
)
def populate_weeks(selected_year, selected_month):
    if selected_month == 0:  # All months
        return []
    
    try:
        # Create 4 weeks per month
        weeks = []
        days_in_month = calendar.monthrange(selected_year, selected_month)[1]
        days_per_week = max(1, days_in_month // 4)  # Ensure at least 1 day per week
        
        for week_num in range(1, 5):  # Always 4 weeks
            start_day = (week_num - 1) * days_per_week + 1
            end_day = min(week_num * days_per_week, days_in_month)
            weeks.append({
                'label': f'Week {week_num} ({start_day}-{end_day})',
                'value': week_num
            })
        
        return weeks
    except Exception as e:
        print(f"Error populating weeks: {e}")
        return []

#sales analysis callback - FIXED: Added filter inputs to trigger callback
@callback(
    [Output("total-sales", "children"),
     Output("total-stands-sold", "children"),
     Output("average-sale-value", "children"),
     Output("top-agent", "children"),
     Output("project-sales-chart", "figure"),
     Output("agent-sales-chart", "figure"),
     Output("targets-vs-achieved-chart", "figure")],
    [Input("refresh-sales-button", "n_clicks"),
     Input("sales-year-dropdown", "value"),
     Input("sales-month-dropdown", "value"),
     Input("sales-week-dropdown", "value")],
    prevent_initial_call=False
)
def update_sales_analysis(n_clicks, selected_year, selected_month, selected_week):
    engine = get_user_db_engine()
    
    if not engine:
        empty_fig = go.Figure()
        empty_fig.update_layout(title="No Data - Please Connect to Database")
        
        return ["$0.00", "0 stands", "$0.00", "N/A", empty_fig, empty_fig, empty_fig]
    
    try:
        # Build WHERE clause based on filters
        if selected_week and selected_month != 0:
            # Weekly filter
            days_in_month = calendar.monthrange(selected_year, selected_month)[1]
            days_per_week = max(1, days_in_month // 4)
            start_day = (selected_week - 1) * days_per_week + 1
            end_day = min(selected_week * days_per_week, days_in_month)
            date_condition = f"DAY(ca.registration_date) BETWEEN {start_day} AND {end_day} AND MONTH(ca.registration_date) = {selected_month} AND YEAR(ca.registration_date) = {selected_year}"
        elif selected_month != 0:
            # Monthly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year} AND MONTH(ca.registration_date) = {selected_month}"
        else:
            # Yearly filter
            date_condition = f"YEAR(ca.registration_date) = {selected_year}"
        
        # Add condition to exclude deleted records
        where_clause = f"WHERE {date_condition} AND ca.deleted = 0"
        
        # TOTAL SALES
        total_sales_query = f"""
        SELECT SUM(ca.stand_value) AS total_sales, COUNT(*) AS total_stands 
        FROM customer_accounts ca
        {where_clause} AND sale_type_id != 3
        """
        total_df = pd.read_sql(total_sales_query, engine)
        total_sales = float(total_df.iloc[0]['total_sales']) if not total_df.empty and not pd.isna(total_df.iloc[0]['total_sales']) else 0
        total_stands = int(total_df.iloc[0]['total_stands']) if not total_df.empty and not pd.isna(total_df.iloc[0]['total_stands']) else 0
        formatted_total_sales = f"${total_sales:,.2f}" if total_sales else "$0.00"
        formatted_total_stands = f"{total_stands:,} stands" if total_stands else "0 stands"
        average_sale_value = total_sales / total_stands if total_stands > 0 else 0
        formatted_average_sale = f"${average_sale_value:,.2f}" if average_sale_value else "$0.00"
        
        # TOP AGENT - Using customer_accounts table (excluding null agent names)
        top_agent_query = f"""
        SELECT 
            ca.agent_name,
            COUNT(*) AS stands_sold,
            SUM(ca.stand_value) AS total_sales
        FROM customer_accounts ca
        {where_clause} AND ca.deleted = 0 AND ca.sale_type_id != 3 AND ca.agent_name IS NOT NULL AND ca.agent_name != ''
        GROUP BY ca.agent_name
        ORDER BY total_sales DESC
        LIMIT 1
        """
        top_agent_df = pd.read_sql(top_agent_query, engine)
        top_agent_name = str(top_agent_df.iloc[0]['agent_name']) if not top_agent_df.empty and top_agent_df.iloc[0]['agent_name'] else "N/A"
        
        # PROJECT SALES COMPARISON CHART - Using customer_accounts table
        project_sales_query = f"""
        SELECT 
            p.name AS project_name,
            COUNT(*) AS stands_sold,
            SUM(ca.stand_value) AS total_sales
        FROM customer_accounts ca
        INNER JOIN Projects p ON ca.project_id = p.id
        {where_clause} AND ca.deleted = 0 AND ca.sale_type_id != 3
        GROUP BY p.id, p.name
        ORDER BY total_sales DESC
        """
        project_df = pd.read_sql(project_sales_query, engine)
        
        if not project_df.empty:
            # Create grouped bar chart for project comparison
            project_fig = go.Figure()
            
            project_fig.add_trace(go.Bar(
                name='Stands Sold',
                x=project_df['project_name'],
                y=project_df['stands_sold'],
                marker_color='#007bff',
                text=[f"{int(stands):,}" for stands in project_df['stands_sold']],
                textposition='auto',
                yaxis='y'
            ))
            
            project_fig.add_trace(go.Scatter(
                name='Sales Amount',
                x=project_df['project_name'],
                y=project_df['total_sales'],
                mode='lines+markers',
                line=dict(color='#28a745', width=3),
                marker=dict(size=8),
                text=[f"${float(sales):,.0f}" for sales in project_df['total_sales']],
                textposition='top center',
                yaxis='y2'
            ))
            
            project_fig.update_layout(
                title=f"Project Sales Comparison ({selected_year}" + 
                      (f"-{selected_month}" if selected_month != 0 else "") + 
                      (f"-W{selected_week}" if selected_week and selected_month != 0 else "") + ")",
                xaxis_title="Project",
                yaxis_title="Stands Sold",
                yaxis2=dict(
                    title="Sales Amount ($)",
                    overlaying='y',
                    side='right'
                ),
                xaxis_tickangle=-45,
                hovermode='closest',
                barmode='group',
                template='plotly_white'
            )
        else:
            project_fig = go.Figure()
            project_fig.update_layout(title="No Project Data Available")
        
        # AGENT SALES CHART - Using customer_accounts table (excluding null agent names)
        agent_sales_query = f"""
        SELECT 
            ca.agent_name,
            COUNT(*) AS stands_sold,
            SUM(ca.stand_value) AS total_sales
        FROM customer_accounts ca
        {where_clause} AND ca.deleted = 0 AND ca.sale_type_id != 3 AND ca.agent_name IS NOT NULL AND ca.agent_name != ''
        GROUP BY ca.agent_name
        ORDER BY total_sales DESC
        LIMIT 10
        """
        agent_df = pd.read_sql(agent_sales_query, engine)
        
        if not agent_df.empty:
            agent_fig = go.Figure(data=[go.Pie(
                labels=agent_df['agent_name'],
                values=agent_df['total_sales'],
                hole=0.4,
                marker=dict(colors=['#007bff', '#28a745', '#ffc107', '#dc3545', '#6f42c1', '#20c997', '#fd7e14']),
                hovertemplate='<b>%{label}</b><br>' +
                             'Sales: $%{value:,.0f}<br>' +
                             'Stands: %{customdata}<br>' +
                             '(%{percent})<extra></extra>',
                customdata=agent_df['stands_sold']
            )])
            agent_fig.update_layout(
                title=f"Sales by Agent ({selected_year}" + 
                      (f"-{selected_month}" if selected_month != 0 else "") + 
                      (f"-W{selected_week}" if selected_week and selected_month != 0 else "") + ")",
                showlegend=True,
                template='plotly_white'
            )
        else:
            agent_fig = go.Figure()
            agent_fig.update_layout(title="No Agent Data Available")
        
        # TARGETS VS ACHIEVED CHART
        # Get target period information
        target_info = get_target_period_info(selected_year, selected_month, selected_week)
        
        # Get project targets
        project_targets_df = get_project_targets(
            engine, 
            target_info['target_type'], 
            target_info['target_year'], 
            target_info['target_month'], 
            target_info['target_week']
        )
        
        # Get actual sales data by project for the same period
        actual_sales_query = f"""
        SELECT 
            p.id AS project_id,
            p.name AS project_name,
            COUNT(*) AS stands_sold,
            SUM(ca.stand_value) AS total_sales
        FROM customer_accounts ca
        INNER JOIN Projects p ON ca.project_id = p.id
        {where_clause} AND ca.deleted = 0 AND ca.sale_type_id != 3
        GROUP BY p.id, p.name
        ORDER BY p.name
        """
        actual_sales_df = pd.read_sql(actual_sales_query, engine)
        
        if not actual_sales_df.empty:
            # Merge actual sales with project targets
            if not project_targets_df.empty:
                merged_df = pd.merge(
                    actual_sales_df, 
                    project_targets_df[['project_id', 'sales_target', 'stands_target']], 
                    on='project_id', 
                    how='left'
                )
            else:
                # If no project targets set, create empty target columns
                merged_df = actual_sales_df.copy()
                merged_df['sales_target'] = None
                merged_df['stands_target'] = None
            
            # Create targets vs achieved chart - Bar graph comparison
            targets_fig = go.Figure()
            
            # Add actual sales bars
            targets_fig.add_trace(go.Bar(
                name='Actual Sales ($)',
                x=merged_df['project_name'],
                y=merged_df['total_sales'],
                marker_color='#28a745',
                text=[f"${float(sales):,.0f}" for sales in merged_df['total_sales']],
                textposition='auto'
            ))
            
            # Add sales targets bars
            if 'sales_target' in merged_df.columns and not merged_df['sales_target'].isnull().all():
                targets_fig.add_trace(go.Bar(
                    name='Sales Target ($)',
                    x=merged_df['project_name'],
                    y=merged_df['sales_target'],
                    marker_color='#ffc107',
                    text=[f"${float(target):,.0f}" if pd.notnull(target) else "No Target" for target in merged_df['sales_target']],
                    textposition='auto'
                ))
            
            # Add achievement percentage as annotations
            if 'sales_target' in merged_df.columns:
                for i, row in merged_df.iterrows():
                    if pd.notnull(row['sales_target']) and row['sales_target'] > 0:
                        pct = (row['total_sales'] / row['sales_target']) * 100
                        targets_fig.add_annotation(
                            x=row['project_name'],
                            y=max(row['total_sales'] if pd.notnull(row['total_sales']) else 0, 
                                  row['sales_target'] if pd.notnull(row['sales_target']) else 0),
                            text=f"{pct:.1f}%",
                            showarrow=False,
                            yshift=10
                        )
            
            targets_fig.update_layout(
                title=f"Sales Targets vs Achieved by Project ({selected_year}" + 
                      (f"-{selected_month}" if selected_month != 0 else "") + 
                      (f"-W{selected_week}" if selected_week and selected_month != 0 else "") + ")",
                xaxis_title="Project",
                yaxis_title="Amount ($)",
                barmode='group',
                xaxis_tickangle=-45,
                template='plotly_white',
                hovermode='x unified'
            )
        else:
            targets_fig = go.Figure()
            targets_fig.update_layout(title="No Data Available for Targets Comparison")
        
        return [formatted_total_sales, formatted_total_stands, formatted_average_sale, top_agent_name, project_fig, agent_fig, targets_fig]
        
    except Exception as e:
        print(f"Error in update_sales_analysis: {e}")
        empty_fig = go.Figure()
        empty_fig.update_layout(title="Error Loading Data")
        
        return ["$0.00", "0 stands", "$0.00", "N/A", empty_fig, empty_fig, empty_fig]
    finally:
        if engine:
            engine.dispose()