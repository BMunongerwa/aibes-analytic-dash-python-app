import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, callback, State, ctx, no_update, dash_table, ALL
from flask import session
import dash
import pandas as pd
import datetime
import numpy as np
import plotly.graph_objs as go
import base64
import dash
import re
from dash.exceptions import PreventUpdate
import sys
import os
from sqlalchemy import text, create_engine
import logging
import hashlib
import io


# PDF Generation imports
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')

# Setup logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import necessary functions from helpers
try:
    from dashboard_helpers import (
        get_user_db_engine, 
        parse_date_term,
        create_forecast,
        simple_forecast,
        parse_contents
    )
    from reports import get_report_generator
except ImportError:
    # Fallback implementations for development
    def get_user_db_engine():
        if 'db_connection_string' in session and session['db_connection_string']:
            try:
                from sqlalchemy import create_engine
                engine = create_engine(session['db_connection_string'])
                return engine
            except Exception as e:
                print(f"Database connection error: {e}")
                return None
        return None
    
    def parse_date_term(term):
        """Convert common terms like 'today', 'yesterday' to actual dates"""
        term = term.lower().strip()
        today = datetime.date.today()
        
        if term == 'today':
            return today.strftime('%Y-%m-%d')
        elif term == 'yesterday':
            return (today - datetime.timedelta(days=1)).strftime('%Y-%m-%d')
        elif term == 'this week':
            start_of_week = today - datetime.timedelta(days=today.weekday())
            return start_of_week.strftime('%Y-%m-%d')
        elif term == 'last week':
            start_of_last_week = today - datetime.timedelta(days=today.weekday() + 7)
            return start_of_last_week.strftime('%Y-%m-%d')
        elif term == 'this month':
            return today.replace(day=1).strftime('%Y-%m-%d')
        elif term == 'last month':
            first_day_current_month = today.replace(day=1)
            last_month = first_day_current_month - datetime.timedelta(days=1)
            return last_month.replace(day=1).strftime('%Y-%m-%d')
        else:
            cleaned_term = term.replace('period', '').replace('from', '').replace('to', '').strip()
            try:
                # Try standard date formats
                for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%Y%m%d']:
                    try:
                        parsed_date = datetime.datetime.strptime(cleaned_term, fmt).date()
                        return parsed_date.strftime('%Y-%m-%d')
                    except ValueError:
                        continue
                return cleaned_term
            except ValueError:
                return cleaned_term

# Conditional ML import
try:
    from sklearn.linear_model import LinearRegression
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False

def get_target_for_period(engine, target_type, target_year, target_month=None, target_week=None, project_id=None):
    """Get target for a specific period from database"""
    try:
        if project_id:
            # Get project-specific target
            query = """
                SELECT sales_target, stands_target 
                FROM aibesinsights_project_targets 
                WHERE project_id = :project_id
                AND target_type = :target_type 
                AND target_year = :target_year 
                AND (:target_month IS NULL OR target_month = :target_month)
                AND (:target_week IS NULL OR target_week = :target_week)
            """
        else:
            # Get overall target
            query = """
                SELECT sales_target, stands_target 
                FROM aibesinsights_targets 
                WHERE target_type = :target_type 
                AND target_year = :target_year 
                AND (:target_month IS NULL OR target_month = :target_month)
                AND (:target_week IS NULL OR target_week = :target_week)
            """
        
        params = {
            "project_id": project_id,
            "target_type": target_type,
            "target_year": target_year,
            "target_month": target_month,
            "target_week": target_week
        }
        
        result = pd.read_sql(text(query), engine, params=params)
        
        if not result.empty:
            row = result.iloc[0]
            return {
                'sales_target': float(row['sales_target']) if row['sales_target'] is not None else 0,
                'stands_target': int(row['stands_target']) if row['stands_target'] is not None else 0
            }
        else:
            return {'sales_target': 0, 'stands_target': 0}
    except Exception as e:
        print(f"Error getting target: {e}")
        return {'sales_target': 0, 'stands_target': 0}

def calculate_performance_percentage(actual, target):
    """Calculate performance percentage"""
    if target == 0:
        return 0 if actual == 0 else 100  # Avoid division by zero
    return (actual / target) * 100

