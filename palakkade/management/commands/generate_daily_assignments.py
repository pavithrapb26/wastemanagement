


# # from django.core.management.base import BaseCommand
# # from django.utils import timezone
# # from django.db import transaction
# # from palakkade.models import Cluster, Employee, WorkSchedule, SLandmark,Official
# # from palakkade.models import Official
# # from decimal import Decimal



# # class Command(BaseCommand):
# #     help = "Generate cluster-wise daily work assignments (PREVIEW MODE)"

# #     def handle(self, *args, **kwargs):
# #         today = timezone.now().date()
# #         self.stdout.write(f"🗓 Generating assignments for {today}")

# #         official = Official.objects.filter(user__role='official').first()
# #         if not official:
# #             self.stderr.write("❌ No official found. Cannot generate assignments.")
# #             return

# #         with transaction.atomic():
# #             # Remove existing system-generated preview tasks
# #             WorkSchedule.objects.filter(
# #                 date=today,
# #                 is_auto_generated=True,
# #                 is_finalized=False
# #             ).delete()

# #             for cluster in Cluster.objects.all():
# #                 # Get landmarks assigned to this cluster
# #                 # landmarks = SLandmark.objects.filter(wardno=cluster.wardno)

# #                 landmarks = SLandmark.objects.filter()
                

# #                 if not landmarks.exists():
# #                     self.stdout.write(f"⚠ No landmarks for cluster {cluster}")
# #                     continue

# #                 # Employees mapped to this cluster
# #                 employees = Employee.objects.filter(assigned_cluster=cluster)
# #                 if not employees.exists():
# #                     self.stdout.write(f"⚠ No employees for cluster {cluster}")
# #                     continue

# #                 emp_list = list(employees)
# #                 emp_index = 0

# #                 for landmark in landmarks:
# #                     employee = emp_list[emp_index % len(emp_list)]
# #                     emp_index += 1

                  
# #                     WorkSchedule.objects.create(
# #                         official=official,  
# #                         employee=employee,  
# #                         cluster=cluster,
# #                         landmark=landmark,
# #                         date=today,
# #                         description="Auto-assigned system task",
# #                         estimated_minutes=45,
# #                         is_auto_generated=True,
# #                         is_finalized=False,
# #                         immutable=True
# #                     )

# #         self.stdout.write(self.style.SUCCESS("✔ Preview assignments generated"))


# from django.core.management.base import BaseCommand
# from django.utils import timezone
# from palakkade.models import (
#     WorkSchedule,
#     Employee,
#     Official,
#     SLandmark,
#     Cluster,
# )


# class Command(BaseCommand):
#     help = "Generate daily work assignments (one task per employee)"

#     def handle(self, *args, **options):
#         today = timezone.now().date()
#         self.stdout.write(f"🗓 Generating assignments for {today}")

#         official = Official.objects.first()
#         if not official:
#             self.stderr.write("❌ No official found")
#             return

#         employees = Employee.objects.all()
#         if not employees.exists():
#             self.stderr.write("❌ No employees found")
#             return

#         # 🔑 CRITICAL PART — exclude already used landmarks
#         used_landmark_ids = WorkSchedule.objects.values_list(
#             "landmark_id", flat=True
#         )

#         available_landmarks = list(
#             SLandmark.objects.exclude(gid__in=used_landmark_ids)
#         )

#         if not available_landmarks:
#             self.stdout.write("⚠ No unassigned landmarks left")
#             return

#         for employee in employees:

#             # ✅ One work per employee per day
#             if WorkSchedule.objects.filter(employee=employee, date=today).exists():
#                 continue

#             if not available_landmarks:
#                 self.stdout.write("⚠ Landmarks exhausted")
#                 break

#             landmark = available_landmarks.pop(0)

#             WorkSchedule.objects.create(
#                 official=official,
#                 employee=employee,
#                 date=today,
#                 cluster=employee.cluster,
#                 landmark=landmark,
#                 description="Auto-assigned system task",
#                 is_auto_generated=True,
#                 is_finalized=False,
#                 immutable=True,
#                 status="scheduled",
#             )

#             self.stdout.write(
#                 f"✔ Assigned landmark {landmark.gid} to {employee}"
#             )



from django.core.management.base import BaseCommand
from django.utils import timezone
from palakkade.models import Official
from palakkade.services.auto_assignment import generate_daily_assignments

class Command(BaseCommand):
    help = "Generate daily work assignments (one task per employee per day)"

    def handle(self, *args, **options):
        today = timezone.now().date()
        self.stdout.write(f"🗓 Generating assignments for {today}")

        official = Official.objects.first()
        if not official:
            self.stderr.write("❌ No official found. Cannot generate assignments.")
            return

        count = generate_daily_assignments(official)
        if count:
            self.stdout.write(self.style.SUCCESS(f"✔ Assignments generated: {count}"))
        else:
            self.stdout.write("⚠ No unassigned landmarks left or no employees available")
