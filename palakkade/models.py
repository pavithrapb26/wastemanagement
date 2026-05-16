from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.contrib.auth.models import User
from django.conf import settings


class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('admin','Admin'),
        ('official','Official'),
        ('employee','Employee'),)
    role=models.CharField(max_length=10,choices=ROLE_CHOICES)



class Ward(models.Model):
    gid = models.AutoField(primary_key=True)
    id = models.FloatField(null=True, blank=True)
    idno = models.DecimalField(max_digits=20, decimal_places=0, null=True, blank=True)
    lsgi = models.CharField(max_length=50, null=True, blank=True)
    lsgicode = models.CharField(max_length=20, null=True, blank=True)
    wardno = models.FloatField(null=True, blank=True)
    wardname = models.CharField(max_length=50, null=True, blank=True)
    wardnamema = models.CharField(max_length=150, null=True, blank=True)
    area = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    x = models.DecimalField(max_digits=20, decimal_places=10, null=True, blank=True)
    y = models.DecimalField(max_digits=20, decimal_places=10, null=True, blank=True)
    formstatus = models.CharField(max_length=25, null=True, blank=True)
    # geom = models.MultiPolygonField(srid=4326, null=True, blank=True)

    class Meta:
        db_table = 'palakkade_ward'
        managed = False
    def __str__(self):
        return f"Ward {self.wardno} - {self.wardname}"
    


class Location(models.Model):
    id = models.BigAutoField(primary_key=True)
    wardno=models.ForeignKey(Ward,on_delete=models.CASCADE, db_column="wardno" )
    name=models.CharField(max_length=100)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    cluster = models.ForeignKey(
        "Cluster",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="locations")
    class Meta:
        managed = False
        db_table = 'palakkade_location'
    def __str__(self):
       return f"{self.wardno.name}-{self.name}"



