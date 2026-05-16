import os
import django
from django.utils import timezone
from datetime import date

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import WorkSchedule, Employee, Official, WorkSubmission, CustomUser

def debug_dashboard_data():
    today = timezone.now().date()
    print(f"DEBUG: Today is {today}")

    # 1. Get all Officials (Officers)
    officers = Official.objects.filter(designation='Officer')
    print(f"DEBUG: Found {officers.count()} officers with designation 'Officer'")

    for off in officers:
        print(f"\n--- Analyzing Officer: {off.user.username} (ID: {off.user.id}) ---")
        
        # 2. Check Employees linked to this Officer
        # Note: Employee.official is a ForeignKey to CustomUser
        employees = Employee.objects.filter(official=off.user)
        emp_count = employees.count()
        print(f"  > Linked Employees: {emp_count}")
        for emp in employees:
            print(f"    - {emp.user.username} (ID: {emp.id})")

        if emp_count == 0:
            print("  > WARNING: No employees linked to this officer. Dashboard will show 0.")
            continue

        # 3. Check Works for these employees TODAY
        # We are using the NEW logic: filtering by employee__official
        ws = WorkSchedule.objects.filter(employee__in=employees, date=today)
        total_works = ws.count()
        print(f"  > Total Works for these employees Today: {total_works}")

        if total_works > 0:
            # Print statuses of these works
            statuses = list(ws.values_list('status', flat=True))
            print(f"  > Statuses found: {statuses}")
            
            # Check specific filtering counts
            doing = ws.filter(status='IN_PROGRESS').count()
            assigned = ws.filter(status='ASSIGNED').count()
            pending = ws.filter(status='pending').count()
            completed = ws.filter(status='COMPLETED').count()
            
            print(f"    - IN_PROGRESS: {doing}")
            print(f"    - ASSIGNED: {assigned}")
            print(f"    - pending: {pending}")
            print(f"    - COMPLETED: {completed}")
            
            # Check Submissions
            subs = WorkSubmission.objects.filter(work_schedule__in=ws)
            print(f"  > Submissions found: {subs.count()}")
            print(f"    - Submission Statuses: {list(subs.values_list('status', flat=True))}")
            
        else:
            print("  > No works found for today. Checking if any works exist for these employees at all...")
            any_works = WorkSchedule.objects.filter(employee__in=employees).count()
            print(f"    - Total historical works for these employees: {any_works}")
            
            # Check if works exist for today but are not linked to these employees?
            today_works_all = WorkSchedule.objects.filter(date=today).count()
            print(f"    - Total works in system for Today (Any employee): {today_works_all}")

if __name__ == '__main__':
    debug_dashboard_data()