# Hybrid Rule-Based + ML Chatbot Engine
class HybridChatbotEngine:
    def __init__(self):
        self.training_data = []
        self.ml_models = {}  # Store trained models
        self.is_trained = False
        
        # Keyword-based intent detection - organized by query category
        self.intent_keywords = {
            'report_generation': {
                'keywords': ['generate', 'report', 'create', 'produce', 'export', 'pdf'],
                'min_match': 1,  # Need at least 1 keyword
                'base_sql': None  # Reports use modal
            },
            'total_sales': {
                'keywords': ['total', 'sales', 'sum', 'revenue', 'amount'],
                'min_match': 2,
                'base_sql': """
                    SELECT SUM(ca.stand_value) AS total_sales 
                    FROM customer_accounts ca
                    {join_clause}
                    WHERE ca.deleted = 0 AND ca.sale_type_id != 3 
                    AND ca.registration_date BETWEEN :start_date AND :end_date
                    {project_filter}
                """
            },
            'stands_sold': {
                'keywords': ['stands', 'sold', 'count', 'number', 'quantity', 'how many'],
                'min_match': 2,
                'base_sql': """
                    SELECT COUNT(ca.customer_id) AS stands_sold 
                    FROM customer_accounts ca
                    {join_clause}
                    WHERE ca.deleted = 0 AND ca.sale_type_id != 3 
                    AND ca.registration_date BETWEEN :start_date AND :end_date
                    {project_filter}
                """
            },
            'project_sales': {
                'keywords': ['sales', 'project', 'location', 'property', 'site'],
                'min_match': 2,
                'base_sql': """
                    SELECT p.name AS project_name, SUM(ca.stand_value) AS total_sales 
                    FROM customer_accounts ca 
                    INNER JOIN Projects p ON ca.project_id = p.id 
                    WHERE ca.deleted = 0 AND ca.sale_type_id != 3 
                    AND ca.registration_date BETWEEN :start_date AND :end_date
                    {project_filter}
                    GROUP BY p.name 
                    ORDER BY total_sales DESC
                """
            },
            'project_summary': {
                'keywords': ['project', 'breakdown', 'summary', 'by project', 'each project'],
                'min_match': 2,
                'base_sql': """
                    SELECT 
                        p.name AS project_name,
                        SUM(ca.stand_value) AS total_sales,
                        COUNT(CASE WHEN ca.deleted = 0 AND ca.sale_type_id != 3 THEN ca.customer_id END) AS stands_sold
                    FROM customer_accounts ca 
                    LEFT JOIN Projects p ON ca.project_id = p.id 
                    WHERE ca.registration_date BETWEEN :start_date AND :end_date
                    GROUP BY p.name 
                    ORDER BY total_sales DESC
                """
            },
            'top_agents': {
                'keywords': ['top', 'agent', 'best', 'performer', 'sales', 'rank'],
                'min_match': 2,
                'base_sql': """
                    SELECT agent_name, COUNT(*) AS deals, SUM(ca.stand_value) AS total_sales 
                    FROM customer_accounts ca
                    {join_clause}
                    WHERE ca.deleted = 0 
                    AND ca.registration_date BETWEEN :start_date AND :end_date
                    {project_filter}
                    GROUP BY agent_name 
                    ORDER BY total_sales DESC 
                    LIMIT 10
                """
            },
            'customer_status': {
                'keywords': ['customer', 'status', 'account', 'state', 'condition'],
                'min_match': 2,
                'base_sql': """
                    SELECT status, COUNT(*) AS count 
                    FROM customer_accounts ca
                    {join_clause}
                    WHERE ca.registration_date BETWEEN :start_date AND :end_date
                    {project_filter}
                    GROUP BY status 
                    ORDER BY count DESC
                """
            },
            'available_stands': {
                'keywords': ['available', 'stands', 'free', 'empty', 'vacant', 'open'],
                'min_match': 2,
                'base_sql': """
                    SELECT COUNT(stand_number) AS available_stands 
                    FROM Stands 
                    WHERE available = 1 AND to_sale = 1
                """
            },
            'reserved_stands': {
                'keywords': ['reserved', 'stands', 'booked', 'held', 'pending'],
                'min_match': 2,
                'base_sql': """
                    SELECT COUNT(stand_number) AS reserved_stands 
                    FROM Stands 
                    WHERE available = 1 AND to_sale = 0
                """
            },
            'monthly_trend': {
                'keywords': ['monthly', 'month', 'sales', 'trend', 'pattern'],
                'min_match': 2,
                'base_sql': """
                    SELECT 
                        DATE_FORMAT(ca.registration_date, '%b %Y') AS month,
                        SUM(ca.stand_value) AS total_sales,
                        COUNT(ca.customer_id) AS stands_sold
                    FROM customer_accounts ca
                    LEFT JOIN Projects p ON ca.project_id = p.id
                    WHERE ca.deleted = 0 AND ca.sale_type_id != 3
                    AND YEAR(ca.registration_date) = :year
                    {project_filter}
                    GROUP BY DATE_FORMAT(ca.registration_date, '%Y-%m')
                    ORDER BY DATE_FORMAT(ca.registration_date, '%Y-%m')
                """
            },
            'weekly_trend': {
                'keywords': ['weekly', 'week', 'sales', 'trend', 'pattern'],
                'min_match': 2,
                'base_sql': """
                    SELECT 
                        YEARWEEK(ca.registration_date) AS week_number,
                        DATE(MIN(ca.registration_date)) AS week_start,
                        DATE(MAX(ca.registration_date)) AS week_end,
                        SUM(ca.stand_value) AS total_sales,
                        COUNT(ca.customer_id) AS stands_sold
                    FROM customer_accounts ca
                    LEFT JOIN Projects p ON ca.project_id = p.id
                    WHERE ca.deleted = 0 AND ca.sale_type_id != 3
                    AND YEAR(ca.registration_date) = :year
                    {project_filter}
                    GROUP BY YEARWEEK(ca.registration_date)
                    ORDER BY week_number
                """
            }
        }
    
    def extract_date_range_and_project(self, query):
        """Extract date range, year, aggregation type, and project information from query"""
        query_lower = query.lower()
        
        # Extract year
        year = None
        year_pattern = r'(?:for|in)\s+year\s+(\d{4})'
        year_match = re.search(year_pattern, query_lower)
        if year_match:
            year = int(year_match.group(1))
        
        # Extract aggregation type
        agg_type = None
        if 'monthly' in query_lower or 'month' in query_lower:
            agg_type = 'monthly'
        elif 'weekly' in query_lower or 'week' in query_lower:
            agg_type = 'weekly'
        
        # Extract date range for regular queries
        start_date = None
        end_date = None
        
        # Look for date patterns like "from 2023-01-01 to 2023-12-31"
        date_pattern = r'from\s+(\d{4}-\d{2}-\d{2})\s+to\s+(\d{4}-\d{2}-\d{2})'
        match = re.search(date_pattern, query_lower)
        if match:
            start_date = match.group(1)
            end_date = match.group(2)
        
        # Extract project information
        project_name = None
        project_pattern = r'(?:for|in)\s+project\s+(.+?)(?:\s+from|\s+to|\s+year|\s*$)'
        project_match = re.search(project_pattern, query_lower)
        if project_match:
            project_name = project_match.group(1).strip()
        
        return {
            'start_date': start_date,
            'end_date': end_date,
            'year': year,
            'agg_type': agg_type,
            'project_name': project_name
        }
    
    def detect_intent_by_keywords(self, user_query):
        """
        Detect user intent using keyword matching.
        Returns list of (category, matched_keywords_count) tuples sorted by relevance.
        """
        query_lower = user_query.lower()
        # Split into words for more flexible matching
        query_words = set(query_lower.split())
        
        intent_matches = []
        
        for category, category_info in self.intent_keywords.items():
            keywords = category_info['keywords']
            min_match = category_info['min_match']
            
            # Count how many keywords match in the query
            matched_count = sum(1 for keyword in keywords if keyword in query_lower)
            
            # If minimum matching keywords are found, add to matches
            if matched_count >= min_match:
                intent_matches.append((category, matched_count))
        
        # Sort by number of matches (highest first) for relevance
        intent_matches.sort(key=lambda x: x[1], reverse=True)
        return intent_matches
    
    def build_project_filter(self, project_name):
        """Build SQL filter and join clause for project name"""
        if project_name:
            # Handle project name with spaces and special characters
            escaped_project = project_name.replace("'", "''")
            # Return both join clause and filter clause
            return {
                'join_clause': "LEFT JOIN Projects p ON ca.project_id = p.id",
                'project_filter': f"AND p.name = '{escaped_project}'"
            }
        else:
            # No specific project, include all
            return {
                'join_clause': '',
                'project_filter': ''
            }
    
    def get_project_id_by_name(self, engine, project_name):
        """Get project ID by project name"""
        if not project_name or not engine:
            return None
        try:
            query = "SELECT id FROM Projects WHERE name = :project_name"
            result = pd.read_sql(text(query), engine, params={"project_name": project_name})
            if not result.empty:
                return result.iloc[0]['id']
            return None
        except Exception:
            return None
    
    def add_training_example(self, nl_query, sql_query, category=None):
        """Add training example for ML enhancement"""
        self.training_data.append({
            'nl_query': nl_query.lower(),
            'sql_query': sql_query,
            'category': category or self._classify_query(nl_query),
            'timestamp': datetime.datetime.now()
        })
    
    def _classify_query(self, nl_query):
        """Classify query type using keyword detection"""
        intent_matches = self.detect_intent_by_keywords(nl_query)
        if intent_matches:
            return intent_matches[0][0]  # Return top match
        return 'general'
    
    def process_query(self, user_query):
        """Process user query with keyword-based intent detection"""
        # Detect intent using keywords
        intent_matches = self.detect_intent_by_keywords(user_query)
        
        # Handle report generation separately - it triggers a modal
        if intent_matches and intent_matches[0][0] == 'report_generation':
            return {
                'type': 'report_request',
                'category': 'report_generation',
                'confidence': min(intent_matches[0][1] / 5.0, 0.95),  # Normalize confidence
                'message': 'I can help you generate a report. Please use the form to specify the details.'
            }
        
        # Extract parameters from query
        params = self.extract_date_range_and_project(user_query)
        project_filter_dict = self.build_project_filter(params['project_name'])
        
        # Handle different query types based on detected intent
        if intent_matches:
            top_intent, match_count = intent_matches[0]
            confidence = min(match_count / 5.0, 0.95)  # Normalize confidence (max 95%)
            
            # Handle yearly aggregated data request
            if params['year'] and params['agg_type']:
                year = params['year']
                agg_type = params['agg_type']
                
                if agg_type == 'monthly' and top_intent == 'monthly_trend':
                    category = 'monthly_trend'
                    final_sql = self.intent_keywords[category]['base_sql'].format(
                        project_filter=project_filter_dict['project_filter'],
                        join_clause=project_filter_dict['join_clause']
                    )
                    return {
                        'type': 'data_query',
                        'category': category,
                        'sql': final_sql,
                        'params': {'year': year},
                        'confidence': confidence,
                        'year': year,
                        'agg_type': 'monthly',
                        'project': params['project_name']
                    }
                elif agg_type == 'weekly' and top_intent == 'weekly_trend':
                    category = 'weekly_trend'
                    final_sql = self.intent_keywords[category]['base_sql'].format(
                        project_filter=project_filter_dict['project_filter'],
                        join_clause=project_filter_dict['join_clause']
                    )
                    return {
                        'type': 'data_query',
                        'category': category,
                        'sql': final_sql,
                        'params': {'year': year},
                        'confidence': confidence,
                        'year': year,
                        'agg_type': 'weekly',
                        'project': params['project_name']
                    }
            
            # Handle date range queries
            if params['start_date'] and params['end_date']:
                start_date = params['start_date']
                end_date = params['end_date']
                
                # Check if this is a trend query with date range (special handling)
                if (top_intent in ['monthly_trend', 'weekly_trend']) and 'monthly' not in user_query.lower() and 'weekly' not in user_query.lower():
                    # If user didn't specify trend type, skip these
                    pass
                else:
                    # Process the matched intent
                    base_sql = self.intent_keywords[top_intent]['base_sql']
                    
                    if base_sql:  # Only if there's a SQL template
                        try:
                            final_sql = base_sql.format(
                                project_filter=project_filter_dict['project_filter'],
                                join_clause=project_filter_dict['join_clause']
                            )
                        except KeyError:
                            # For queries that don't have join_clause placeholder
                            final_sql = base_sql.format(
                                project_filter=project_filter_dict['project_filter']
                            )
                        
                        return {
                            'type': 'data_query',
                            'category': top_intent,
                            'sql': final_sql,
                            'params': {'start_date': start_date, 'end_date': end_date},
                            'confidence': confidence,
                            'date_range': {'start': start_date, 'end': end_date},
                            'project': params['project_name']
                        }
            
            # Handle queries without date range (like available/reserved stands)
            if top_intent in ['available_stands', 'reserved_stands']:
                base_sql = self.intent_keywords[top_intent]['base_sql']
                if base_sql:
                    return {
                        'type': 'data_query',
                        'category': top_intent,
                        'sql': base_sql.format(project_filter=''),  # No project filter for these
                        'params': {},
                        'confidence': confidence
                    }
        
        # Help response for unmatched queries
        return self._get_help_response()
    
    def _get_help_response(self):
        """Return helpful response with examples"""
        help_text = """
I can help you analyze real estate data using **keyword-based detection**. Here's how to interact with me:

📊 **What I Can Do:**
Simply mention relevant keywords in your message and I'll understand what you need:

**Sales Analysis:**
• Keywords: `total`, `sales`, `revenue`, `sum`
• Example: "Show me the total sales"

**Stands Information:**
• Keywords: `stands`, `sold`, `count`, `how many`
• Example: "How many stands were sold"

**Project Sales Performance:**
• Keywords: `sales`, `project`, `location`, `property`
• Example: "Show me sales by project"

**Project Breakdown Summary:** ⭐ NEW
• Keywords: `project`, `breakdown`, `summary`, `each project`
• Shows: Sales value and stands sold grouped by project
• Example: "Show project breakdown from 2023-01-01 to 2023-12-31"
• Add 'report': "Generate project summary report from 2023-01-01 to 2023-12-31" → Auto PDF!

**Top Performers:**
• Keywords: `top`, `agent`, `best`, `performer`
• Example: "Who are the top agents"

**Available Stands:**
• Keywords: `available`, `stands`, `free`, `vacant`
• Example: "Show available stands"

**Reserved Stands:**
• Keywords: `reserved`, `booked`, `held`
• Example: "Show reserved stands"

**Monthly/Weekly Trends:**
• Keywords: `monthly`, `weekly`, `trend`
• Example: "Show monthly sales trend for year 2023"

**Direct Report Generation:** ⭐ NEW
• Add `report` keyword + date range to auto-generate PDF
• Keywords: `report`, `generate`
• Examples:
  - "Generate total sales report from 2023-01-01 to 2023-12-31"
  - "Project breakdown report from 2023-01-01 to 2023-12-31"
  - "Top agents report for 2023"
• Reports are created instantly - no modal needed!

📅 **Date & Project Filters:**
• Use format: `from YYYY-MM-DD to YYYY-MM-DD`
• Example: "Show total sales from 2023-01-01 to 2023-12-31"
• Add project: "for project ProjectName"
• Example: "Total sales for project Downtown Plaza from 2023-01-01 to 2023-12-31"

🎯 **How It Works:**
1. Type your question naturally using relevant keywords
2. I'll detect your intent from the keywords in your message
3. Get instant data analysis with visualizations
4. Add 'report' keyword to instantly generate PDF (no modal needed!)
5. Reports include tables, statistics, and metadata

💡 **Tips:**
- Use natural language - I understand context
- Include date ranges for better results
- Say "report" to auto-generate PDF from any query
- Combine keywords for more specific queries
- Use 'help' anytime to see this message again
        """
        
        return {
            'type': 'help',
            'category': 'help',
            'response': help_text,
            'confidence': 0.1
        }
    
    def train_models(self):
        """Train ML models with collected data"""
        if len(self.training_data) < 10:
            return False
        
        # Placeholder for actual ML training
        self.is_trained = True
        return True

