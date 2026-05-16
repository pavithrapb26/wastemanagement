import os
import django
import sys

# Add project root to path
sys.path.append('c:/pavithra/django project/palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import CustomUser, Official, Employee

def create_user(username, password, role, designation, email=""):
    user, created = CustomUser.objects.get_or_create(username=username, defaults={'email': email})
    if created:
        user.set_password(password)
        user.role = role
        user.save()
        print(f"Created user: {username}")
    else:
        print(f"User {username} already exists")
    
    # Create Official profile if role is official
    if role == 'official':
        official, off_created = Official.objects.get_or_create(user=user)
        official.designation = designation
        official.save()
        print(f"Updated Official profile for {username} as {designation}")
    
    return user

def run():
    print("Setting up hierarchy...")
    
    # 1. Chief Officer
    chief = create_user('chief_officer', 'password123', 'official', 'Chief Officer')
    
    # 2. Health Inspector
    hi = create_user('health_inspector', 'password123', 'official', 'Health Inspector')
    
    # 3. Officers
    off1 = create_user('officer1', 'password123', 'official', 'Officer')
    off2 = create_user('officer2', 'password123', 'official', 'Officer')
    off3 = create_user('officer3', 'password123', 'official', 'Officer')
    
    # 4. Distribute Employees
    employees = list(Employee.objects.all())
    count = len(employees)
    print(f"Found {count} employees. Distributing...")
    
    # Chunking
    chunk_size = count // 3
    # remainder = count % 3
    
    # Assign to Officer 1
    for emp in employees[:chunk_size]:
        emp.official = off1
        emp.save()
    
    # Assign to Officer 2
    for emp in employees[chunk_size:2*chunk_size]:
        emp.official = off2
        emp.save()
        
    # Assign to Officer 3
    for emp in employees[2*chunk_size:]:
        emp.official = off3
        emp.save()
        
    print("Employees assigned successfully.")
    
    # Verify assignment
    print(f"Officer 1 Employees: {Employee.objects.filter(official=off1).count()}")
    print(f"Officer 2 Employees: {Employee.objects.filter(official=off2).count()}")
    print(f"Officer 3 Employees: {Employee.objects.filter(official=off3).count()}")
    print("Done.")

if __name__ == '__main__':
    run()
