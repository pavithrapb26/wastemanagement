import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import CustomUser

print("=" * 60)
print("CHECKING ALL USERS IN SYSTEM")
print("=" * 60)

users = CustomUser.objects.all()
for user in users:
    print(f"Username: {user.username:15} | Role: {user.role:15} | Name: {user.get_full_name()}")

print("\n" + "=" * 60)
admin_count = CustomUser.objects.filter(role='admin').count()
print(f"Total Admin Users: {admin_count}")
print("=" * 60)

if admin_count == 0:
    print("\n⚠️  WARNING: NO ADMIN USERS FOUND!")
    print("\nYou need to update a user to have role='admin'")
    print("\nExample: To make 'waste' user an admin:")
    print("  python fix_admin.py")
else:
    print("\n✅ Admin users found!")
    admins = CustomUser.objects.filter(role='admin')
    for admin in admins:
        print(f"   - {admin.username} ({admin.get_full_name()})")
