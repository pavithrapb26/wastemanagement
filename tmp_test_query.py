import os
import django
import sys

sys.path.append(r'c:\pavithra\django project\palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models_special import SpecialWork, SpecialWorkSubmission
from palakkade.models import CustomUser, Official, WorkSubmission

def check_for_user(username):
    print(f"\n--- Checking for user: {username} ---")
    try:
        user = CustomUser.objects.get(username=username)
    except CustomUser.DoesNotExist:
        print("User not found")
        return

    # Special Work Submissions Logic
    special_qs = SpecialWorkSubmission.objects.filter(special_work__status='SUBMITTED')
    
    try:
        designation = user.official.designation
        print(f"Designation: {designation}")
    except AttributeError:
        print("Official profile not found")
        designation = "None"

    if designation not in ['Health Inspector', 'Chief Officer']:
        special_qs = special_qs.filter(special_work__official__user=user)
        print(f"Filtering by official user match: {user.username}")
    else:
        print("Bypassing filter (HI/Chief)")

    print(f"Query: {special_qs.query}")
    results = special_qs.all()
    print(f"Found: {results.count()} special submissions")
    for r in results:
        print(f"  - Work ID: {r.special_work.id}, Employee: {r.employee.user.username}, Monitor: {r.special_work.official.user.username}")

    # Routine Work Submissions Logic
    routine_qs = WorkSubmission.objects.filter(status="SUBMITTED")
    routine_qs = routine_qs.filter(employee__official=user)
    print(f"Found: {routine_qs.count()} routine submissions")

check_for_user('officer2')
check_for_user('health_inspector')
check_for_user('chief_officer')
