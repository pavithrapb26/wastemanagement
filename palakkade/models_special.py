from django.db import models
from .models import Employee, Official, SLandmark, Cluster

class SpecialWork(models.Model):
    priority_choices = [('low','Low'),('medium','Medium'),('high','High')]
    status_choices = [
        ('ASSIGNED', 'Assigned'),
        ('IN_PROGRESS', 'In Progress'),
        ('SUBMITTED', 'Waiting for Verification'),
        ('VERIFIED', 'Verified'),
        ('REJECTED', 'Rejected'),
    ]
    
    official = models.ForeignKey(Official, on_delete=models.CASCADE, related_name='assigned_special_works')
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='special_tasks')
    description = models.TextField()
    date = models.DateField()
    task_type = models.CharField(max_length=100, default='Special Task')
    priority = models.CharField(max_length=20, choices=priority_choices, default='medium')
    status = models.CharField(max_length=20, choices=status_choices, default='ASSIGNED')
    
    # Locations
    landmark = models.ForeignKey(SLandmark, on_delete=models.SET_NULL, null=True, blank=True)
    cluster = models.ForeignKey(Cluster, on_delete=models.SET_NULL, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'palakkade_specialwork'

    def __str__(self):
        return f"Special: {self.employee.user.username} - {self.task_type}"

class SpecialWorkSubmission(models.Model):
    special_work = models.OneToOneField(SpecialWork, on_delete=models.CASCADE, related_name='submission')
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    before_image = models.ImageField(upload_to='special_work/before/')
    after_image = models.ImageField(upload_to='special_work/after/')
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    description = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    
    # Official who verified it
    verified_by = models.ForeignKey(Official, on_delete=models.SET_NULL, null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = 'palakkade_specialworksubmission'

    def __str__(self):
        return f"Submission: {self.special_work.task_type} by {self.employee.user.username}"
