
import os
import django
import sys
from django.utils import timezone

sys.path.append('c:/pavithra/django project/palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import Employee, Attendance, Official, WorkSchedule
from palakkade.models_leave import LeaveRequest

def run():
    print("DEBUGGING ATTENDANCE & LEAVE")
    print("-" * 50)
    
    # 1. Check Leave Requests
    print("\n1. APPROVED LEAVE REQUESTS:")
    leaves = LeaveRequest.objects.filter(status='APPROVED')
    for l in leaves:
        print(f" - Emp: {l.employee.user.username}, Date: {l.start_date}, Status: {l.status}")
        
    if not leaves:
        print("   No Approved leaves found.")

    # 2. Check Attendance Records
    print("\n2. ATTENDANCE RECORDS (Status='LEAVE'):")
    atts = Attendance.objects.filter(status='LEAVE')
    for a in atts:
        print(f" - Emp: {a.employee.user.username}, Date: {a.date}, Status: {a.status}, WorkSchedule: {a.work_schedule}")

    if not atts:
        print("   No Attendance records with status='LEAVE' found.")

    # 3. Check Officer 1
    print("\n3. OFFICER 1 EMPLOYEES:")
    # Assuming 'officer1' is the username as seen in screenshot
    try:
        off = Official.objects.filter(user__username='officer1').first()
        if off:
            emps = Employee.objects.filter(official=off.user)
            print(f" - Officer: {off.user.username}, Employee Count: {emps.count()}")
            
            # Check overlap
            print(" - Checking overlap with Leave Attendance:")
            for a in atts:
                if a.employee in emps:
                    print(f"   MATCH! Employee {a.employee.user.username} is under {off.user.username} and has LEAVE on {a.date}")
                else:
                    print(f"   NO MATCH. Employee {a.employee.user.username} is NOT under {off.user.username}")
        else:
            print("   'officer1' not found in DB.")
    except Exception as e:
        print(f"Error checking officer: {e}")

if __name__ == '__main__':
    run()
