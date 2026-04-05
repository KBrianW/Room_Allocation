from django.db import models
from django.contrib.auth.models import User


class StudentProfile(models.Model):
    GENDER_CHOICES = [('Male', 'Male'), ('Female', 'Female')]
    COURSE_CHOICES = [
        ('BBIT', 'Bachelor of Business and Information Technology'),
        ('CS', 'Bachelor of Computer Science'),
        ('LAW', 'Bachelor of Laws'),
        ('PROC', 'Bachelor of Procurement'),
        ('IBM', 'International Business Management'),
        ('PEACE', 'Peace and Conflict Studies'),
        ('JOUR', 'Bachelor of Journalism'),
        ('THEO', 'Bachelor of Theology'),
        ('CRIM', 'Bachelor of Criminology'),
        ('PSY', 'Bachelor of Psychology'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    registration_number = models.CharField(max_length=20, unique=True)
    gender = models.CharField(max_length=6, choices=GENDER_CHOICES)
    course = models.CharField(max_length=10, choices=COURSE_CHOICES)
    phone = models.CharField(max_length=15)

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.registration_number})"


class Room(models.Model):
    GENDER_CHOICES = [('Male', 'Male'), ('Female', 'Female')]
    HOSTEL_CHOICES = [
        ('Zanner', 'Zanner Hall'),
        ('Johnson', 'Johnson Hall'),
        ('Cashman', 'Cashman Hall'),
        ('Crawford', 'Crawford Hall'),
    ]
    TYPE_CHOICES = [
        ('regular', 'Regular'),
        ('ensuite', 'Ensuite'),
        ('ensuite_type1', 'Ensuite Type 1'),
    ]
    PRICE_MAP = {
        'regular': 24304,
        'ensuite': 28000,
        'ensuite_type1': 35000,
    }
    TYPE_DESCRIPTIONS = {
        'regular': 'Shared wardrobe, standard beds. Students choose which side of the wardrobe they use.',
        'ensuite': 'Spacious room with private bathroom and toilet inside the room.',
        'ensuite_type1': 'Premium room with TV, ethernet ports, superior bed and wardrobe, plus private bathroom and toilet.',
    }

    room_number = models.IntegerField()
    hostel = models.CharField(max_length=20, choices=HOSTEL_CHOICES)
    room_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='regular')
    gender = models.CharField(max_length=6, choices=GENDER_CHOICES)
    capacity = models.PositiveIntegerField(default=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('room_number', 'hostel')
        ordering = ['hostel', 'room_number']

    @property
    def price(self):
        return self.PRICE_MAP.get(self.room_type, 24304)

    @property
    def description(self):
        return self.TYPE_DESCRIPTIONS.get(self.room_type, '')

    @property
    def current_occupancy(self):
        return self.allocations.filter(is_active=True).count()

    @property
    def available_spaces(self):
        return self.capacity - self.current_occupancy

    @property
    def status(self):
        if self.current_occupancy == 0:
            return 'available'
        elif self.current_occupancy >= self.capacity:
            return 'full'
        return 'partial'

    @property
    def display_name(self):
        return f"{self.hostel} Room {self.room_number}"

    def __str__(self):
        return f"{self.hostel} - Room {self.room_number} ({self.get_room_type_display()})"


class FeeRecord(models.Model):
    STATUS_CHOICES = [
        ('unpaid', 'Unpaid'),
        ('submitted', 'Submitted — Awaiting Verification'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]
    DEPOSIT_AMOUNT = 2500

    student = models.OneToOneField(StudentProfile, on_delete=models.CASCADE, related_name='fee_record')
    deposit_paid = models.BooleanField(default=False)
    deposit_reference = models.CharField(max_length=50, blank=True)
    deposit_status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='unpaid')
    deposit_submitted_at = models.DateTimeField(null=True, blank=True)
    deposit_verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_payments'
    )
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.student} — deposit {self.deposit_status}"


class Application(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='applications')
    preferred_room = models.ForeignKey(
        Room, on_delete=models.SET_NULL, null=True, blank=True, related_name='applications'
    )
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Application by {self.student} — {self.status}"


class Allocation(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='allocations')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='allocations')
    allocated_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='allocations_made'
    )
    allocated_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    auto_allocated = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['student'],
                condition=models.Q(is_active=True),
                name='unique_active_allocation_per_student'
            )
        ]

    @property
    def roommates(self):
        return Allocation.objects.filter(
            room=self.room, is_active=True
        ).exclude(id=self.id)

    def __str__(self):
        return f"{self.student} → {self.room}"


class Notification(models.Model):
    TYPE_CHOICES = [
        ('payment', 'Payment Update'),
        ('allocation', 'Room Allocation'),
        ('application', 'Application Update'),
        ('general', 'General'),
    ]

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=15, choices=TYPE_CHOICES, default='general')
    title = models.CharField(max_length=100)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.type}] {self.title} → {self.student}"