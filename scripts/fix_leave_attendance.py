
import os
import django
import sys

sys.path.append('c:/pavithra/django project/palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import Attendance
from palakkade.models_leave import LeaveRequest

def run():
    print("Repairing Missing Leave Attendance Records...")
    
    # 1. Get all Approved requests
    approved_leaves = LeaveRequest.objects.filter(status='APPROVED')
    count = 0
    
    for req in approved_leaves:
        # Check if Attendance exists
        exists = Attendance.objects.filter(
            employee=req.employee,
            date=req.start_date,
            status='LEAVE'
        ).exists()
        
        if not exists:
            print(f"Fixing missing record for {req.employee.user.username} on {req.start_date}...")
            # Create it
            Attendance.objects.create(
                employee=req.employee,
                date=req.start_date,
                status='LEAVE',
                work_schedule=None # Now nullable!
            )
            count += 1
            
    print(f"Fixed {count} records.")

if __name__ == '__main__':
    run()