class Cluster(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    idno = models.FloatField(null=True, blank=True)
    lsgi = models.TextField(null=True, blank=True)
    lsgicode = models.TextField(null=True, blank=True)
    wardno = models.IntegerField(null=True, blank=True)
    wardname = models.TextField(null=True, blank=True)
    wardnamema = models.TextField(null=True, blank=True)
    area = models.FloatField(null=True, blank=True)
    x = models.FloatField(null=True, blank=True)
    y = models.FloatField(null=True, blank=True)
    formstatus = models.TextField(null=True, blank=True)
    zone = models.TextField(null=True, blank=True)
    # locations= models.ForeignKey(Location,related_name="clusters", blank=True)
    # employees = models.ForeignKey(Employee, related_name='clusters', blank=True)
    # geom = models.GeometryField(srid=4326, null=True, blank=True)
    class Meta:
        db_table = "palakkade_cluster"
        managed = False 
    def __str__(self):
        return self.name or  f"Cluster-{self.id}"
    




class Employee(models.Model):
    user=models.OneToOneField(CustomUser,on_delete=models.CASCADE)
    official=models.ForeignKey(CustomUser,on_delete=models.SET_NULL, null=True, related_name='official_employees')
    department=models.CharField(max_length=100,blank=True)
    phone=models.CharField(max_length=20,blank=True)
    address=models.TextField(blank=True)
    assigned_cluster = models.ForeignKey(
    Cluster,
    on_delete=models.PROTECT,
    null=True,
    blank=True,
    related_name="employees")
    image=models.ImageField(upload_to='employee_images/',blank=True,null=True)
    class Meta:
        db_table = "palakkade_employee"
        
    def __str__(self):
        return f"Employee: {self.user.username}"
    
    def get_active_work(self):
        """Returns the employee's current active work, if any."""
        return WorkSchedule.objects.filter(employee=self, is_active=True).first()
    
    def has_active_work(self):
        """Returns True if employee has an active work assigned."""
        return WorkSchedule.objects.filter(employee=self, is_active=True).exists()
    
    def is_ready_for_new_work(self):
        """Returns True if employee is ready to receive new work."""
        from django.utils import timezone
        
        active_work = self.get_active_work()
        if active_work is None:
            return True  # No active work
        
        today = timezone.now().date()
        
        # If active work is from TODAY, check if completed
        if active_work.date == today:
            if active_work.status == 'COMPLETED':
                return True  # Today's work completed
            else:
                return False  # Today's work still pending
        
        # If active work is from PREVIOUS days
        else:
            # Old work that's not completed - check if it was completed
            if active_work.status == 'COMPLETED':
                return True  # Old work was completed
            else:
                return False  # Old work NOT completed - keep it active, don't assign new



class Official(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    designation = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    class Meta:
        db_table = "palakkade_official"
        managed = False 
    def __str__(self):
        return f"Official: {self.user.username}"




class SLandmark(models.Model):
    gid = models.AutoField(primary_key=True)
    id = models.FloatField(blank=True, null=True)
    idno = models.DecimalField(max_digits=65535, decimal_places=65535, blank=True, null=True)
    lsgi = models.CharField(max_length=50, blank=True, null=True)
    lsgicode = models.CharField(max_length=20, blank=True, null=True)
    name = models.CharField(max_length=150, blank=True, null=True)
    namemal = models.CharField(max_length=250, blank=True, null=True)
    own = models.CharField(max_length=50, blank=True, null=True)
    ownmal = models.CharField(max_length=100, blank=True, null=True)
    owncode = models.CharField(max_length=20, blank=True, null=True)
    cat = models.CharField(max_length=50, blank=True, null=True)
    catcode = models.CharField(max_length=20, blank=True, null=True)
    catmal = models.CharField(max_length=200, blank=True, null=True)
    subcat = models.CharField(max_length=50, blank=True, null=True)
    subcatcode = models.CharField(max_length=50, blank=True, null=True)
    subcatmal = models.CharField(max_length=200, blank=True, null=True)
    type = models.CharField(max_length=50, blank=True, null=True)
    typemal = models.CharField(max_length=200, blank=True, null=True)
    place = models.CharField(max_length=50, blank=True, null=True)
    placemal = models.CharField(max_length=150, blank=True, null=True)
    rdid = models.CharField(max_length=20, blank=True, null=True)
    wardno = models.DecimalField(max_digits=65535, decimal_places=65535, blank=True, null=True)
    formid = models.DecimalField(max_digits=65535, decimal_places=65535, blank=True, null=True)
    x = models.DecimalField(max_digits=65535, decimal_places=65535, blank=True, null=True)
    y = models.DecimalField(max_digits=65535, decimal_places=65535, blank=True, null=True)
    photo = models.CharField(max_length=50, blank=True, null=True)
    formstatus = models.CharField(max_length=25, blank=True, null=True)
    asrid = models.CharField(max_length=50, blank=True, null=True)
    side = models.CharField(max_length=50, blank=True, null=True)
    waypointno = models.CharField(max_length=20, blank=True, null=True)
    date = models.DateField(blank=True, null=True)
    postno = models.CharField(max_length=50, blank=True, null=True)
    maincat = models.CharField(max_length=254, blank=True, null=True)
    mcatcode = models.FloatField(blank=True, null=True)
    tt = models.CharField(max_length=50, blank=True, null=True)
    bucat = models.CharField(max_length=254, blank=True, null=True)
    bucatoth = models.CharField(max_length=254, blank=True, null=True)
    remarks = models.CharField(max_length=50, blank=True, null=True)
    type1 = models.CharField(max_length=200, blank=True, null=True)
    type1code = models.CharField(max_length=20, blank=True, null=True)
    ftypecode = models.CharField(max_length=10, blank=True, null=True)
    maincatmal = models.CharField(max_length=254, blank=True, null=True)
    typecode = models.CharField(max_length=50, blank=True, null=True)
    # geom = models.TextField(blank=True, null=True)  # This field type is a guess.
    cluster = models.ForeignKey(Cluster,on_delete=models.SET_NULL,null=True,blank=True,db_column='cluster_id')
    
    class Meta:
        managed = False
        db_table = 's_landmark'



class WorkSchedule(models.Model):
    official=models.ForeignKey(Official,on_delete=models.CASCADE)
    employee = models.ForeignKey(Employee,on_delete=models.SET_NULL,null=True,blank=True)
    date=models.DateField(null=True,blank=True)
    cluster = models.ForeignKey(Cluster, on_delete=models.SET_NULL, null=True)
    task_type = models.CharField(
        max_length=50, 
        choices=[
            ('general', 'General Work'),
            ('road_sweeping_main', 'Road Sweeping (Main Roads)'),
            ('road_sweeping_small', 'Road Sweeping (Small Roads)'),
            ('footpath_cleaning', 'Footpath Cleaning'),
            ('bus_stand_cleaning', 'Bus Stand Cleaning'),
            ('market_area_cleaning', 'Market Area Cleaning'),
            ('junction_cleaning', 'Junction Cleaning'),
            ('beach_cleaning', 'Beach Cleaning'),
            ('park_cleaning', 'Park Cleaning'),
            ('public_ground_cleaning', 'Public Ground Cleaning'),
        ],
        default='general'
    )
    priority = models.CharField(max_length=20, choices=[('low','Low'),('medium','Medium'),('high','High')], default='medium')
    reassigned_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='reassigned_tasks')
    reassigned_at = models.DateTimeField(null=True, blank=True)
    immutable = models.BooleanField(default=True)
    landmark = models.ForeignKey(SLandmark,on_delete=models.CASCADE,db_column='gid',to_field='gid',null=True,blank=True)
    is_auto_generated = models.BooleanField(default=False)
    is_finalized = models.BooleanField(default=False)
    estimated_minutes = models.PositiveIntegerField(default=45)
    status=models.CharField(
    max_length=20,
    choices=[
        ('pending','Pending'),
        ('ASSIGNED', 'Assigned'),
        ('COMPLETED', 'Completed'),
        ('BLOCKED', 'Blocked')
    ],default='PEDNING  ')
    description=models.TextField(default="general task")
    completion_status=models.CharField(
        max_length=20,
        choices=[
            ('pending','Pending'), 
            ('submitted','Submission Pending'),
            ('verified','Verified'),
             ('flagged', 'Flagged'),
        ],
        default='pending')
    submitted_at=models.DateTimeField(null=True,blank=True)
    work_cycle_status = models.CharField(
    max_length=20,
    choices=[
        ('active', 'Active'),       # assigned but not finished
        ('completed', 'Completed'), # finished by employee
        ('archived', 'Archived'),   # closed permanently
    ],
    default='active'
)
    work_type = models.CharField(
        max_length=20,
        choices=[
            ('routine', 'Routine Work'),
            ('special', 'Special Work'),
        ],
        default='routine'
    )
    is_active = models.BooleanField(
        default=True,
        help_text="True if this is the employee's current active work. Only one work can be active per employee."
    )


    class Meta:
        db_table = "palakkade_workschedule"
        constraints = [models.UniqueConstraint(fields=["landmark"],name="unique_landmark_task")]
        # managed= False
        # unique_together = ("landmark")
    def __str__(self):
        return f"{self.date} - {self.employee} - {self.landmark}"




class Attendance(models.Model):
    employee = models.ForeignKey(Employee,on_delete=models.CASCADE)
    work_schedule = models.ForeignKey(WorkSchedule,on_delete=models.CASCADE, null=True, blank=True)
    check_in = models.DateTimeField(null=True,blank=True)
    check_out = models.DateTimeField(null=True,blank=True)
    photo = models.ImageField(upload_to='attendance_photos/')
    photo_out = models.ImageField(upload_to='attendance_photos/')  
    latitude = models.FloatField(null=True,blank=True)
    longitude = models.FloatField(null=True,blank=True)
    timestamp=models.DateTimeField(default=timezone.now)
    date = models.DateField(default=timezone.now) 
    status = models.CharField(max_length=20, default='PRESENT', choices=[
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
        ('LEAVE', 'Leave')
    ]) 
    class Meta:
        db_table = "palakkade_attendance"
        # managed = False 
        unique_together = ('employee','date') 

        




class EmployeeMessage(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    message = models.TextField()
    image = models.ImageField(upload_to='messages/', null=True, blank=True)
    is_read = models.BooleanField(default=False)
    sent_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "palakkade_employeemessage"
        managed = False 
    def __str__(self):
        return f"Message to {self.employee.user.username} on {self.sent_at.strftime('%Y-%m-%d')}"
 


class Grievance(models.Model):
    complaint_id = models.CharField(max_length=20, unique=True, null=True, blank=True)
    full_name = models.CharField(max_length=200, null=True, blank=True)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField()
    ward_number = models.IntegerField(null=True, blank=True)
    category = models.CharField(max_length=100)
    subcategory = models.CharField(max_length=100, blank=True, null=True)
    description = models.TextField()
    image = models.ImageField(upload_to="grievance_images/", blank=True, null=True)
    video = models.FileField(upload_to="grievance_videos/", blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)
    location_fk = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True)
    cluster_fk = models.ForeignKey(Cluster, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        db_table = "palakkade_grievance"
        managed = True
    def __str__(self):
        return f"{self.full_name} - {self.category} / {self.subcategory}"
    



class TaskHistory(models.Model):
    task = models.ForeignKey(WorkSchedule, on_delete=models.CASCADE, related_name='history')
    status = models.CharField(max_length=20)
    updated_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    class Meta:
        db_table = "palakkade_taskhistory"
        managed = False



class Service(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icon = models.ImageField(upload_to='service_icons/', null=True, blank=True)
    active = models.BooleanField(default=True)
    class Meta:
        db_table = "palakkade_service"
        managed = False 




class WorkSubmission(models.Model):
    STATUS_CHOICES = [('SUBMITTED','Submitted'),('VERIFIED','Verified'),('REJECTED','Rejected'),('IN_PROGRESS','In Progress')]
    employee = models.ForeignKey(Employee,on_delete=models.CASCADE,related_name='work_submissions')
    work_schedule = models.OneToOneField(WorkSchedule,on_delete=models.CASCADE,related_name='submission')
    before_image = models.ImageField(upload_to='work_submissions/before/')
    after_image = models.ImageField(upload_to='work_submissions/after/')
    latitude = models.DecimalField(max_digits=9,decimal_places=6)
    longitude = models.DecimalField(max_digits=9,decimal_places=6)
    remarks = models.TextField(blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20,choices=STATUS_CHOICES,default='SUBMITTED')
    verified_by = models.ForeignKey(Official,on_delete=models.SET_NULL,null=True,blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    description = models.TextField(blank=True)
    def __str__(self):
        return f"{self.employee} - {self.work_schedule.date} - {self.status}"


# Register Special Work Models
from .models_special import SpecialWork, SpecialWorkSubmission
