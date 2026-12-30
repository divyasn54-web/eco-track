from django.db import models
from django.contrib.auth.models import User


class PollutionReport(models.Model):

    POLLUTION_TYPES = [
        ('air', 'Air Pollution'),
        ('water', 'Water Pollution'),
        ('soil', 'Soil Pollution'),
        ('noise', 'Noise Pollution'),
        ('plastic', 'Plastic Waste'),
        ('chemical', 'Chemical Hazard'),
        ('other', 'Other'),
    ]

    SEVERITY_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    location = models.CharField(max_length=255)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    pollution_type = models.CharField(max_length=20, choices=POLLUTION_TYPES)
    severity = models.CharField(max_length=10, choices=SEVERITY_LEVELS, default='medium')

    description = models.TextField()

    image = models.ImageField(upload_to='pollution_reports/', blank=True, null=True)

    date_reported = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    is_verified = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date_reported']

    def __str__(self):
        return f"{self.get_pollution_type_display()} - {self.location}"


class CleanupChallenge(models.Model):

    VERIFICATION_STATUS = [
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]

    initial_report = models.ForeignKey(
        PollutionReport,
        on_delete=models.CASCADE,
        related_name='cleanups'
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='cleanup_challenges'
    )

    before_photo = models.ImageField(upload_to='cleanups/before/')
    after_photo = models.ImageField(upload_to='cleanups/after/')

    completion_date = models.DateField()

    improvement_note = models.TextField(blank=True)

    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_STATUS,
        default='pending'
    )

    submitted_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-submitted_at']

    def __str__(self):
        return f"Cleanup by {self.user.username}"


class Volunteer(models.Model):

    VOLUNTEER_TYPES = [
        ('community_organizer', 'Community Organizer'),
        ('cleanup_coordinator', 'Cleanup Coordinator'),
        ('awareness_educator', 'Awareness Educator'),
        ('field_worker', 'Field Worker'),
        ('researcher', 'Environmental Researcher'),
        ('other', 'Other'),
    ]

    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)

    volunteer_type = models.CharField(max_length=50, choices=VOLUNTEER_TYPES)

    organization = models.CharField(max_length=255)
    location = models.CharField(max_length=255)

    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    description = models.TextField(blank=True)

    profile_image = models.ImageField(upload_to='volunteers/', blank=True, null=True)

    experience_years = models.IntegerField(default=0)

    is_active = models.BooleanField(default=True)

    joined_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-joined_date']

    def __str__(self):
        return self.name


class GovernmentOfficial(models.Model):

    DEPARTMENT_TYPES = [
        ('environmental_protection', 'Environmental Protection'),
        ('public_health', 'Public Health'),
        ('urban_development', 'Urban Development'),
        ('pollution_control', 'Pollution Control Board'),
        ('waste_management', 'Waste Management'),
        ('environmental_science', 'Environmental Science'),
        ('policy_making', 'Policy Making'),
        ('other', 'Other'),
    ]

    name = models.CharField(max_length=255)
    position = models.CharField(max_length=255)

    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)

    department = models.CharField(max_length=100, choices=DEPARTMENT_TYPES)

    office_location = models.CharField(max_length=255)

    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    jurisdiction_area = models.CharField(max_length=255)

    description = models.TextField(blank=True)

    profile_image = models.ImageField(upload_to='government/', blank=True, null=True)

    designation_date = models.DateField(null=True, blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['department']

    def __str__(self):
        return f"{self.name} ({self.position})"


class Event(models.Model):

    title = models.CharField(max_length=255)
    description = models.TextField()

    location = models.CharField(max_length=255)

    date = models.DateField()

    start_time = models.TimeField(blank=True, null=True)
    end_time = models.TimeField(blank=True, null=True)

    organizer_name = models.CharField(max_length=255, blank=True)
    organizer_contact = models.CharField(max_length=255, blank=True)

    rsvp_url = models.URLField(blank=True)

    image = models.ImageField(upload_to='events/', blank=True, null=True)

    tags = models.CharField(max_length=255, blank=True)

    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return self.title


class RSVP(models.Model):

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='rsvps')

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)

    ip_address = models.CharField(max_length=45, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"RSVP for {self.event.title}"


class EcoProduct(models.Model):

    CATEGORY_CHOICES = [
        ('clothing', 'Eco Clothing'),
        ('home', 'Home & Garden'),
        ('personal', 'Personal Care'),
        ('food', 'Organic Food'),
        ('accessories', 'Accessories'),
        ('other', 'Other'),
    ]

    name = models.CharField(max_length=255)

    description = models.TextField()

    price = models.DecimalField(max_digits=10, decimal_places=2)

    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)

    image = models.ImageField(upload_to='eco_products/', blank=True, null=True)

    stock_quantity = models.IntegerField(default=0)

    is_available = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} (₹{self.price})"




class EcoOrder(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    PAYMENT_METHODS = [
        ('cod', 'Cash on Delivery'),
        ('online', 'Online Payment'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)

    product = models.ForeignKey(EcoProduct, on_delete=models.CASCADE)

    quantity = models.IntegerField(default=1)

    total_price = models.DecimalField(max_digits=10, decimal_places=2)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    shipping_address = models.TextField()

    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cod')

    transaction_id = models.CharField(max_length=255, blank=True)

    order_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-order_date']

    def __str__(self):
        return f"Order by {self.user.username}"


class Donation(models.Model):

    PAYMENT_METHODS = [
        ('upi', 'UPI'),
        ('card', 'Debit/Credit Card'),
        ('netbanking', 'NetBanking'),
        ('cod', 'Other'),
    ]

    STATUS_CHOICES = [
        ('initiated', 'Initiated'),
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    # Donor information
    donor_name = models.CharField(max_length=255, blank=True)
    donor_email = models.EmailField()
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, help_text="Auto-filled if user is logged in")
    
    # Donation details
    amount = models.DecimalField(max_digits=12, decimal_places=2, help_text="Donation amount in ₹")
    
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='upi')

    gateway_order_id = models.CharField(max_length=255, blank=True, help_text="Razorpay order ID")

    transaction_id = models.CharField(max_length=255, blank=True, help_text="Verified Razorpay payment ID")
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='initiated')
    
    is_anonymous = models.BooleanField(default=False, help_text="Hide donor's name in public displays")
    
    message = models.TextField(blank=True, help_text="Optional message from donor")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        donor = "Anonymous" if self.is_anonymous else (self.donor_name or self.donor_email)
        return f"₹{self.amount} donation by {donor}"
    
    @property
    def donor_display_name(self):
        """Return appropriate name to display based on anonymity"""
        if self.is_anonymous:
            return "Anonymous Donor"
        return self.donor_name or self.donor_email