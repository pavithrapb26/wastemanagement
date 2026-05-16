
import os
import django
import sys
from django.utils import timezone

sys.path.append('c:/pavithra/django project/palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import Employee, Attendance

def run():
    print("DEBUG RAMANI STATUS")
    now = timezone.localtime(timezone.now())
    today = now.date()
    print(f"Date: {today}")
    
    # Keyword search for Ramani
    emps = Employee.objects.filter(user__first_name__icontains='ramani')
    if not emps:
        emps = Employee.objects.filter(user__username__icontains='ramani')
        
    for emp in emps:
        print(f"Checking Employee: {emp.user.username} ({emp.user.first_name} {emp.user.last_name})")
        atts = Attendance.objects.filter(employee=emp, date=today)
        if atts.exists():
            for a in atts:
                print(f" - Record: ID={a.id}, Status='{a.status}', CheckIn={a.check_in}, CheckOut={a.check_out}")
        else:
            print(" - No Attendance Record for Today.")

if __name__ == '__main__':
    run()
