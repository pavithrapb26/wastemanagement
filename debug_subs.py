import os
import django
import sys

# Add project root to path if needed
sys.path.append(os.getcwd())

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "palakkadewastemanagement.settings")
django.setup()

from palakkade.models import WorkSubmission, CustomUser

# Check for officer1
try:
    officer = CustomUser.objects.get(username='officer1')
    print(f"Checking for Officer: {officer.username} (ID: {officer.id})")
    
    # Direct Query
    subs = WorkSubmission.objects.filter(status='SUBMITTED', employee__official=officer)
    print(f"Query: status='SUBMITTED', employee__official={officer.id}")
    print(f"Count: {subs.count()}")
    
    for s in subs:
        print(f" - Submission ID: {s.id}")
        print(f" - Employee: {s.employee.user.username}")
        print(f" - Employee Official: {s.employee.official.username} (ID: {s.employee.official.id})")

except CustomUser.DoesNotExist:
    print("officer1 not found")

print("-" * 20)

# Verify all submissions again
print("All Submitted Tasks:")
all_subs = WorkSubmission.objects.filter(status='SUBMITTED')
for s in all_subs:
    off = s.employee.official
    print(f" - ID {s.id}: Emp {s.employee.user.username} -> Official {off.username if off else 'None'} (ID {off.id if off else 'None'})")