# Initialize chatbot engine
chatbot_engine = HybridChatbotEngine()

# Add initial training examples
initial_training_data = [
    ("What is the total sales from 2023-01-01 to 2023-12-31", """
        SELECT SUM(stand_value) AS total_sales 
        FROM customer_accounts 
        WHERE deleted = 0 AND sale_type_id != 3 
        AND registration_date BETWEEN '2023-01-01' AND '2023-12-31'
    """, "total_sales"),
    ("How many stands have been sold from 2023-01-01 to 2023-12-31", """
        SELECT COUNT(customer_id) AS stands_sold 
        FROM customer_accounts 
        WHERE deleted = 0 AND sale_type_id != 3 
        AND registration_date BETWEEN '2023-01-01' AND '2023-12-31'
    """, "stands_sold"),
    ("Show monthly sales trend for year 2023", """
        SELECT 
            DATE_FORMAT(registration_date, '%b %Y') AS month,
            SUM(stand_value) AS total_sales,
            COUNT(customer_id) AS stands_sold
        FROM customer_accounts
        WHERE deleted = 0 AND sale_type_id != 3
        AND YEAR(registration_date) = 2023
        GROUP BY DATE_FORMAT(registration_date, '%Y-%m')
        ORDER BY DATE_FORMAT(registration_date, '%Y-%m')
    """, "monthly_trend"),
]

for nl_query, sql_query, category in initial_training_data:
    chatbot_engine.add_training_example(nl_query, sql_query, category)

def generate_pdf_report_chatbot(start_date, end_date, report_type, report_category, engine, viz_data=None):
    """
    Generate a comprehensive PDF report directly in chatbot without importing reports module.
    
    Args:
        start_date: Start date for report
        end_date: End date for report
        report_type: Type of report (daily, weekly, monthly, yearly, custom)
        report_category: Category of report (combined, sales, stands, customer, agent)
        engine: SQLAlchemy engine for database connection
        viz_data: Optional visualization data from chatbot store
    
    Returns:
        Tuple (filepath, error_message) - filepath if successful, None if error
    """
    
    try:
        # Create reports directory
        reports_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "generated_reports")
        os.makedirs(reports_dir, exist_ok=True)
        
        # Generate unique filename with user ID
        db_hash = hashlib.md5(str(engine.url).encode()).hexdigest()[:16]
        filename = f"report_{db_hash}_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}_{report_type}.pdf"
        filepath = os.path.join(reports_dir, filename)
        
        # Get company info from database
        try:
            company_info = pd.read_sql(
                "SELECT company_name, logo_path FROM aibesinsights_company_settings WHERE id = 1",
                engine
            )
            if not company_info.empty:
                company_name = company_info.iloc[0]['company_name'] or 'AIBES DATA ANALYSIS'
                logo_path = company_info.iloc[0]['logo_path']
            else:
                company_name = 'AIBES DATA ANALYSIS'
                logo_path = None
        except:
            company_name = 'AIBES DATA ANALYSIS'
            logo_path = None
        
        # Get report data based on category
        report_data = get_report_data(engine, start_date, end_date, report_category)
        
        if not report_data or report_data['summary'].get('total_stands_sold', 0) == 0 and report_data['summary'].get('total_stand_value', 0) == 0:
            if viz_data:
                # Use viz_data as fallback
                report_data = convert_viz_data_to_report_format(viz_data)
            else:
                return None, "No data available for the selected period"
        
        # Get period targets
        period_targets = get_period_targets_data(engine, start_date, end_date, report_type, report_category)
        
        # Create PDF document
        doc = SimpleDocTemplate(filepath, pagesize=A4, topMargin=0.5*inch, bottomMargin=0.5*inch)
        styles = getSampleStyleSheet()
        story = []
        
        # Define custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=20,
            textColor=colors.HexColor("#0F1013"),
            alignment=1
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=15,
            textColor=colors.HexColor("#2C78BE")
        )
        
        # Cover Page
        story.append(Spacer(1, 1*inch))
        story.append(Paragraph(company_name, title_style))
        story.append(Spacer(1, 0.3*inch))
        
        # Report title
        category_names = {
            'sales': 'Sales Performance Report',
            'stands': 'Stands Inventory Report',
            'customer': 'Customer Accounts Report',
            'agent': 'Agent Performance Report',
            'combined': 'Combined Sales & Stands Report'
        }
        report_title = category_names.get(report_category, 'Report')
        story.append(Paragraph(report_title, styles['Heading1']))
        story.append(Spacer(1, 0.5*inch))
        
        # Report metadata
        meta_style = styles['Normal']
        story.append(Paragraph(f"<b>Report Type:</b> {report_type.title()}", meta_style))
        story.append(Paragraph(f"<b>Period:</b> {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}", meta_style))
        story.append(Paragraph(f"<b>Generated:</b> {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", meta_style))
        story.append(PageBreak())
        
        # Content section header
        story.append(Paragraph(company_name, title_style))
        story.append(Paragraph("Report Summary", styles['Heading2']))
        story.append(Spacer(1, 0.2*inch))
        
        # Summary table with targets
        summary_data = report_data['summary']
        actual_sales = summary_data.get('total_stand_value', 0) or 0
        actual_stands = summary_data.get('total_stands_sold', 0) or 0
        target_sales = period_targets.get('sales_target', 0) or 0
        target_stands = period_targets.get('stands_target', 0) or 0
        
        sales_variance = actual_sales - target_sales
        stands_variance = actual_stands - target_stands
        
        sales_variance_text = f"+${sales_variance:,.2f}" if sales_variance >= 0 else f"-${abs(sales_variance):,.2f}"
        stands_variance_text = f"+{stands_variance:,}" if stands_variance >= 0 else f"-{abs(stands_variance):,}"
        
        summary_table_data = [
            ['Metric', 'Actual', 'Target', 'Variance'],
            ['Total Stand Value', f"${actual_sales:,.2f}", f"${target_sales:,.2f}", sales_variance_text],
            ['Total Stands Sold', str(int(actual_stands)), str(int(target_stands)), stands_variance_text],
            ['Total Stands Available', str(int(summary_data.get('total_stands_available', 0) or 0)), 'N/A', 'N/A'],
            ['Total Deposit', f"${summary_data.get('total_deposit', 0) or 0:,.2f}", 'N/A', 'N/A'],
        ]
        
        summary_table = Table(summary_table_data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0F3559")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
        ]))
        
        story.append(summary_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Project-wise analysis if available
        if report_data.get('project_data') is not None and not report_data['project_data'].empty:
            project_df = report_data['project_data'].copy()
            
            story.append(Paragraph("Project Analysis", subtitle_style))
            
            # Project stands table
            project_table_data = [['Project Name', 'Stands Sold', 'Stands Value', 'Deposit', 'Status']]
            
            for _, row in project_df.iterrows():
                project_name = str(row.get('project_name', 'Unknown'))[:25]
                stands = str(int(row.get('stands_sold', 0) or 0))
                value = f"${float(row.get('stands_value', 0) or 0):,.2f}"
                deposit = f"${float(row.get('deposit', 0) or 0):,.2f}"
                status = str(row.get('status', 'Active'))[:15]
                
                project_table_data.append([project_name, stands, value, deposit, status])
            
            if len(project_df) > 0:
                project_table = Table(project_table_data, colWidths=[1.8*inch, 1*inch, 1.2*inch, 1*inch, 1*inch])
                project_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0F3559")),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                    ('GRID', (0, 0), (-1, -1), 1, colors.gray),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                ]))
                
                story.append(project_table)
                story.append(Spacer(1, 0.2*inch))
        
        # Sales breakdown if available
        if report_data.get('sales_breakdown') is not None and not report_data['sales_breakdown'].empty:
            story.append(Paragraph("Sales Breakdown", subtitle_style))
            
            breakdown_data = [['Agent/Category', 'Stands', 'Value', 'Percentage']]
            total_value = report_data['sales_breakdown'].get('stands_value', 0).sum() or 1
            
            for _, row in report_data['sales_breakdown'].iterrows():
                name = str(row.get('agent_name') or row.get('category', 'Other'))[:20]
                stands = str(int(row.get('stands_sold', 0) or 0))
                value = f"${float(row.get('stands_value', 0) or 0):,.2f}"
                pct = f"{(float(row.get('stands_value', 0) or 0) / total_value * 100):.1f}%"
                breakdown_data.append([name, stands, value, pct])
            
            breakdown_table = Table(breakdown_data, colWidths=[2*inch, 1*inch, 1.2*inch, 1*inch])
            breakdown_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0F3559")),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 1, colors.gray),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
            ]))
            
            story.append(breakdown_table)
            story.append(Spacer(1, 0.2*inch))
        
        # Footer
        story.append(Spacer(1, 0.3*inch))
        footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.gray)
        story.append(Paragraph(f"Report generated by AIBES Analytics Dashboard on {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", footer_style))
        
        # Build PDF
        doc.build(story)
        
        if os.path.exists(filepath):
            logger.info(f"PDF report generated successfully: {filepath}")
            return filepath, None
        else:
            return None, "PDF file could not be created"
            
    except Exception as e:
        logger.error(f"Error generating PDF report: {str(e)}")
        return None, f"Error generating report: {str(e)}"


