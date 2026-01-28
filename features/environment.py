"""Behave environment configuration."""
import os
import sys
import django

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()


def before_all(context):
    """Setup before all tests."""
    context.test_data = {}


def before_scenario(context, scenario):
    """Setup before each scenario."""
    # Reset test data for each scenario
    context.clients = {}
    context.applications = {}
    context.documents = {}
    context.tasks = {}
    context.appointments = {}
    context.users = {}
    context.errors = []
    context.results = {}


def after_scenario(context, scenario):
    """Cleanup after each scenario."""
    pass
