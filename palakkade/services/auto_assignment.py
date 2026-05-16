"""
Updated Auto Assignment Service
================================
This implements the ONE ACTIVE WORK PER EMPLOYEE system.
"""

from django.db import transaction
from django.utils import timezone
from palakkade.models import SLandmark, WorkSchedule, Cluster, Employee
import random

@transaction.atomic
def generate_daily_assignments(official):
    """
    Generate daily assignments with ONE ACTIVE WORK logic.
    
    Rules:
    1. Check each employee's active work status
    2. If previous work completed → Assign new work
    3. If previous work NOT completed → SKIP (keep old work active)
    4. If no active work → Assign new work
    """
    today = timezone.now().date()
    created_count = 0
    skipped_count = 0
    
    # Task types for random assignment
    TASK_TYPES = [
        'general', 'road_sweeping_main', 'road_sweeping_small', 
        'footpath_cleaning', 'bus_stand_cleaning', 'market_area_cleaning',
        'junction_cleaning', 'beach_cleaning', 'park_cleaning', 
        'public_ground_cleaning'
    ]
    
    # 🔥 FIX: Get landmarks that are CURRENTLY ACTIVE (not all ever used!)
    # Landmarks can be reused if the previous work is completed/archived
    active_landmark_ids = WorkSchedule.objects.filter(
        is_active=True
    ).values_list('landmark_id', flat=True)
    
    available_landmarks = list(SLandmark.objects.exclude(gid__in=active_landmark_ids))
    
    if not available_landmarks:
        print("⚠ No available landmarks (all are currently assigned active works)")
        print("   This means all landmarks have active works.")
        print("   Assigning standby tasks to employees...")
        # Don't return 0 - continue to assign standby tasks
    
    # Loop through all clusters
    for cluster in Cluster.objects.all():
        employees = list(Employee.objects.filter(assigned_cluster=cluster))
        
        if not employees:
            continue
        
        for employee in employees:
            # 🔥 CRITICAL: Check if employee is ready for new work
            if not employee.is_ready_for_new_work():
                # Employee has unfinished work - SKIP!
                skipped_count += 1
                print(f"⏩ Skipped {employee.user.username} - has unfinished work")
                continue
            
            # If employee was ready (previous work completed or no work):
            # Deactivate old work if it exists and is completed
            old_work = employee.get_active_work()
            if old_work and old_work.status == 'COMPLETED':
                old_work.is_active = False
                old_work.work_cycle_status = 'archived'
                old_work.save()
                print(f"✓ Archived completed work for {employee.user.username}")
            
            # Determine responsible officer
            responsible_officer = official
            if employee.official:
                try:
                    responsible_officer = employee.official.official
                except:
                    pass
            
            # Check if landmarks exhausted
            if not available_landmarks:
                # Assign standby task
                WorkSchedule.objects.create(
                    official=responsible_officer,
                    employee=employee,
                    cluster=cluster,
                    landmark=None,
                    date=today,
                    task_type='general',
                    priority='low',
                    work_type='routine',
                    immutable=True,
                    is_auto_generated=True,
                    is_finalized=False,
                    work_cycle_status='active',
                    status='ASSIGNED',
                    is_active=True,  # 🔥 NEW: Mark as active
                    description='Standby - No specific task assigned.'
                )
                created_count += 1
                print(f"✓ Assigned STANDBY work to {employee.user.username}")
                continue
            
            # Assign new work
            landmark = available_landmarks.pop(0)
            random_task_type = random.choice(TASK_TYPES)
            
            WorkSchedule.objects.create(
                official=responsible_officer,
                employee=employee,
                cluster=cluster,
                landmark=landmark,
                date=today,
                task_type=random_task_type,  # Random task type
                priority='medium',
                work_type='routine',
                immutable=True,
                is_auto_generated=True,
                is_finalized=False,
                work_cycle_status='active',
                status='ASSIGNED',
                is_active=True,  # 🔥 NEW: Mark as active
                description=f'Auto-assigned task for {landmark.name or landmark.gid}'
            )
            
            created_count += 1
            print(f"✓ Assigned NEW work to {employee.user.username} - {random_task_type}")
    
    print(f"\n📊 Summary:")
    print(f"   New works assigned: {created_count}")
    print(f"   Employees skipped (unfinished work): {skipped_count}")
    
    return created_count