def get_report_data(engine, start_date, end_date, report_category):
    """Fetch report data from database based on category"""
    try:
        data = {'summary': {}, 'project_data': None, 'sales_breakdown': None}
        
        # Summary data
        summary_query = """
        SELECT 
            SUM(stand_value) as total_stand_value,
            COUNT(DISTINCT CASE WHEN sold_status = 'sold' THEN stand_id END) as total_stands_sold,
            COUNT(DISTINCT stand_id) as total_stands_available,
            COUNT(DISTINCT CASE WHEN sold_status = 'reserved' THEN stand_id END) as total_stands_reserved,
            SUM(CASE WHEN payment_method = 'deposit' THEN amount ELSE 0 END) as total_deposit,
            SUM(CASE WHEN payment_method = 'installment' THEN amount ELSE 0 END) as total_installment
        FROM aibesinsights_transactions
        WHERE transaction_date >= %s AND transaction_date <= %s
        """
        
        summary_df = pd.read_sql(summary_query, engine, params=[start_date, end_date])
        if not summary_df.empty:
            data['summary'] = summary_df.iloc[0].to_dict()
        
        # Project data
        project_query = """
        SELECT 
            p.project_id,
            p.project_name,
            COUNT(DISTINCT CASE WHEN t.sold_status = 'sold' THEN t.stand_id END) as stands_sold,
            SUM(CASE WHEN t.sold_status = 'sold' THEN t.stand_value ELSE 0 END) as stands_value,
            SUM(CASE WHEN t.payment_method = 'deposit' THEN t.amount ELSE 0 END) as deposit,
            p.project_status as status
        FROM aibesinsights_projects p
        LEFT JOIN aibesinsights_transactions t ON p.project_id = t.project_id 
            AND t.transaction_date >= %s AND t.transaction_date <= %s
        GROUP BY p.project_id, p.project_name, p.project_status
        ORDER BY stands_value DESC
        """
        
        project_df = pd.read_sql(project_query, engine, params=[start_date, end_date])
        if not project_df.empty:
            data['project_data'] = project_df
        
        # Sales breakdown by agent
        agent_query = """
        SELECT 
            a.agent_id,
            a.agent_name,
            COUNT(DISTINCT CASE WHEN t.sold_status = 'sold' THEN t.stand_id END) as stands_sold,
            SUM(CASE WHEN t.sold_status = 'sold' THEN t.stand_value ELSE 0 END) as stands_value
        FROM aibesinsights_agents a
        LEFT JOIN aibesinsights_transactions t ON a.agent_id = t.agent_id 
            AND t.transaction_date >= %s AND t.transaction_date <= %s
        GROUP BY a.agent_id, a.agent_name
        ORDER BY stands_value DESC
        LIMIT 10
        """
        
        agent_df = pd.read_sql(agent_query, engine, params=[start_date, end_date])
        if not agent_df.empty:
            data['sales_breakdown'] = agent_df
        
        return data
        
    except Exception as e:
        logger.error(f"Error fetching report data: {str(e)}")
        return None


def get_period_targets_data(engine, start_date, end_date, report_type, report_category):
    """Fetch period targets from database"""
    try:
        targets_query = """
        SELECT 
            SUM(sales_target) as sales_target,
            SUM(stands_target) as stands_target
        FROM aibesinsights_targets
        WHERE target_date >= %s AND target_date <= %s
        """
        
        targets_df = pd.read_sql(targets_query, engine, params=[start_date, end_date])
        if not targets_df.empty:
            return targets_df.iloc[0].to_dict()
        else:
            return {'sales_target': 0, 'stands_target': 0}
            
    except Exception as e:
        logger.error(f"Error fetching targets: {str(e)}")
        return {'sales_target': 0, 'stands_target': 0}


def convert_viz_data_to_report_format(viz_data):
    """Convert visualization data store format to report data format"""
    try:
        data = {'summary': {}, 'project_data': None, 'sales_breakdown': None}
        
        # Extract data from viz_data if it's in a format we can use
        for key, value in viz_data.items():
            if isinstance(value, dict) and 'data' in value:
                chart_data = value['data']
                if isinstance(chart_data, list) and len(chart_data) > 0:
                    df = pd.DataFrame(chart_data)
                    
                    # Try to extract summary metrics
                    if 'stands_sold' in df.columns:
                        data['summary']['total_stands_sold'] = df['stands_sold'].sum()
                    if 'stand_value' in df.columns:
                        data['summary']['total_stand_value'] = df['stand_value'].sum()
                    
                    # Use as project data if it looks like project info
                    if 'project_name' in df.columns:
                        data['project_data'] = df
        
        return data
        
    except Exception as e:
        logger.error(f"Error converting viz data: {str(e)}")
        return {'summary': {}, 'project_data': None, 'sales_breakdown': None}


def generate_report_from_chat(start_date, end_date, query_data, user_query=""):
    """
    Generate a PDF report directly from chat query results without modal.
    
    Args:
        start_date: Start date (datetime.date or string YYYY-MM-DD)
        end_date: End date (datetime.date or string YYYY-MM-DD)
        query_data: Data from the query execution (dict with data, columns, etc.)
        user_query: Original user query for context
    
    Returns:
        Tuple (filepath, error_message) - filepath if successful, None if error
    """
    try:
        # Ensure dates are datetime.date objects
        if isinstance(start_date, str):
            start_date = datetime.datetime.strptime(start_date, '%Y-%m-%d').date()
        if isinstance(end_date, str):
            end_date = datetime.datetime.strptime(end_date, '%Y-%m-%d').date()
        
        reports_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "generated_reports")
        os.makedirs(reports_dir, exist_ok=True)
        
        # Generate filename
        filename = f"report_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}_chat.pdf"
        filepath = os.path.join(reports_dir, filename)
        
        # Create PDF document
        doc = SimpleDocTemplate(filepath, pagesize=A4, topMargin=0.5*inch, bottomMargin=0.5*inch)
        styles = getSampleStyleSheet()
        story = []
        
        # Define custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=20,
            textColor=colors.HexColor("#0F1013"),
            alignment=1
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=15,
            textColor=colors.HexColor("#2C78BE")
        )
        
        # Cover Page
        story.append(Spacer(1, 1*inch))
        story.append(Paragraph("AIBES ANALYTICS", title_style))
        story.append(Spacer(1, 0.3*inch))
        story.append(Paragraph("Chat Query Report", styles['Heading1']))
        story.append(Spacer(1, 0.5*inch))
        
        # Report metadata
        meta_style = styles['Normal']
        story.append(Paragraph(f"<b>Query:</b> {user_query}", meta_style))
        story.append(Paragraph(f"<b>Period:</b> {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}", meta_style))
        story.append(Paragraph(f"<b>Generated:</b> {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", meta_style))
        story.append(PageBreak())
        
        # Content section
        story.append(Paragraph("AIBES ANALYTICS", title_style))
        story.append(Paragraph("Query Results", styles['Heading2']))
        story.append(Spacer(1, 0.2*inch))
        
        # Extract and display data
        if query_data and query_data.get('data'):
            records = query_data['data']
            columns = query_data.get('columns', [])
            
            # Create data table
            if records and len(records) > 0:
                # Create table with headers
                table_data = [columns]
                
                for record in records:
                    row = []
                    for col in columns:
                        value = record.get(col, 'N/A')
                        # Format numeric values
                        if isinstance(value, float):
                            row.append(f"{value:,.2f}")
                        elif isinstance(value, int):
                            row.append(f"{value:,}")
                        else:
                            row.append(str(value)[:30])
                    table_data.append(row)
                
                # Create table
                col_widths = [7.5*inch / len(columns)] * len(columns)
                data_table = Table(table_data, colWidths=col_widths)
                data_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0F3559")),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                ]))
                
                story.append(data_table)
                story.append(Spacer(1, 0.3*inch))
                
                # Add summary statistics
                story.append(Paragraph("Summary Statistics", subtitle_style))
                
                summary_stats = query_data.get('summary', {})
                if summary_stats:
                    summary_text = []
                    for col, stats in summary_stats.items():
                        if stats.get('sum') is not None:
                            summary_text.append(f"• <b>{col.replace('_', ' ').title()} Total:</b> {stats['sum']:,.2f}")
                        if stats.get('avg') is not None and stats['avg'] > 0:
                            summary_text.append(f"• <b>{col.replace('_', ' ').title()} Average:</b> {stats['avg']:,.2f}")
                    
                    if summary_text:
                        for text in summary_text:
                            story.append(Paragraph(text, meta_style))
                        story.append(Spacer(1, 0.2*inch))
        
        # Footer
        story.append(Spacer(1, 0.3*inch))
        footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.gray)
        story.append(Paragraph(f"Report generated by AIBES Analytics Chatbot on {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", footer_style))
        
        # Build PDF
        doc.build(story)
        
        if os.path.exists(filepath):
            logger.info(f"Chat report generated successfully: {filepath}")
            return filepath, None
        else:
            return None, "PDF file could not be created"
            
    except Exception as e:
        logger.error(f"Error generating chat report: {str(e)}")
        return None, f"Error generating report: {str(e)}"

# Zoho Analytics Inspired Chatbot Layout
def create_chatbot_layout():
    return html.Div([
        # Modern Header
        html.Div([
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.Div([
                            html.I(className="fas fa-robot me-2", style={"fontSize": "28px"}),
                        ], style={"background": "linear-gradient(135deg, #667eea 0%, #764ba2 100%)", "width": "50px", "height": "50px", "borderRadius": "50%", "display": "flex", "alignItems": "center", "justifyContent": "center", "color": "white"}),
                        html.Div([
                            html.H5("AIBES Analytics Assistant", className="mb-0 fw-bold", style={"fontSize": "18px", "color": "#fff"}),
                            html.Small("Always here to help 💬", style={"fontSize": "12px", "color": "rgba(255,255,255,0.8)"})
                        ], style={"marginLeft": "15px"})
                    ], style={"display": "flex", "alignItems": "center"})
                ], width="auto"),
            ], style={"padding": "15px 20px", "alignItems": "center", "marginTop": "0"})
        ], style={"background": "linear-gradient(135deg, #667eea 0%, #764ba2 100%)", "color": "white", "boxShadow": "0 4px 6px rgba(0,0,0,0.1)"}),
        
        # Chat Container
        html.Div([
            html.Div(id="chat-history-container", style={
                "flex": "1",
                "overflowY": "auto",
                "padding": "20px",
                "backgroundColor": "#f6f7d7fa",
                "display": "flex",
                "flexDirection": "column",
                "gap": "12px"
            })
        ], style={"display": "flex", "flex": "1", "minHeight": "500px"}),
        
        # Input Area
        html.Div([
            dbc.Row([
                dbc.Col([
                    dbc.Input(id="chatbot-user-input", placeholder="Type your question...",
                            style={"borderRadius": "25px", "border": "2px solid #e0e0e0",
                                   "padding": "12px 18px", "fontSize": "14px", "width": "100%",
                                   "transition": "all 0.3s ease"},
                            className="shadow-sm")
                ], width=11),
                dbc.Col([
                    dbc.Button(html.I(className="fas fa-paper-plane"),
                             id="chatbot-send-button",
                             style={"borderRadius": "50%", "width": "45px", "height": "45px",
                                    "background": "linear-gradient(135deg, #667eea 0%, #764ba2 100%)", 
                                    "border": "none", "fontSize": "16px"},
                             className="text-white d-flex align-items-center justify-content-center shadow-sm")
                ], width=1, className="ps-0 d-flex align-items-center justify-content-center")
            ], className="g-2 align-items-center")
        ], style={"padding": "20px", "backgroundColor": "white", "borderTop": "1px solid #e0e0e0"}),
        
        # Report Generation Modal
        dbc.Modal([
            dbc.ModalHeader(dbc.ModalTitle([
                html.I(className="fas fa-file-pdf me-2"),
                "Generate Report"
            ])),
            dbc.ModalBody([
                html.Div([
                    dbc.Label("Report Type", className="fw-bold mb-2"),
                    dcc.Dropdown(
                        id="chatbot-report-type-dropdown",
                        options=[
                            {"label": "Combined Report", "value": "combined"},
                            {"label": "Sales Performance", "value": "sales"},
                            {"label": "Stands Inventory", "value": "stands"},
                            {"label": "Customer Accounts", "value": "customer"},
                            {"label": "Agent Performance", "value": "agent"}
                        ],
                        value="combined",
                        className="mb-3"
                    ),
                    dbc.Label("Period Type", className="fw-bold mb-2"),
                    dcc.Dropdown(
                        id="chatbot-report-period-dropdown",
                        options=[
                            {"label": "Custom Date Range", "value": "custom"},
                            {"label": "Daily", "value": "daily"},
                            {"label": "Weekly", "value": "weekly"},
                            {"label": "Monthly", "value": "monthly"},
                            {"label": "Yearly", "value": "yearly"}
                        ],
                        value="custom",
                        className="mb-3"
                    ),
                    dbc.Label("Start Date", className="fw-bold mb-2"),
                    dcc.DatePickerSingle(
                        id="chatbot-report-start-date",
                        date=datetime.date.today() - datetime.timedelta(days=30),
                        display_format="YYYY-MM-DD",
                        className="mb-3 w-100"
                    ),
                    dbc.Label("End Date", className="fw-bold mb-2"),
                    dcc.DatePickerSingle(
                        id="chatbot-report-end-date",
                        date=datetime.date.today(),
                        display_format="YYYY-MM-DD",
                        className="mb-3 w-100"
                    ),
                    html.Div(id="chatbot-report-modal-error", className="text-danger mb-2"),
                ])
            ]),
            dbc.ModalFooter([
                dbc.Button("Cancel", id="chatbot-report-cancel-btn", color="secondary"),
                dbc.Button([
                    html.I(className="fas fa-file-pdf me-2"),
                    "Generate"
                ], id="chatbot-report-generate-btn", color="success")
            ])
        ], id="chatbot-report-modal", centered=True),
        
        # Stores
        dcc.Store(id='chatbot-conversation-store', data=[]),
        dcc.Store(id='chatbot-current-query-store', data=""),
        dcc.Location(id='chatbot-url', refresh=False),
        dcc.Store(id='chatbot-viz-data-store', data={}),
        dcc.Store(id='chatbot-report-data-store', data=None)
    ], style={"display": "flex", "flexDirection": "column", "height": "calc(100vh - 70px)"})

# Callback to handle chat interactions
@callback(
    [Output('chatbot-conversation-store', 'data'),
     Output('chatbot-user-input', 'value'),
     Output('chatbot-viz-data-store', 'data')],
    [Input('chatbot-send-button', 'n_clicks'),
     Input('chatbot-user-input', 'n_submit')],
    [State('chatbot-user-input', 'value'),
     State('chatbot-conversation-store', 'data'),
     State('chatbot-viz-data-store', 'data')],
    prevent_initial_call=True
)
def handle_chat_interaction(send_clicks, submit, user_message, conversation_history, viz_data):
    if not user_message:
        raise PreventUpdate
    
    # Add user message to conversation
    timestamp = datetime.datetime.now().strftime("%H:%M")
    conversation_history.append({
        "sender": "user",
        "message": user_message,
        "timestamp": timestamp
    })
    
    # Process the query with keyword-based engine
    try:
        result = chatbot_engine.process_query(user_message)
        
        if result['type'] == 'help':
            # Handle help response
            conversation_history.append({
                "sender": "bot",
                "message": result['response'],
                "timestamp": datetime.datetime.now().strftime("%H:%M"),
                "type": "help"
            })
        elif result['type'] == 'report_request':
            # Handle report generation request
            conversation_history.append({
                "sender": "bot",
                "message": result['message'],
                "timestamp": datetime.datetime.now().strftime("%H:%M"),
                "type": "report_request",
                "confidence": result['confidence']
            })
        elif result['type'] == 'data_query' and result.get('sql'):
            # Execute SQL query and generate response
            engine = get_user_db_engine()
            if engine:
                try:
                    # Execute query with parameters
                    params = result.get('params', {})
                    df = pd.read_sql(text(result['sql']), engine, params=params)
                    
                    # Generate detailed response with data
                    response_data = {
                        "data": df.to_dict('records') if not df.empty else [],
                        "columns": df.columns.tolist() if not df.empty else [],
                        "row_count": len(df),
                        "summary": {},
                        "query_context": result  # Store full context
                    }
                    
                    # Add summary statistics for numeric columns with selective display
                    numeric_cols = df.select_dtypes(include=[np.number]).columns
                    summary_stats = {}
                    for col in numeric_cols:
                        col_summary = {}
                        if not df.empty:
                            col_summary["sum"] = float(df[col].sum()) if not df.empty else 0
                            col_summary["avg"] = float(df[col].mean()) if not df.empty and len(df) > 1 else None
                            col_summary["min"] = float(df[col].min()) if not df.empty else 0
                            col_summary["max"] = float(df[col].max()) if not df.empty else 0
                            summary_stats[col] = col_summary
                    
                    response_data["summary"] = summary_stats
                    
                    # Store data for potential visualization
                    viz_key = f"viz_{len(conversation_history)}"
                    viz_data[viz_key] = response_data
                    
                    # Check if user wants to generate a report directly from chat
                    should_generate_report = 'report' in user_message.lower() and params.get('start_date') and params.get('end_date')
                    
                    if should_generate_report and not df.empty:
                        # Generate report directly from chat
                        try:
                            start_date = datetime.datetime.strptime(params.get('start_date'), '%Y-%m-%d').date()
                            end_date = datetime.datetime.strptime(params.get('end_date'), '%Y-%m-%d').date()
                            
                            filepath, error = generate_report_from_chat(start_date, end_date, response_data, user_message)
                            
                            if filepath and os.path.exists(filepath):
                                filename = os.path.basename(filepath)
                                report_message = f"✅ **PDF Report Generated!**\n\n"
                                report_message += f"📄 **File:** {filename}\n"
                                report_message += f"📍 **Location:** generated_reports/\n\n"
                                report_message += f"The report contains your query results in a professional PDF format."
                                
                                conversation_history.append({
                                    "sender": "bot",
                                    "message": report_message,
                                    "timestamp": datetime.datetime.now().strftime("%H:%M"),
                                    "type": "report_generated",
                                    "report_file": filename,
                                    "report_path": filepath
                                })
                            else:
                                raise Exception(error or "Failed to generate report")
                        except Exception as e:
                            logger.error(f"Error generating direct report: {str(e)}")
                            # Still show data response even if report generation failed
                            conversation_history.append({
                                "sender": "bot",
                                "message": "Here's the data you requested:",
                                "timestamp": datetime.datetime.now().strftime("%H:%M"),
                                "type": "data_response",
                                "data": response_data,
                                "sql_executed": result['sql'],
                                "sql_params": params,
                                "confidence": result['confidence'],
                                "viz_key": viz_key
                            })
                    else:
                        # Normal data response
                        conversation_history.append({
                            "sender": "bot",
                            "message": "Here's the data you requested:",
                            "timestamp": datetime.datetime.now().strftime("%H:%M"),
                            "type": "data_response",
                            "data": response_data,
                            "sql_executed": result['sql'],
                            "sql_params": params,
                            "confidence": result['confidence'],
                            "viz_key": viz_key
                        })
                    
                except Exception as e:
                    conversation_history.append({
                        "sender": "bot",
                        "message": f"Error executing query: {str(e)}",
                        "timestamp": datetime.datetime.now().strftime("%H:%M"),
                        "type": "error"
                    })
            else:
                conversation_history.append({
                    "sender": "bot",
                    "message": "Unable to connect to database. Please check your connection.",
                    "timestamp": datetime.datetime.now().strftime("%H:%M"),
                    "type": "error"
                })
        else:
            conversation_history.append({
                "sender": "bot",
                "message": "I couldn't understand your request. Type 'help' for assistance.",
                "timestamp": datetime.datetime.now().strftime("%H:%M"),
                "type": "error"
            })
            
    except Exception as e:
        conversation_history.append({
            "sender": "bot",
            "message": f"Sorry, I encountered an error: {str(e)}",
            "timestamp": datetime.datetime.now().strftime("%H:%M"),
            "type": "error"
        })
    
    return conversation_history, "", viz_data

# Callback to update chat display
@callback(
    Output('chat-history-container', 'children'),
    [Input('chatbot-conversation-store', 'data'),
     Input('chatbot-viz-data-store', 'data')]
)
def update_chat_display(conversation_history, viz_data):
    if not conversation_history:
        return html.Div([
            html.Div([
                html.Div([
                    html.I(className="fas fa-robot fa-3x mb-3", style={"color": "#667eea"})
                ]),
                html.H5("Welcome to AIBES Analytics Assistant!", className="mb-2 fw-bold"),
                html.P("I'm here to help you analyze your real estate data. Ask me anything like:", className="mb-3 text-muted"),
                html.Div([
                    html.Div("📊 'What is the total sales from 2023-01-01 to 2023-12-31'", className="mb-2"),
                    html.Div("📈 'Show monthly sales trend for year 2023'", className="mb-2"),
                    html.Div("📍 'Weekly sales trend for Downtown Plaza project'", className="mb-2"),
                    html.Div("👥 'Who are the top agents in 2023'", className="mb-2"),
                ], className="text-start"),
                html.P("I'll provide instant answers and help generate detailed reports!", className="mt-4 text-muted small")
            ], className="text-center p-5 bg-white rounded-3 shadow-sm border", style={"maxWidth": "500px", "margin": "auto"})
        ], className="d-flex align-items-center justify-content-center h-100")
    
    # Get user profile picture
    user_profile_img = None
    username = "User"
    user_initial = "U"
    
    # Try to get user data from session
    try:
        is_logged_in = (session.get('is_logged_in', False) and 
                       session.get('user_id') and
                       session.get('db_connection_string'))
        
        if is_logged_in:
            from apps.auth import get_profile_picture
            
            engine = create_engine(session['db_connection_string'])
            user_id = session.get('user_id')
            user_data = session.get('user_data', {})
            username = user_data.get('username', 'User')
            user_initial = username[0].upper() if username else "U"
            
            picture_data = get_profile_picture(engine, user_id)
            engine.dispose()
            
            if picture_data and picture_data.get('picture'):
                # Convert binary to base64
                b64_string = base64.b64encode(picture_data['picture']).decode()
                user_profile_img = html.Img(
                    src=f"data:image/png;base64,{b64_string}",
                    style={
                        "width": "36px",
                        "height": "36px",
                        "borderRadius": "50%",
                        "objectFit": "cover",
                        "border": "2px solid #667eea"
                    }
                )
            else:
                # Fallback to initial avatar
                user_profile_img = html.Div(
                    user_initial,
                    style={
                        "width": "36px",
                        "height": "36px",
                        "borderRadius": "50%",
                        "background": "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
                        "color": "white",
                        "display": "flex",
                        "alignItems": "center",
                        "justifyContent": "center",
                        "fontSize": "14px",
                        "fontWeight": "bold",
                        "border": "2px solid #667eea"
                    }
                )
        else:
            # Not logged in, use default avatar
            user_profile_img = html.Div(
                user_initial,
                style={
                    "width": "36px",
                    "height": "36px",
                    "borderRadius": "50%",
                    "background": "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
                    "color": "white",
                    "display": "flex",
                    "alignItems": "center",
                    "justifyContent": "center",
                    "fontSize": "14px",
                    "fontWeight": "bold"
                }
            )
    except Exception as e:
        logger.error(f"Error loading user profile picture: {e}")
        user_profile_img = html.Div(
            user_initial,
            style={
                "width": "36px",
                "height": "36px",
                "borderRadius": "50%",
                "background": "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
                "color": "white",
                "display": "flex",
                "alignItems": "center",
                "justifyContent": "center",
                "fontSize": "14px",
                "fontWeight": "bold"
            }
        )
    
    chat_elements = []
    
    for msg in conversation_history:
        if msg["sender"] == "user":
            # User message (right-aligned with profile picture)
            chat_elements.append(
                html.Div([
                    html.Div([
                        html.Div([
                            html.Div(msg["message"], className="p-3 rounded-3", style={
                                "maxWidth": "70%",
                                "background": "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
                                "color": "white",
                                "wordWrap": "break-word",
                                "boxShadow": "0 2px 4px rgba(0,0,0,0.1)"
                            }),
                            html.Small(msg['timestamp'], className="text-muted mt-2 d-block text-end", style={"paddingRight": "5px"})
                        ], style={"display": "flex", "flexDirection": "column", "alignItems": "flex-end"}),
                            user_profile_img if user_profile_img else ""
                        ], style={"display": "flex", "alignItems": "flex-end", "gap": "8px", "justifyContent": "flex-end"})
                ], className="mb-3")
            )
        else:
            # Bot response (left-aligned)
            if msg.get("type") == "help":
                chat_elements.append(
                    html.Div([
                        html.Div([
                            html.Div([
                                html.I(className="fas fa-robot", style={"color": "#667eea", "fontSize": "16px", "marginRight": "8px"})
                            ], style={"width": "32px", "height": "32px", "borderRadius": "50%", "background": "#f0f0f0", "display": "flex", "alignItems": "center", "justifyContent": "center"}),
                            html.Div([
                                html.Div(msg["message"], className="p-3 rounded-3 bg-light border", style={
                                    "maxWidth": "70%",
                                    "wordWrap": "break-word"
                                }),
                                html.Small(msg['timestamp'], className="text-muted mt-2 d-block", style={"paddingLeft": "8px"})
                            ], style={"marginLeft": "12px", "display": "flex", "flexDirection": "column"})
                        ], style={"display": "flex", "alignItems": "flex-start"})
                    ], className="mb-3")
                )
            elif msg.get("type") == "report_generated":
                report_file = msg.get("report_file", "report.pdf")
                chat_elements.append(
                    html.Div([
                        html.Div([
                            html.Div([
                                html.I(className="fas fa-robot", style={"color": "#667eea", "fontSize": "16px", "marginRight": "8px"})
                            ], style={"width": "32px", "height": "32px", "borderRadius": "50%", "background": "#f0f0f0", "display": "flex", "alignItems": "center", "justifyContent": "center"}),
                            html.Div([
                                html.Div(msg["message"], className="p-3 rounded-3 bg-light border mb-2", style={
                                    "maxWidth": "70%",
                                    "wordWrap": "break-word"
                                }),
                                html.Div([
                                    dbc.Button([
                                        html.I(className="fas fa-download me-2"),
                                        "Download PDF Report"
                                    ], href=f"/download-report/{report_file}", external_link_target="_blank", 
                                       color="success", size="sm", className="me-2"),
                                    dbc.Button([
                                        html.I(className="fas fa-folder-open me-2"),
                                        "View Location"
                                    ], color="info", size="sm")
                                ], style={"paddingLeft": "8px"}),
                                html.Small(msg['timestamp'], className="text-muted mt-2 d-block", style={"paddingLeft": "8px"})
                            ], style={"marginLeft": "12px", "display": "flex", "flexDirection": "column"})
                        ], style={"display": "flex", "alignItems": "flex-start"})
                    ], className="mb-3")
                )
            elif msg.get("type") == "report_request":
                chat_elements.append(
                    html.Div([
                        html.Div([
                            html.Div([
                                html.I(className="fas fa-robot", style={"color": "#667eea", "fontSize": "16px", "marginRight": "8px"})
                            ], style={"width": "32px", "height": "32px", "borderRadius": "50%", "background": "#f0f0f0", "display": "flex", "alignItems": "center", "justifyContent": "center"}),
                            html.Div([
                                html.Div(msg["message"], className="p-3 rounded-3 bg-light border mb-2", style={
                                    "maxWidth": "70%",
                                    "wordWrap": "break-word"
                                }),
                                html.Div([
                                    dbc.Button([
                                        html.I(className="fas fa-file-pdf me-2"),
                                        "Generate Report"
                                    ], id="chatbot-open-report-modal-btn", color="success", size="sm")
                                ], style={"paddingLeft": "8px"}),
                                html.Small(f"{msg['timestamp']} • Confidence: {msg.get('confidence', 0):.0%}", className="text-muted mt-2 d-block", style={"paddingLeft": "8px"})
                            ], style={"marginLeft": "12px", "display": "flex", "flexDirection": "column"})
                        ], style={"display": "flex", "alignItems": "flex-start"})
                    ], className="mb-3")
                )
            elif msg.get("type") == "data_response":
                # Detailed data response with visualization options
                data_response = msg.get("data", {})
                viz_key = msg.get("viz_key", "")
                query_context = data_response.get("query_context", {})
                
                response_elements = [
                    html.Div([
                        html.Small([
                            html.I(className="fas fa-robot me-1"),
                            "AIBES Assistant"
                        ], className="fw-bold text-success"),
                        html.Small(f" at {msg['timestamp']}", className="text-muted ms-2"),
                        html.Small(f" (Confidence: {msg.get('confidence', 0):.0%})", className="text-muted ms-2")
                    ], className="d-flex justify-content-between align-items-center mb-1"),
                ]
                
                # Response header with context
                context_parts = []
                
                # Handle different query contexts
                if query_context.get('year'):
                    context_parts.append(f"Year: {query_context.get('year')}")
                    if query_context.get('agg_type'):
                        context_parts.append(f"Trend: {query_context.get('agg_type').title()}")
                elif query_context.get('date_range'):
                    date_range = query_context.get('date_range', {})
                    context_parts.append(f"{date_range.get('start')} to {date_range.get('end')}")
                
                if query_context.get('project'):
                    context_parts.append(f"Project: {query_context.get('project')}")
                
                context_str = " | ".join(context_parts) if context_parts else "All data"
                response_elements.append(
                    html.Div([
                        html.Div(msg["message"], className="mb-1"),
                        html.Small(f"📊 Context: {context_str}", className="text-muted")
                    ], className="mb-2")
                )
                
                # Data summary with selective statistics and target comparison
                if data_response.get("row_count", 0) > 0:
                    response_elements.append(
                        html.Div([
                            html.Small(f"Found {data_response['row_count']} records", className="text-muted")
                        ], className="mb-2")
                    )
                    
                    # Improved summary statistics with conditional display and target comparison
                    if data_response.get("summary"):
                        summary_cards = []
                        for col, stats in data_response["summary"].items():
                            stat_items = []
                            
                            # Only show statistics that make sense for the data
                            if stats.get("sum") is not None and stats["sum"] > 0:
                                stat_items.append(html.Li(f"The total {col.replace('_', ' ')} is {stats['sum']:,.2f}"))
                            
                            if stats.get("avg") is not None and stats["avg"] > 0:
                                stat_items.append(html.Li(f"The average {col.replace('_', ' ')} is {stats['avg']:,.2f}"))
                            
                            if stats.get("min") is not None and stats["min"] > 0:
                                stat_items.append(html.Li(f"The minimum {col.replace('_', ' ')} is {stats['min']:,.2f}"))
                            
                            if stats.get("max") is not None and stats["max"] > 0:
                                stat_items.append(html.Li(f"The maximum {col.replace('_', ' ')} is {stats['max']:,.2f}"))
                            
                            if stat_items:  # Only show card if there are relevant stats
                                summary_cards.append(
                                    dbc.Card([
                                        dbc.CardBody([
                                            html.H6(col.replace('_', ' ').title(), className="card-title mb-2"),
                                            html.Ul(stat_items, className="mb-0")
                                        ])
                                    ], className="mb-2")
                                )
                        
                        if summary_cards:
                            response_elements.append(
                                html.Div(summary_cards, className="mb-3")
                            )
                    
                    # Data table
                    if data_response.get("data") and len(data_response["data"]) > 0:
                        df = pd.DataFrame(data_response["data"])
                        table_data = df.head(10).to_dict('records')
                        table_columns = [{"name": i, "id": i} for i in data_response["columns"]]
                        
                        response_elements.append(
                            html.Div([
                                html.H6("📋 Data Preview", className="mt-3 mb-2"),
                                dash_table.DataTable(
                                    data=table_data,
                                    columns=table_columns,
                                    style_table={'overflowX': 'auto'},
                                    style_cell={
                                        'textAlign': 'left',
                                        'padding': '8px',
                                        'fontSize': '13px',
                                        'minWidth': '100px'
                                    },
                                    style_header={
                                        'backgroundColor': '#0F3559',
                                        'color': 'white',
                                        'fontWeight': 'bold'
                                    },
                                    style_data_conditional=[
                                        {
                                            'if': {'row_index': 'odd'},
                                            'backgroundColor': 'rgb(248, 248, 248)'
                                        }
                                    ],
                                    page_size=5
                                )
                            ])
                        )
                    
                    # Visualization buttons
                    response_elements.append(
                        html.Div([
                            html.H6("🎨 Visualize Data", className="mt-3 mb-2"),
                            html.Div([
                                dbc.Button([
                                    html.I(className="fas fa-chart-bar me-1"),
                                    "Bar Chart"
                                ], id={"type": "viz-btn", "action": "bar", "key": viz_key}, color="info", size="sm", className="me-2 mb-2"),
                                dbc.Button([
                                    html.I(className="fas fa-chart-line me-1"),
                                    "Line Chart"
                                ], id={"type": "viz-btn", "action": "line", "key": viz_key}, color="info", size="sm", className="me-2 mb-2"),
                                dbc.Button([
                                    html.I(className="fas fa-chart-pie me-1"),
                                    "Pie Chart"
                                ], id={"type": "viz-btn", "action": "pie", "key": viz_key}, color="info", size="sm", className="me-2 mb-2"),
                                dbc.Button([
                                    html.I(className="fas fa-table me-1"),
                                    "Full Data"
                                ], id={"type": "viz-btn", "action": "table", "key": viz_key}, color="info", size="sm", className="me-2 mb-2"),
                                dbc.Button([
                                    html.I(className="fas fa-file-pdf me-1"),
                                    "Generate Report"
                                ], id={"type": "report-btn", "key": viz_key}, color="success", size="sm", className="me-2 mb-2")
                            ], className="d-flex flex-wrap")
                        ])
                    )
                
                chat_elements.append(
                    html.Div(response_elements, className="bg-light border rounded p-3", style={
                        "maxWidth": "80%",
                        "marginLeft": "0",
                        "marginRight": "auto"
                    })
                )
            elif msg.get("type") == "visualization":
                # Display visualization
                chat_elements.append(
                    html.Div([
                        html.Div([
                            html.Small([
                                html.I(className="fas fa-robot me-1"),
                                "AIBES Assistant"
                            ], className="fw-bold text-success"),
                            html.Small(f" at {msg['timestamp']}", className="text-muted ms-2")
                        ], className="d-flex justify-content-between align-items-center mb-1"),
                        html.Div([
                            html.H6(msg["message"], className="mb-2"),
                            msg.get("component")  # This will be the actual visualization component
                        ], className="bg-light border rounded p-3", style={
                            "maxWidth": "80%",
                            "marginLeft": "0",
                            "marginRight": "auto"
                        })
                    ], className="mb-3")
                )
            else:
                # Regular bot message
                chat_elements.append(
                    html.Div([
                        html.Div([
                            html.Small([
                                html.I(className="fas fa-robot me-1"),
                                "AIBES Assistant"
                            ], className="fw-bold text-success"),
                            html.Small(f" at {msg['timestamp']}", className="text-muted ms-2")
                        ], className="d-flex justify-content-between align-items-center mb-1"),
                        html.Div(msg["message"], className="bg-light border rounded p-3", style={
                            "maxWidth": "80%",
                            "marginLeft": "0",
                            "marginRight": "auto"
                        })
                    ], className="mb-3")
                )
    
    return html.Div(chat_elements, style={"height": "100%"})

