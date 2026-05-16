"""
Fix Work Status Script
======================
This script normalizes all work statuses in the database.

Valid combinations:
1. status='ASSIGNED' + work_cycle_status='active' (for current/future works)
2. status='COMPLETED' + work_cycle_status='archived' (for finished works)

All other combinations will be changed to: ASSIGNED + active
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import WorkSchedule

print("=" * 70)
print("WORK STATUS NORMALIZATION SCRIPT")
print("=" * 70)

# Get all works
all_works = WorkSchedule.objects.all()
total_count = all_works.count()

print(f"\nTotal works in system: {total_count}")

# Count current status combinations
print("\n" + "=" * 70)
print("CURRENT STATUS DISTRIBUTION:")
print("=" * 70)

status_combinations = {}
for work in all_works:
    key = f"{work.status} + {work.work_cycle_status}"
    status_combinations[key] = status_combinations.get(key, 0) + 1

for combo, count in sorted(status_combinations.items()):
    print(f"  {combo:40} : {count:5} works")

# Define valid combinations
VALID_COMBINATIONS = [
    ('COMPLETED', 'archived'),  # Finished works
    ('ASSIGNED', 'active'),     # Current/future works
]

print("\n" + "=" * 70)
print("VALID COMBINATIONS (will be kept):")
print("=" * 70)
for status, cycle in VALID_COMBINATIONS:
    count = all_works.filter(status=status, work_cycle_status=cycle).count()
    print(f"  ✅ {status} + {cycle:10} : {count:5} works")

# Find works that need to be fixed
works_to_fix = all_works.exclude(
    status='COMPLETED', work_cycle_status='archived'
).exclude(
    status='ASSIGNED', work_cycle_status='active'
)

fix_count = works_to_fix.count()

print("\n" + "=" * 70)
print(f"WORKS TO BE FIXED: {fix_count}")
print("=" * 70)

if fix_count > 0:
    print("\nThe following status combinations will be changed to ASSIGNED + active:")
    
    fix_combinations = {}
    for work in works_to_fix:
        key = f"{work.status} + {work.work_cycle_status}"
        fix_combinations[key] = fix_combinations.get(key, 0) + 1
    
    for combo, count in sorted(fix_combinations.items()):
        print(f"  🔄 {combo:40} : {count:5} works")
    
    # Ask for confirmation
    print("\n" + "=" * 70)
    response = input(f"\nDo you want to fix {fix_count} works? (yes/no): ").strip().lower()
    
    if response == 'yes':
        print("\n🔧 Fixing works...")
        
        updated_count = works_to_fix.update(
            status='ASSIGNED',
            work_cycle_status='active'
        )
        
        print(f"✅ Successfully updated {updated_count} works!")
        
        # Show final distribution
        print("\n" + "=" * 70)
        print("FINAL STATUS DISTRIBUTION:")
        print("=" * 70)
        
        final_combinations = {}
        for work in WorkSchedule.objects.all():
            key = f"{work.status} + {work.work_cycle_status}"
            final_combinations[key] = final_combinations.get(key, 0) + 1
        
        for combo, count in sorted(final_combinations.items()):
            print(f"  {combo:40} : {count:5} works")
        
        print("\n✅ All works have been normalized!")
        print("\nValid combinations:")
        print("  ✅ ASSIGNED + active      (current/future works)")
        print("  ✅ COMPLETED + archived   (finished works)")
        
    else:
        print("\n❌ Operation cancelled. No changes made.")
else:
    print("\n✅ All works already have valid status combinations!")
    print("   No fixes needed.")

print("\n" + "=" * 70)
print("SCRIPT COMPLETE")
print("=" * 70)
