import os
import django
import sys

sys.path.append(r'c:\pavithra\django project\palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models_special import SpecialWork, SpecialWorkSubmission

print("--- All Special Works ---")
for w in SpecialWork.objects.all():
    print(f"ID: {w.id}, Emp: {w.employee.user.username}, Status: {w.status}")
    try:
        sub = SpecialWorkSubmission.objects.get(special_work=w)
        print(f"  Submission found: ID {sub.id}, Status confirmed: {w.status == 'SUBMITTED'}")
    except:
        print("  NO submission")
