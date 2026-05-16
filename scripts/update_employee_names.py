import os
import django
import sys
import random

# Add project root to path
sys.path.append('c:/pavithra/django project/palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import CustomUser, Employee

def run():
    print("Updating existing employees with missing names...")

    first_names = [
        "Aarav", "Vihaan", "Aditya", "Arjun", "Sai", "Reyansh", "Krishna", "Ishaan", "Shaurya", "Atharva",
        "Anya", "Diya", "Myra", "Ananya", "Aadhya", "Pari", "Saanvi", "Kiara", "Fatima", "Riya",
        "Rahul", "Rohan", "Vikram", "Suresh", "Ramesh", "Priya", "Sneha", "Anjali", "Kavya", "Lakshmi"
    ]
    last_names = [
        "Kumar", "Singh", "Sharma", "Patel", "Nair", "Menon", "Pillai", "Varma", "Reddy", "Iyer",
        "Gupta", "Das", "Rao", "Jain", "Mehta", "Chopra", "Desai", "Joshi", "Bhat", "Acharya"
    ]

    # Find users with role 'employee' who have empty first_name or last_name
    users_to_update = CustomUser.objects.filter(role='employee').filter(
        models.Q(first_name='') | models.Q(last_name='')
    )
    
    count = 0
    for user in users_to_update:
        fname = random.choice(first_names)
        lname = random.choice(last_names)
        
        user.first_name = fname
        user.last_name = lname
        user.save()
        
        print(f"Updated User {user.username}: {fname} {lname}")
        count += 1

    print(f"\nSuccessfully updated names for {count} existing employees.")

if __name__ == '__main__':
    from django.db import models
    run()
