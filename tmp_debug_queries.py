import os
import django
import sys

sys.path.append(r'c:\pavithra\django project\palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import CustomUser, WorkSubmission
from palakkade.models_special import SpecialWorkSubmission

def debug_officer(username):
    user = CustomUser.objects.get(username=username)
    officer_id = user.id
    print(f"--- Debugging for {username} (ID: {officer_id}) ---")
    
    # Routine
    routine_qs = WorkSubmission.objects.filter(status="SUBMITTED").filter(employee__official_id=officer_id)
    print(f"Routine count: {routine_qs.count()}")
    
    # Special
    special_qs = SpecialWorkSubmission.objects.filter(special_work__status='SUBMITTED').filter(special_work__official__user_id=officer_id)
    print(f"Special count: {special_qs.count()}")
    for s in special_qs:
        print(f"  - Special Work ID: {s.special_work.id}, Status: {s.special_work.status}")

debug_officer('officer2')
debug_officer('officer1')