# Callback for visualization buttons
@callback(
    Output('chatbot-conversation-store', 'data', allow_duplicate=True),
    Input({"type": "viz-btn", "action": ALL, "key": ALL}, "n_clicks"),
    [State('chatbot-conversation-store', 'data'),
     State('chatbot-viz-data-store', 'data')],
    prevent_initial_call=True
)
def handle_visualization(btn_clicks, conversation_history, viz_data):
    if not conversation_history or not viz_data:
        raise PreventUpdate
    
    ctx_triggered = ctx.triggered
    if not ctx_triggered:
        raise PreventUpdate
    
    triggered_id = ctx_triggered[0]['prop_id'].split('.')[0]
    try:
        button_props = eval(triggered_id)  # Convert string to dict
        action = button_props.get('action')
        viz_key = button_props.get('key')
    except:
        raise PreventUpdate
    
    if not viz_key or viz_key not in viz_data:
        raise PreventUpdate
    
    # Get the data for visualization
    data_response = viz_data.get(viz_key, {})
    if not data_response or not data_response.get("data"):
        raise PreventUpdate
    
    # Generate visualization
    try:
        df = pd.DataFrame(data_response["data"])
        
        if len(df) == 0:
            raise Exception("No data available for visualization")
        
        if action == "bar" and len(df.columns) >= 2:
            # Bar chart - adapt based on data structure
            x_col = df.columns[0]
            y_col = None
            
            # Find first numeric column for Y-axis
            for col in df.columns[1:]:
                if df[col].dtype in ['int64', 'float64']:
                    y_col = col
                    break
            
            if y_col is None:
                y_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
            
            # Use original data for x-axis (already formatted as month names)
            x_data = df[x_col]
            
            fig = go.Figure(data=[go.Bar(
                x=x_data,
                y=df[y_col] if y_col in df.columns else df.iloc[:, 0],
                marker_color="#007bff"
            )])
            fig.update_layout(
                title=f"Bar Chart: {y_col} by {x_col}",
                xaxis_title=x_col,
                yaxis_title=y_col,
                height=400
            )
            
            viz_component = dcc.Graph(figure=fig, config={'displayModeBar': False})
            
        elif action == "line" and len(df.columns) >= 2:
            # Line chart - adapt based on data structure
            x_col = df.columns[0]
            y_col = None
            
            # Find first numeric column for Y-axis
            for col in df.columns[1:]:
                if df[col].dtype in ['int64', 'float64']:
                    y_col = col
                    break
            
            if y_col is None:
                y_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
            
            # Use original data for x-axis (already formatted as month names)
            x_data = df[x_col]
            
            fig = go.Figure(data=[go.Scatter(
                x=x_data,
                y=df[y_col] if y_col in df.columns else df.iloc[:, 0],
                mode='lines+markers',
                line=dict(color="#28a745", width=2),
                marker=dict(size=6)
            )])
            fig.update_layout(
                title=f"Line Chart: {y_col} over {x_col}",
                xaxis_title=x_col,
                yaxis_title=y_col,
                height=400
            )
            
            viz_component = dcc.Graph(figure=fig, config={'displayModeBar': False})
            
        elif action == "pie" and len(df.columns) >= 2:
            # Pie chart - adapt based on data structure
            labels_col = df.columns[0]
            values_col = None
            
            # Find first numeric column for values
            for col in df.columns[1:]:
                if df[col].dtype in ['int64', 'float64']:
                    values_col = col
                    break
            
            if values_col is None:
                values_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
            
            fig = go.Figure(data=[go.Pie(
                labels=df[labels_col],
                values=df[values_col] if values_col in df.columns else df.iloc[:, 0],
                hole=0.3
            )])
            fig.update_layout(
                title=f"Pie Chart: {values_col} by {labels_col}",
                height=400
            )
            
            viz_component = dcc.Graph(figure=fig, config={'displayModeBar': False})
            
        elif action == "table":
            # Full data table
            table_data = df.to_dict('records')
            table_columns = [{"name": i, "id": i} for i in df.columns]
            
            viz_component = dash_table.DataTable(
                data=table_data,
                columns=table_columns,
                style_table={'overflowX': 'auto'},
                style_cell={
                    'textAlign': 'left',
                    'padding': '8px',
                    'fontSize': '12px'
                },
                style_header={
                    'backgroundColor': '#0F3559',
                    'color': 'white',
                    'fontWeight': 'bold'
                },
                style_data_conditional=[
                    {
                        'if': {'row_index': 'odd'},
                        'backgroundColor': 'rgb(248, 248, 248)'
                    }
                ],
                page_size=10
            )
        else:
            viz_component = html.Div("Unable to generate visualization for this data.")
        
        # Add visualization to conversation
        conversation_history.append({
            "sender": "bot",
            "message": f"Here's your {action} chart:",
            "timestamp": datetime.datetime.now().strftime("%H:%M"),
            "type": "visualization",
            "component": viz_component
        })
        
    except Exception as e:
        conversation_history.append({
            "sender": "bot",
            "message": f"Error creating visualization: {str(e)}",
            "timestamp": datetime.datetime.now().strftime("%H:%M"),
            "type": "error"
        })
    
    return conversation_history

