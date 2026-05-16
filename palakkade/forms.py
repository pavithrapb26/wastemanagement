# forms.py
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Employee
from .models import CustomUser
from .models import WorkSchedule, Employee, Location
from django import forms
from .models import EmployeeMessage


class EmployeeUserCreationForm(UserCreationForm):
    class Meta:
        model=CustomUser  # or your CustomUser
        fields=['username','first_name','last_name','email','role']

class EmployeeProfileForm(forms.ModelForm):
    class Meta:
        model=Employee
        fields=['department','phone','address','image', 'assigned_cluster', 'official']

class AssignWorkForm(forms.ModelForm):
    class Meta:
        model = WorkSchedule
        fields = ['employee', 'date', 'landmark', 'cluster', 'task_type', 'priority', 'description']
        widgets = {
            'date': forms.SelectDateWidget(),
            'description': forms.Textarea(attrs={'rows': 3}),
        }


# class EmployeeMessageForm(forms.ModelForm):
#     class Meta:
#         model = EmployeeMessage
#         fields = ['message', 'image']

class EmployeeMessageForm(forms.ModelForm):
    class Meta:
        model = EmployeeMessage
        fields = ['message', 'image']
        widgets = {
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }