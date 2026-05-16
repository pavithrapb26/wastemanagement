import os
import sys
import json
import datetime

# Ensure project root is on path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
import django
django.setup()

from django.contrib.auth import get_user_model
from palakkade.models import WorkSchedule

User = get_user_model()
username = 'kumar'
user = User.objects.filter(username=username).first()
if not user:
    print(f"No user with username '{username}' found")
    sys.exit(0)

emp = getattr(user, 'employee', None)
if not emp:
    print(f"User '{username}' does not have an Employee record")
    sys.exit(0)

today = datetime.date.today()
qs = WorkSchedule.objects.filter(employee=emp, date=today).select_related('location','cluster')
results = []
for w in qs:
    results.append({
        'id': w.id,
        'location_id': w.location.id if w.location else None,
        'location_name': w.location.name if w.location else None,
        'cluster': w.cluster.name if w.cluster else None,
        'description': w.description,
        'immutable': w.immutable,
        'completion_status': w.completion_status,
        'date': str(w.date),
    })

print(json.dumps(results, indent=2))