# Callback to open report modal when user clicks report generation button from chat
@callback(
    Output("chatbot-report-modal", "is_open", allow_duplicate=True),
    Input("chatbot-open-report-modal-btn", "n_clicks"),
    State("chatbot-report-modal", "is_open"),
    prevent_initial_call=True
)
def open_report_modal_from_message(open_clicks, is_open):
    """Open the report modal when user clicks button from report_request message"""
    if not open_clicks:
        raise PreventUpdate
    return not is_open

# Callback to open report modal when visualization button is clicked
@callback(
    Output("chatbot-report-modal", "is_open", allow_duplicate=True),
    Output("chatbot-report-data-store", "data"),
    Input({"type": "report-btn", "key": ALL}, "n_clicks"),
    State("chatbot-report-modal", "is_open"),
    State('chatbot-viz-data-store', 'data'),
    prevent_initial_call=True
)
def open_report_modal_from_viz(btn_clicks, is_open, viz_data):
    if not btn_clicks or not any(btn_clicks):
        raise PreventUpdate
    
    # Get the triggered button
    ctx_triggered = ctx.triggered
    if not ctx_triggered:
        raise PreventUpdate
    
    try:
        triggered_id = ctx_triggered[0]['prop_id'].split('.')[0]
        button_props = eval(triggered_id)
        viz_key = button_props.get('key')
        
        if viz_key and viz_data and viz_key in viz_data:
            # Store the viz data for report generation
            return True, viz_key
    except:
        pass
    
    raise PreventUpdate

# Callback to close report modal
@callback(
    Output("chatbot-report-modal", "is_open", allow_duplicate=True),
    Input("chatbot-report-cancel-btn", "n_clicks"),
    State("chatbot-report-modal", "is_open"),
    prevent_initial_call=True
)
def close_report_modal(cancel_clicks, is_open):
    return False

# Callback for report generation
@callback(
    Output('chatbot-conversation-store', 'data', allow_duplicate=True),
    Output("chatbot-report-modal", "is_open", allow_duplicate=True),
    Output("chatbot-report-modal-error", "children"),
    Input("chatbot-report-generate-btn", "n_clicks"),
    [State('chatbot-conversation-store', 'data'),
     State('chatbot-report-data-store', 'data'),
     State('chatbot-viz-data-store', 'data'),
     State("chatbot-report-type-dropdown", "value"),
     State("chatbot-report-period-dropdown", "value"),
     State("chatbot-report-start-date", "date"),
     State("chatbot-report-end-date", "date")],
    prevent_initial_call=True
)
def generate_report(generate_clicks, conversation_history, viz_key, viz_data, 
                   report_type, period_type, start_date, end_date):
    """Generate comprehensive PDF report with user-selected parameters"""
    
    if not generate_clicks or not conversation_history:
        raise PreventUpdate
    
    error_msg = ""
    
    try:
        # Validate dates
        if not start_date or not end_date:
            error_msg = "Please select both start and end dates"
            return conversation_history, True, error_msg
        
        # Parse dates
        if isinstance(start_date, str):
            start_date = datetime.datetime.strptime(start_date, '%Y-%m-%d').date()
        if isinstance(end_date, str):
            end_date = datetime.datetime.strptime(end_date, '%Y-%m-%d').date()
        
        if start_date > end_date:
            error_msg = "Start date cannot be after end date"
            return conversation_history, True, error_msg
        
        # Get database engine
        engine = get_user_db_engine()
        if not engine:
            error_msg = "Cannot connect to database"
            return conversation_history, True, error_msg
        
        # Map report_type to category if needed
        category_names = {
            'sales': 'Sales Performance',
            'stands': 'Stands Inventory',
            'customer': 'Customer Accounts',
            'agent': 'Agent Performance',
            'combined': 'Combined'
        }
        
        report_category = report_type if report_type in category_names else 'combined'
        
        # Prepare viz_data for report function
        viz_data_dict = {}
        if viz_key and viz_data and viz_key in viz_data:
            viz_data_dict = viz_data.get(viz_key, {})
        
        # Generate PDF report
        filepath, error = generate_pdf_report_chatbot(
            start_date, 
            end_date, 
            period_type,  # daily, weekly, monthly, yearly, custom
            report_category,  # combined, sales, stands, customer, agent
            engine,
            viz_data=viz_data_dict
        )
        
        if error or not filepath:
            error_msg = error or "Failed to generate report"
            logger.error(f"Report generation failed: {error_msg}")
            return conversation_history, True, error_msg
        
        if filepath and os.path.exists(filepath):
            filename = os.path.basename(filepath)
            
            period_names = {
                'custom': 'Custom Range',
                'daily': 'Daily',
                'weekly': 'Weekly',
                'monthly': 'Monthly',
                'yearly': 'Yearly'
            }
            
            category_display = category_names.get(report_category, "Report")
            period_display = period_names.get(period_type, "Report")
            
            # Add success message to chat
            report_message = f"✅ **PDF Report Generated Successfully!**\n\n"
            report_message += f"📊 **Report Type:** {category_display}\n"
            report_message += f"📅 **Period:** {period_display}\n"
            report_message += f"📆 **Date Range:** {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}\n\n"
            report_message += f"📄 **File:** {filename}\n"
            report_message += f"📍 **Location:** generated_reports/\n\n"
            report_message += f"✨ The report includes:\n"
            report_message += f"• Summary with targets & variance\n"
            report_message += f"• Project-wise analysis\n"
            report_message += f"• Sales breakdown by agent\n"
            report_message += f"• Professional formatting\n\n"
            report_message += f"You can download this report from the Reports section or access it directly from the server."
            
            conversation_history.append({
                "sender": "bot",
                "message": report_message,
                "timestamp": datetime.datetime.now().strftime("%H:%M"),
                "type": "report_generated",
                "report_file": filename,
                "report_path": filepath
            })
            
            # Close modal with no error
            return conversation_history, False, ""
        else:
            error_msg = "Report file could not be created"
            return conversation_history, True, error_msg
            
    except Exception as e:
        logger.error(f"Error generating report: {str(e)}")
        error_msg = f"Error: {str(e)}"
        return conversation_history, True, error_msg

# Export the layout
layout = create_chatbot_layout()