import os
import django
import sys

# Add project root to path
sys.path.append('c:/pavithra/django project/palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import CustomUser, Employee

def run():
    print(f"{'USERNAME':<20} | {'FULL NAME':<30} | {'ASSIGNED OFFICER':<20} | {'PASSWORD'}")
    print("-" * 90)
    
    employees = Employee.objects.select_related('user', 'official').all()
    
    for emp in employees:
        username = emp.user.username
        full_name = emp.user.get_full_name()
        officer = emp.official.username if emp.official else "Unassigned"
        
        # We know the default password from our scripts
        password = "password123" 
        
        print(f"{username:<20} | {full_name:<30} | {officer:<20} | {password}")

if __name__ == '__main__':
    run()
