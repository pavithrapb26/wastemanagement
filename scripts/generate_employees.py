import os
import django
import sys
import random

# Add project root to path
sys.path.append('c:/pavithra/django project/palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import CustomUser, Official, Employee, Cluster

def run():
    print("Generating random employees...")

    # 1. Names List
    first_names = [
        "Aarav", "Vihaan", "Aditya", "Arjun", "Sai", "Reyansh", "Krishna", "Ishaan", "Shaurya", "Atharva",
        "Anya", "Diya", "Myra", "Ananya", "Aadhya", "Pari", "Saanvi", "Kiara", "Fatima", "Riya",
        "Rahul", "Rohan", "Vikram", "Suresh", "Ramesh", "Priya", "Sneha", "Anjali", "Kavya", "Lakshmi"
    ]
    last_names = [
        "Kumar", "Singh", "Sharma", "Patel", "Nair", "Menon", "Pillai", "Varma", "Reddy", "Iyer",
        "Gupta", "Das", "Rao", "Jain", "Mehta", "Chopra", "Desai", "Joshi", "Bhat", "Acharya"
    ]

    # 2. Get Officers
    officers = list(Official.objects.filter(designation='Officer'))
    if not officers:
        print("Error: No officers found. Please run setup_users.py first.")
        return

    # 3. Get Clusters (Create dummy if none)
    clusters = list(Cluster.objects.all())
    if not clusters:
        print("Creating dummy clusters...")
        for i in range(1, 4):
            c = Cluster.objects.create(name=f"Cluster {i}", wardno=10+i)
            clusters.append(c)

    # 4. Create Employees
    count = 0
    total_to_create = 25

    for i in range(total_to_create):
        fname = random.choice(first_names)
        lname = random.choice(last_names)
        username = f"emp{random.randint(1000, 9999)}"
        
        # Ensure unique username
        while CustomUser.objects.filter(username=username).exists():
            username = f"emp{random.randint(1000, 9999)}"

        # Round Robin Assignment
        assigned_officer = officers[i % len(officers)]
        assigned_cluster = clusters[i % len(clusters)]

        # Create User
        user = CustomUser.objects.create_user(
            username=username,
            password='password123',
            first_name=fname,
            last_name=lname,
            role='employee',
            email=f"{username}@example.com"
        )

        # Create Employee Profile
        Employee.objects.create(
            user=user,
            official=assigned_officer.user, # Assign PERMANENT officer
            assigned_cluster=assigned_cluster,
            department="Sanitation",
            phone=f"98{random.randint(10000000, 99999999)}",
            address=f"House No {random.randint(1, 100)}, {assigned_cluster.name}, Palakkad"
        )
        
        print(f"Created {fname} {lname} ({username}) -> Assigned to {assigned_officer.user.username}")
        count += 1

    print(f"\nSuccessfully created {count} new employees with random names.")

if __name__ == '__main__':
    run()
