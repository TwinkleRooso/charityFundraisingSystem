from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
import os
from django.conf import settings


# Create your models here.
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    ROLE_CHOICES = (
        ('donor', 'Donor'),
        ('ngo', 'NGO'),
        ('admin', 'Admin'),
    )
    first_name = None
    last_name = None

    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    phone = models.CharField(max_length=15, unique=True, null=True, blank=True)

    status = models.CharField(
        max_length=10,
        choices=[
            ('active', 'Active'),
            ('inactive', 'Inactive'),
            ('blocked', 'Blocked')
        ],
        default='active'
    )

    def __str__(self):
        return self.username

class NGOProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    # Trust details
    trust_name = models.CharField(max_length=255, null=True, blank=True)
    date_of_registration = models.DateField( null=True, blank=True)
    state_of_registration = models.CharField(max_length=100,null=True, blank=True)
    registration_no = models.CharField(max_length=100, null=True, blank=True)

    # Address & description
    registered_office_address = models.TextField(null=True, blank=True)
    organizational_description = models.TextField(null=True, blank=True)

    # Trustee
    managing_trustee_name = models.CharField(max_length=255, null=True, blank=True)

    # Bank details
    bank_name = models.CharField(max_length=255, null=True, blank=True)
    account_holder_name = models.CharField(max_length=255, null=True, blank=True)
    account_number = models.CharField(max_length=50, null=True, blank=True)
    ifsc_code = models.CharField(max_length=20, null=True, blank=True)

    # Document paths (stored as text now)
    trust_deed = models.CharField(max_length=255, null=True, blank=True)
    pan_card = models.CharField(max_length=255, null=True, blank=True)
    certificate_12a = models.CharField(max_length=255, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, null=True)
    verification_status = models.CharField(
        max_length=20,  default='pending'
    )
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return self.trust_name

class DonorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    address = models.TextField()
    first_name = models.CharField(blank=True, max_length=150, verbose_name='first name')
    last_name = models.CharField(blank=True, max_length=150, verbose_name='last name')


    # Donation behavior
    anonymous_allowed = models.BooleanField(default=False)

    VISIBILITY_CHOICES = [
        ('public', 'Public'),
        ('anonymous', 'Anonymous'),
        ('private', 'Private')
    ]
    donation_visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default='public')

    # Notifications
    notify_campaign = models.BooleanField(default=True)
    notify_complaints = models.BooleanField(default=True)

    def __str__(self):
        return self.user.username




class CampaignCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    icon = models.ImageField(
        upload_to='uploads/campaigns/categories/',  # store uploaded images here
        blank=True,
        null=True
    )
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

class Campaign(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('closed', 'Closed'),
        ('blocked', 'Blocked'),
        ('rejected', 'Rejected'),
    ]

    ngo = models.ForeignKey(NGOProfile, on_delete=models.CASCADE, related_name='campaigns')
    title = models.CharField(max_length=150)
    description = models.TextField()
    target_amount = models.DecimalField(max_digits=10, decimal_places=2)
    collected_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    category = models.ForeignKey(
        CampaignCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="campaigns"
    )

    start_date = models.DateField()
    end_date = models.DateField()
    is_urgent = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class CampaignGallery(models.Model):
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name="gallery"
    )
    image = models.ImageField(upload_to="uploads/campaign_gallery/")
    caption = models.CharField(max_length=200, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.campaign.title} Image"
        
class CampaignDocument(models.Model):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=50)
    file = models.FileField(upload_to='uploads/ngo/campaigns/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.document_type

class Donation(models.Model):
    donor = models.ForeignKey(DonorProfile, on_delete=models.CASCADE, related_name='donations')
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='donations')
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    donation_date = models.DateTimeField(auto_now_add=True)

    # 🔹 Payment Method
    payment_method = models.CharField(
        max_length=10,
        choices=[
            ('upi', 'UPI'),
            ('card', 'Card Payment')
        ],
        default='upi'
    )

    # 🔹 Payment Status
    payment_status = models.CharField(
        max_length=10,
        choices=[
            ('success', 'Success'),
            ('failed', 'Failed'),
            ('pending', 'Pending')
        ],
        default='pending'
    )

    # 🔹 UPI
    upi_id = models.CharField(max_length=100, blank=True, null=True
    ,default='0')


    # 🔹 Card Details (FOR DEMO ONLY ⚠️)
    card_number = models.CharField(max_length=16, blank=True, null=True
    ,default='0')
    expiry_date = models.CharField(max_length=5, blank=True, null=True,
    default='0')  # MM/YY
    cvv = models.CharField(max_length=3, blank=True, null=True,
    default='0')

    is_anonymous = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.amount} - {self.campaign.title}"


class CampaignExtensionRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected')
    ]

    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name="extension_requests"
    )

    requested_end_date = models.DateField()
    reason = models.TextField()

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='pending'
    )

    requested_at = models.DateTimeField(auto_now_add=True)

    admin_response = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.campaign.title} - Extension Request"

class BlockchainLedger(models.Model):
    donation = models.OneToOneField(Donation, on_delete=models.CASCADE)
    transaction_hash = models.CharField(max_length=256)
    previous_hash = models.CharField(max_length=256)
    block_timestamp = models.DateTimeField()
    verification_status = models.CharField(max_length=20)


class FundUtilization(models.Model):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE)
    amount_used = models.DecimalField(max_digits=10, decimal_places=2)
    purpose = models.CharField(max_length=255)
    proof_document = models.FileField(
        upload_to=os.path.join( 'uploads', 'proof')
    )

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.campaign.title} - {self.amount_used}"

class Fundutilization_images(models.Model):
    img = models.CharField(max_length=150)
    fund = models.ForeignKey(FundUtilization, on_delete=models.CASCADE)

class Complaint(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE)
    complaint_type = models.CharField(max_length=100)
    description = models.TextField()

    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')

    # Admin → NGO assignment
    is_assigned_to_ngo = models.BooleanField(default=False)
    assigned_ngo = models.ForeignKey('NGOProfile', null=True, blank=True, on_delete=models.SET_NULL)

    # Replies
    admin_reply = models.TextField(blank=True, null=True)
    ngo_reply = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.complaint_type

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    message = models.TextField()
    type = models.CharField(max_length=50)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

def generate_ngo_registration_no():
    today = timezone.now().date()
    yy = str(today.year)[-2:]
    dd = f"{today.day:02d}"
    mm = f"{today.month:02d}"

    today_count = NGOProfile.objects.filter(
        user__date_joined__date=today
    ).count() + 1

    sl = f"{today_count:02d}"

    return f"SHAREIT{yy}{dd}{mm}{sl}"

