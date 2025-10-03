"""
WSGI config for inventory_project project.

It exposes the WSGI callable as a module-level variable named ``application``.
"""

import os
import sys

# Add the project directory to Python path
project_path = '/home/Amanvir244/sgs'
if project_path not in sys.path:
    sys.path.insert(0, project_path)

# Set the settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'inventory_project.settings')

# Activate virtualenv (if used)
# activate_this = '/home/Amanvir244/.virtualenvs/myenv/bin/activate_this.py'
# with open(activate_this) as file_:
#     exec(file_.read(), dict(__file__=activate_this))

# Get WSGI application
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
