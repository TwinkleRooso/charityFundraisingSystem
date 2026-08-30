import os,hashlib,json
from .models import *
from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect
from django.contrib.auth import logout
from django.db.models import Sum, Count, Max
from django.template.loader import get_template
from django.shortcuts import render, redirect,get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import FileSystemStorage
from django.contrib.auth import authenticate, login as auth_login
from django.utils import timezone
from django.db.models.functions import TruncMonth
from collections import OrderedDict
from xhtml2pdf import pisa
from django.http import HttpResponse
from datetime import date





# ----------------------------------------------
#------------ Common functions -----------------
# ----------------------------------------------
def add_admin(request):
    if not User.objects.filter(username='malik@123').exists():
        User.objects.create_user(
            username='malik@123',   
            email='malik@gmail.com',
            password='malik@123',
            role='admin',
            phone='9645345679',
            status='active',
            is_superuser=True,
            is_active=True,
        )
    return HttpResponse("Admin user created ")

from django.http import JsonResponse
from .models import User, NGOProfile

def check_email(request):
    email = request.GET.get("email")
    exists = User.objects.filter(email=email).exists()
    return JsonResponse({"exists": exists})


def check_username(request):
    username = request.GET.get("username")
    exists = User.objects.filter(username=username).exists()
    return JsonResponse({"exists": exists})


def check_trust_name(request):
    name = request.GET.get("trust_name")
    exists = NGOProfile.objects.filter(name=name).exists()
    return JsonResponse({"exists": exists})

def check_phone(request):
    phone = request.GET.get("phone")

    exists = User.objects.filter(phone=phone).exists()

    return JsonResponse({
        "exists": exists
    })


def home(request):
    

    campaigns = CampaignDocument.objects.select_related('campaign')

    categories = CampaignCategory.objects.filter(is_active=True)

    # Gallery images (for homepage)
    gallery = CampaignGallery.objects.select_related(
        'campaign',
        'campaign__category'
    )

    # Attach progress
    for doc in campaigns:
        camp = doc.campaign
        if camp.target_amount > 0:
            camp.progress = int((camp.collected_amount / camp.target_amount) * 100)
        else:
            camp.progress = 0

        if camp.progress > 100:
            camp.progress = 100

    latest_donations = (
        Donation.objects
        .values(
            "donor_id",
            "donor__first_name",
            "donor__last_name",
            "campaign_id",
            "campaign__title",
            "donor__anonymous_allowed"
        )
        .annotate(
            total_amount=Sum("amount"),
            last_donation=Max("donation_date")
        )
        .order_by("-last_donation")[:6]
    )

    context = {
        'campaign': campaigns,
        'latest_donations': latest_donations,
        'categories': categories,
        'gallery': gallery   # ✅ THIS IS REQUIRED
    }

    if request.session.get('role') == 'donor':
        return render(request, 'donor/index.html', context)

    return render(request, 'home/index.html', context)

def add_to_blockchain(donation):
    # Prevent duplicate block
    if BlockchainLedger.objects.filter(donation=donation).exists():
        return

    # Get previous block
    last_block = BlockchainLedger.objects.order_by('-id').first()
    previous_hash = last_block.transaction_hash if last_block else "0"

    raw = f"{previous_hash}{donation.id}{donation.amount}{donation.campaign.id}{donation.donation_date}"

    hash_value = hashlib.sha256(raw.encode()).hexdigest()

    

    BlockchainLedger.objects.create(
        donation=donation,
        previous_hash=previous_hash,
        transaction_hash=hash_value,
        block_timestamp=timezone.now(),
        verification_status="verified"
    )



def update_extension_status(request):

    if request.method == "POST":

        request_id = request.POST.get("request_id")
        action = request.POST.get("action")
        reason = request.POST.get("rejection_reason")

        extension = CampaignExtensionRequest.objects.get(id=request_id)
        campaign = extension.campaign
        ngo_user = campaign.ngo.user   # user to notify

        if action == "approve":
            extension.status = "approved"

            # Update campaign end date
            campaign.end_date = extension.requested_end_date
            campaign.save()

            # -----------------------------
            # APPROVAL NOTIFICATION
            # -----------------------------
            Notification.objects.create(
                user=ngo_user,
                title="Campaign Extension Approved",
                message=f"Your request to extend '{campaign.title}' has been approved. New end date: {extension.requested_end_date}.",
                type="campaign_extension"
            )

        elif action == "reject":
            extension.status = "rejected"
            extension.admin_response = reason

            # -----------------------------
            # REJECTION NOTIFICATION
            # -----------------------------
            Notification.objects.create(
                user=ngo_user,
                title="Campaign Extension Rejected",
                message=f"Your request to extend '{campaign.title}' was rejected. Reason: {reason}",
                type="campaign_extension"
            )

        extension.save()

    return redirect("admin_extension_requests")

def admin_extension_requests(request):

    admin_id = request.session.get("log_id")

    # Mark notification as read
    Notification.objects.filter(
        user_id=admin_id,
        type="campaign_extension",
        is_read=False
    ).update(is_read=True)

    requests = CampaignExtensionRequest.objects.select_related(
        "campaign", "campaign__ngo"
    ).order_by("-id")

    return render(request, "admin/admin_extension_requests.html", {
        "requests": requests
    })
    

def ngo_dashboard(request):

    if request.session.get('role') == 'ngo':

        ngo_id = request.session.get('log_id')

        users = User.objects.filter(role='donor', status='active').count()

        campaigns = Campaign.objects.filter(
            ngo__user__id=ngo_id
        ).count()

        complaint = Complaint.objects.filter(
            campaign__ngo__user__id=ngo_id
        ).count()

        total_donations = Donation.objects.filter(
            campaign__ngo__user__id=ngo_id,
            payment_status='success'
        ).aggregate(total=Sum('amount'))['total'] or 0


        # ✅ Recent Donations (Last 5)
        recent_donations = Donation.objects.filter(
            campaign__ngo__user__id=ngo_id,
            payment_status='success'
        ).select_related('donor__user', 'campaign') \
         .order_by('-donation_date')[:5]


        # ✅ Monthly Analytics
        monthly_data = (
            Donation.objects
            .filter(
                campaign__ngo__user__id=ngo_id,
                payment_status='success'
            )
            .annotate(month=TruncMonth('donation_date'))
            .values('month')
            .annotate(total=Sum('amount'))
            .order_by('month')
        )

        months = []
        totals = []

        for item in monthly_data:
            months.append(item['month'].strftime('%b %Y'))
            totals.append(float(item['total']))

        context = {
            'users': users,
            'total_donations': total_donations,
            'campaigns': campaigns,
            'complaint': complaint,
            'recent_donations': recent_donations,

            # ⭐ convert to JSON
            'months': json.dumps(months),
            'totals': json.dumps(totals),
        }

        return render(request, 'ngo/ngo_dashboard.html', context)

    return render(request, 'home/index.html')

def ngo_detailedview(request,id):
    ngo = NGOProfile.objects.get(id=id)
    return render(request, 'admin/ngo_detail.html', {'ngo': ngo})

def admin_dashboard(request):
   
    if(request.session).get('role')=='admin':
        admin_id = request.session.get('log_id')
        users = User.objects.filter(role='donor', status='active').count()
        campaigns = Campaign.objects.filter(status='active').count()
        complaint = Complaint.objects.filter(
            status='open'
        ).count()
        recent_donations = Donation.objects.filter(
            payment_status='success'
        ).select_related('donor__user', 'campaign') \
         .order_by('-donation_date')[:5]
        total_donations = Donation.objects.filter(
            payment_status='success'
        ).aggregate(total=Sum('amount'))['total'] or 0
        monthly_data = (
            Donation.objects
            .filter(
                payment_status='success'
            )
            .annotate(month=TruncMonth('donation_date'))
            .values('month')
            .annotate(total=Sum('amount'))
            .order_by('month')
        )

        months = []
        totals = []

        for item in monthly_data:
            months.append(item['month'].strftime('%b %Y'))
            totals.append(float(item['total']))
        context={
            'users':users,
            'campaigns':campaigns,
            'complaint':complaint,
            'total_donations':total_donations,
            'recent_donations':recent_donations,
            'months': months,
            'totals': totals,
        }
        return render(request, 'admin/admin_dashboard.html',context)
    return render(request, 'home/index.html')

def donor_dashboard(request):

    if request.session.get('role') == 'donor':

        log_id = request.session.get('log_id')
        donor = DonorProfile.objects.get(user_id=log_id)

        # ✅ Successful Donations
        donations = Donation.objects.filter(
            donor=donor,
            payment_status="success"
        )

        total_donated = donations.aggregate(
            total=Sum('amount')
        )['total'] or 0

        donation_count = donations.count()

        total_campaigns = donations.values(
            'campaign'
        ).distinct().count()

        # ✅ Blockchain Verified
        verified_blocks = BlockchainLedger.objects.filter(
            donation__donor=donor
        ).count()

        # ✅ Active Campaigns Supported
        active_campaigns = Campaign.objects.filter(
            donations__donor=donor,
            donations__payment_status="success",
            status="active"
        ).distinct()

        for campaign in active_campaigns:
            if campaign.target_amount > 0:
                campaign.progress = min(
                    (campaign.collected_amount / campaign.target_amount) * 100,
                    100
                )
            else:
                campaign.progress = 0

        # ✅ Recent Donations
        recent_donations = donations.select_related(
            'campaign'
        ).order_by('-donation_date')[:5]

        # ✅ Complaints
        complaints = Complaint.objects.filter(
            user_id=log_id
        ).order_by('-created_at')[:1]

        context = {
            "donor": donor,
            "total_donated": total_donated,
            "donation_count": donation_count,
            "total_campaigns": total_campaigns,
            "verified_blocks": verified_blocks,
            "active_campaigns": active_campaigns,
            "recent_donations": recent_donations,
            "complaints": complaints,
        }

        return render(request, 'donor/index.html', context)

    return render(request, 'home/index.html')

    return render(request, 'home/index.html')

from django.http import JsonResponse

def mark_notification_read(request, id):

    log_id = request.session.get("log_id")

    if not log_id:
        return JsonResponse({"status": "unauthorized"}, status=401)

    try:
        updated = Notification.objects.filter(
            id=id,
            user_id=log_id
        ).update(is_read=True)

        if updated:
            return JsonResponse({"status": "success"})
        else:
            return JsonResponse({"status": "not_found"})

    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)})
    
def campaign_gallery(request):
    campaigns = Campaign.objects.filter(ngo__user__id=request.session.get('log_id'))
    if request.method == "POST":
        campaign_id = request.POST.get("campaign")
        images = request.FILES.get("images")
        data=Campaign.objects.get(id=campaign_id)

        CampaignGallery.objects.create(
            campaign_id=campaign_id,
            image=images,
            caption=data.title
        )

    gallery = CampaignGallery.objects.filter(campaign__ngo__user_id=request.session.get('log_id'))

    return render(request, "ngo/campaign_gallery.html", {
        "campaigns": campaigns,
        "gallery": gallery
    })

def login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        data = authenticate(request, username=username, password=password)

        if data is None:
            messages.error(request, 'Invalid username or password', extra_tags='login')
            return render(request, 'home/login.html')

        # Now safe to use data
        request.session['log_id'] = data.id
        request.session['role'] = data.role

        if data.status == 'blocked':
            messages.error(request, 'Your account is blocked.', extra_tags='login')
            return render(request, 'home/login.html')
        elif data.status == 'pending':
            messages.error(
                request,
                'Verification pending. Please wait for admin approval.',
                extra_tags='login'
            )
            return render(request, 'home/login.html')
        elif data.role == 'admin':
            return redirect('admin_dashboard')
        elif data.role == 'donor':
            return redirect('donor_dashboard')
        elif data.role == 'ngo':
            ngo_id=NGOProfile.objects.get(user=data.id).id
            request.session['ngo_id']=ngo_id
            return redirect('ngo_dashboard')
        else:
            auth_login(request, data)
            return redirect('home')
    return render(request, 'home/login.html')


def user_found(request):
    return render(request,'home/user_found.html')

def register(request, type):

    
    if type not in ['ngo', 'donor']:
        return redirect('login')

    if request.method == 'POST':

        role = type   # ✅ use URL type directly
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm = request.POST.get('confirm_password')
        phone = request.POST.get('phone')

        if password != confirm:
            messages.error(request, 'Passwords do not match')
            return redirect('register', type=type)

        if User.objects.filter(username=username).exists():
            return render(request,'home/user_found.html')

        if User.objects.filter(email=email).exists():
            return render(request,'home/user_found.html')

        if User.objects.filter(phone=phone).exists():    
            return render(request,'home/user_found.html')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            phone=phone,
            status='pending' if type == 'ngo' else 'active'
        )

        # ================= NGO =================
        if type == 'ngo':

            upload_path = os.path.join(settings.BASE_DIR, 'static', 'uploads', 'ngo', 'proofs')

            if not os.path.exists(upload_path):
                os.makedirs(upload_path)

            fs = FileSystemStorage(location=upload_path)

            def save_proof(file_obj, prefix):
                if file_obj:
                    ext = os.path.splitext(file_obj.name)[1]
                    filename = f"{prefix}_{user.id}{ext}"
                    filename = fs.save(filename, file_obj)
                    return f"uploads/ngo/proofs/{filename}"
                return None

            trust_deed = save_proof(request.FILES.get('trust_deed'), 'trust_deed')
            pan_card = save_proof(request.FILES.get('pan_card'), 'pan_card')
            certificate_12a = save_proof(request.FILES.get('certificate_12a'), 'certificate_12a')
            registration_no=request.POST.get('trust_registration_number')
            account_number=request.POST.get('account_number')

            if NGOProfile.objects.filter(registration_no=registration_no).exists(): 
                return render(request,'home/user_found.html')

            if NGOProfile.objects.filter(account_number=account_number).exists():
                return render(request,'home/user_found.html')


            NGOProfile.objects.create(
                user=user,
                trust_name=request.POST.get('trust_name'),
                date_of_registration=request.POST.get('registration_date'),
                state_of_registration=request.POST.get('state_registration'),
                registration_no=request.POST.get('trust_registration_number'),
                registered_office_address=request.POST.get('registered_address'),
                managing_trustee_name=request.POST.get('trustee_name'),
                organizational_description=request.POST.get('organization_description'),
                bank_name=request.POST.get('bank_name'),
                account_holder_name=request.POST.get('account_holder_name'),
                account_number=request.POST.get('account_number'),
                ifsc_code=request.POST.get('ifsc_code'),
                trust_deed=trust_deed,
                pan_card=pan_card,
                certificate_12a=certificate_12a,
                verification_status='pending'
            )

        # ================= DONOR =================
        elif type == 'donor':
            DonorProfile.objects.create(
                user=user,
                address=request.POST.get('donor_address'),
                first_name=request.POST.get('fname'),
                last_name=request.POST.get('lname'),
            )

        messages.success(request, 'Registration successful')
        return redirect('login')

    # ================= GET =================
    if type == 'ngo':
        return render(request, 'home/ngoform.html', {'type': type})
    else:
        return render(request, 'home/donorform.html', {'type': type})

def campaign_detail(request, id):
    campaign = get_object_or_404(Campaign, id=id)
    doc=CampaignDocument.objects.get(campaign_id=id)

    donations = campaign.donations.filter(payment_status='success').select_related('donor__user')
    total_donated = donations.aggregate(total=Sum('amount'))['total'] or 0

    utilizations = FundUtilization.objects.filter(campaign=campaign)

    complaints = Complaint.objects.filter(campaign=campaign)

    total_used = utilizations.aggregate(total=Sum('amount_used'))['total'] or 0
    balance_amount = total_donated - total_used

    context = {
        'doc':doc,
        'campaign': campaign,
        'donations': donations,
        'total_donated': campaign.collected_amount,
        'utilizations': utilizations,
        'total_used': total_used,
        'balance_amount': campaign.target_amount-campaign.collected_amount,
        'complaints': complaints,
    }

    return render(request, "admin/campaign_detail.html", context)

def ngo_profile_update(request):

    if request.session.get("role") != "ngo":
        return redirect("login")

    user_id = request.session.get("log_id")

    ngo = NGOProfile.objects.get(user_id=user_id)
    user = User.objects.get(id=user_id)

    if request.method == "POST":
        ngo.trust_name = request.POST.get("trust_name")
        ngo.address = request.POST.get("address")
        ngo.contact_person = request.POST.get("contact_person")

        # File Updates (only if uploaded)
        if request.FILES.get("registration_certificate"):
            ngo.trust_deed = request.FILES.get("registration_certificate")

        if request.FILES.get("pan_card"):
            ngo.pan_card = request.FILES.get("pan_card")

        if request.FILES.get("certificate_12a"):
            ngo.certificate_12a = request.FILES.get("certificate_12a")


        ngo.save()
        user.phone=request.POST.get("phone")
        user.save()

        messages.success(request, "Profile updated successfully ✅")
        return redirect("ngo_profile_update")

    return render(request, "ngo/ngo_profile_update.html", {
        "ngo": ngo
    })

def ngo_proof_view(request, ngo_id):
    role=request.session.get('role')
    ngo = get_object_or_404(NGOProfile, id=ngo_id)
    if(role == 'admin'):  
        return render(request, 'admin/ngo_proof_view.html', {'ngo': ngo})
    else:
        return render(request, 'ngo/ngo_proof_view.html', {'ngo': ngo})


def verify_ngo(request, ngo_id):
    ngo = get_object_or_404(NGOProfile, id=ngo_id)

    ngo.is_verified = True
    ngo.save()

    messages.success(request, "NGO documents verified successfully.")
    return redirect('ngo')
    
def about(request):

    campaigns = Campaign.objects.filter(status__in=['approved', 'active'])

    total_target = campaigns.aggregate(Sum('target_amount'))['target_amount__sum'] or 0
    total_collected = campaigns.aggregate(Sum('collected_amount'))['collected_amount__sum'] or 0

    percentage_used = (total_collected / total_target * 100) if total_target else 0

    category_data = campaigns.values('category__name').annotate(
        total=Sum('collected_amount')
    )

    labels = []
    values = []

    for c in category_data:
        labels.append(c['category__name'] or "Other")
        values.append(float(c['total'] or 0))

    context = {
        'total_target': total_target,
        'total_collected': total_collected,
        'percentage_used': round(percentage_used, 1),
        'category_data': category_data,
        'labels': labels,
        'values': values,
    }

    return render(request, 'home/about.html', context)

def donations(request):
    donor = DonorProfile.objects.get(user=request.session.get('log_id'))
    donations = Donation.objects.filter(donor=donor)

    # Total donated amount
    total_amount = donations.aggregate(total=Sum('amount'))['total'] or 0

    # Total participated campaigns
    total_campaigns = donations.values('campaign').distinct().count()

    # --------------------------
    # CATEGORY WISE DONATIONS
    # --------------------------
    category_data = donations.values(
        'campaign__category__name'
    ).annotate(
        total=Sum('amount')
    )

    category_stats = []
    for c in category_data:
        percent = 0
        if total_amount > 0:
            percent = round((c['total'] / total_amount) * 100, 1)

        category_stats.append({
            "name": c['campaign__category__name'],
            "amount": c['total'],
            "percent": percent
        })

    if request.session.get('role') == 'donor':
        return render(request, 'donor/donate.html', {
            'data': donations,
            'total_data': total_amount,
            'total_campaigns': total_campaigns,
            'category_stats': category_stats
        })

    return render(request, 'home/donate.html', {'data': donations})


def blockchain_ledger(request):
    ledger = BlockchainLedger.objects.select_related(
        'donation',
        'donation__campaign',
        'donation__donor',
        'donation__donor__user'
    ).order_by('-block_timestamp')

    total_amount = ledger.filter(
        donation__payment_status="success"
    ).aggregate(Sum("donation__amount"))["donation__amount__sum"] or 0

    total_blocks = ledger.count()
    total_donors = ledger.values("donation__donor").distinct().count()

    return render(request, "home/blockchain_ledger.html", {
        "ledger": ledger,
        "total_amount": total_amount,
        "total_blocks": total_blocks,
        "total_donors": total_donors,
    })


# payment view: shows the form & handles POST
def payment(request, id):
    
    # Use get_object_or_404 for better error handling
    campaign = get_object_or_404(Campaign, id=id)
    
    # Logic for session-based user retrieval (ensure this exists)
    log_id = request.session.get('log_id')
    if not log_id:
        messages.error(request, "Please log in to donate.")
        return redirect('login')
        
    donor = DonorProfile.objects.get(user_id=log_id)

    if request.method == "POST":
        
        # Extract data from POST
        amount = request.POST.get("donation_amount")
        payment_method = request.POST.get("payment_method")
        upi_id = request.POST.get("upi_id")
        card_number = request.POST.get("card_number")
        expiry = request.POST.get("expiry")
        cvv = request.POST.get("cvv")

        if not amount:
            messages.error(request, "Please enter a donation amount")
            return redirect('payment', id=id)

        amount = float(amount)
        
        # Calculate new total
        current_collected = float(campaign.collected_amount or 0)
        new_total = current_collected + amount

        # Update campaign status if target met
        if new_total >= float(campaign.target_amount):
            campaign.status = 'completed'
        
        # Update the collected amount on the campaign
        campaign.collected_amount = new_total
        campaign.save()

        # Create donation record
        donation = Donation.objects.create(
            donor_id=donor.id,
            campaign_id=campaign.id,
            amount=amount,
            payment_method=payment_method,
            upi_id=upi_id if payment_method == 'upi' else None,
            card_number=card_number if payment_method == 'card' else None,
            expiry_date=expiry if payment_method == 'card' else None,
            cvv=cvv if payment_method == 'card' else None,
        )

        messages.success(request, "Thanks for your support, your transaction was successful! 😃")
        return redirect("payment_success", donation_id=donation.id)

    # GET request logic
    amount_from_url = request.GET.get("amount")
    return render(request, "donor/payment_gateway.html", {
        "campaign": campaign, 
        "amount": amount_from_url
    })
# payment_success view: finalize payment
from django.db.models import F

def payment_success(request, donation_id):
    try:
        donation = Donation.objects.get(id=donation_id)
    except Donation.DoesNotExist:
        messages.error(request, "Donation not found.")
        return redirect("campaigns")

    if donation.payment_status != "success":
        donation.payment_status = "success"
        donation.save()

        # 🔗 ADD TO BLOCKCHAIN
        add_to_blockchain(donation)
        # 🔔 NOTIFICATIONS

        # NGO notification
        ngo_user = donation.campaign.ngo.user

        Notification.objects.create(
            user=ngo_user,
            title="New Donation Received",
            message=f"You received ₹{donation.amount} donation for '{donation.campaign.title}'",
            type="donation"
        )

        # Admin notification
        admins = User.objects.filter(role="admin")

        for admin in admins:
            Notification.objects.create(
                user=admin,
                title="Donation Alert",
                message=f"₹{donation.amount} donated to '{donation.campaign.title}'",
                type="donation"
        )

        # Clear urgent flag
        request.session['urgent_donation'] = 0

    messages.success(request, "🎉 Donation Successful and recorded on Blockchain")
    return redirect("campaigns")


def payment_failed(request, donation_id):
    donation = Donation.objects.get(id=donation_id)
    donation.payment_status = "failed"
    donation.save()

    messages.error(request, "❌ Payment cancelled. No money deducted.")
    return redirect("campaigns")

def campaigns(request):

    categories = CampaignCategory.objects.filter(is_active=True)

    role = request.session.get("role")

    # ---------------- ALL PUBLIC CAMPAIGNS ----------------
    public_campaigns = Campaign.objects.select_related("ngo") \
        .prefetch_related("documents") \
        .exclude(status__in=["pending", "blocked", "rejected"])

    # ---------------- NGO CAMPAIGNS ----------------
    ngo_campaigns = []
    if role == "ngo":
        ngo_campaigns = Campaign.objects.select_related("ngo") \
            .prefetch_related("documents") \
            .filter(ngo_id=request.session.get("ngo_id"),status='active')

    # ---------------- CALCULATE PROGRESS ----------------
    def enrich_campaigns(qs):
        for c in qs:
            target = float(c.target_amount or 0)
            collected = float(c.collected_amount or 0)
            c.progress_percent = round(min((collected / target) * 100, 100), 1) if target > 0 else 0
        return qs

    public_campaigns = enrich_campaigns(public_campaigns)
    ngo_campaigns = enrich_campaigns(ngo_campaigns)

    # ---------------- ROUTING ----------------
    if role == "ngo":
        return render(request, "ngo/campaigns.html", {
            "Campaigns_list": ngo_campaigns,
            "categories": categories,
            "today": date.today()
        })

    if role == "donor":
        return render(request, "donor/campaigns.html", {
            "Campaigns_list": public_campaigns.filter(status="active"),
            "categories": categories
        })

    if role == "admin":
        return render(request, "admin/campaigns.html", {
            "Campaigns_list": Campaign.objects.all().order_by('-created_at'),
            "categories": categories
        })

    return render(request, "home/campaigns.html", {
        "Campaigns_list": public_campaigns,
        "categories": categories
    })

def manage_campaigns(request):
    

    role = request.session.get("role")
    action = request.POST.get("action")
    campaign_id = request.POST.get("campaign_id")
    categories = CampaignCategory.objects.all()

    # -----------------------
    # GET NGO
    # -----------------------
    if role == "ngo":
        ngo = get_object_or_404(NGOProfile, id=request.session.get("ngo_id"))
    else:
        ngo = None

    # -----------------------
    # CREATE (NGO)
    # -----------------------
    if action == "create" and role == "ngo":
        cat = CampaignCategory.objects.get(id=request.POST['category'])
        campaign = Campaign.objects.create(
            ngo=ngo,
            title=request.POST['title'],
            description=request.POST['description'],
            target_amount=request.POST['target_amount'],
            start_date=request.POST['start_date'],
            end_date=request.POST['end_date'],
            status="pending",
            category=cat
        )

        for file in request.FILES.getlist("documents"):
            CampaignDocument.objects.create(
                campaign=campaign,
                document_type="Proof",
                file=file
            )

        messages.success(request, "Campaign sent for admin approval")
        return redirect("campaigns")

    # ❗ Only load campaign if ID exists
    if not campaign_id:
        messages.error(request, "Invalid campaign request")
        return redirect("campaigns")

    campaign = get_object_or_404(Campaign, id=campaign_id)

    # -----------------------
    # NGO UPDATE
    # -----------------------
    current_date=timezone.now().date()
    start_date=campaign.start_date
    if action == "update" and role == "ngo":

        if campaign.ngo != ngo:
            messages.error(request, "Unauthorized")
            return redirect("campaigns")
            p

        if timezone.now().date() >= campaign.start_date:
            messages.error(request, "Campaign cannot be edited after it starts")
            return redirect("campaigns")

        campaign.title = request.POST['title']
        campaign.description = request.POST['description']
        campaign.target_amount = request.POST['target_amount']
        campaign.start_date = request.POST['start_date']
        campaign.end_date = request.POST['end_date']
        campaign.category_id = request.POST.get('category')
        campaign.save()

        messages.success(request, "Campaign updated")
        return redirect("campaigns")

    # -----------------------
    # NGO CLOSE / REJECT
    # -----------------------
    if action in ["close", "reject"] and role == "ngo":

        if campaign.ngo != ngo:
            messages.error(request, "Unauthorized")
            return redirect("campaigns")

        campaign.status = "closed" if action == "close" else "rejected"
        campaign.save()

        messages.success(request, "Campaign updated")
        return redirect("campaigns")

    # -----------------------
    # NGO TOGGLE URGENT 🔥
    # -----------------------
    if action == "toggle_urgent" and role == "ngo":

        if campaign.ngo != ngo:
            messages.error(request, "Unauthorized")
            return redirect("campaigns")

        campaign.is_urgent = not campaign.is_urgent
        campaign.save()

        messages.success(request, "Urgent status updated")
        return redirect("campaigns")

    # -----------------------
    # ADMIN APPROVE / BLOCK
    # -----------------------
    if action in ["approve", "block"] and role == "admin":

        campaign.status = "active" if action == "approve" else "blocked"
        campaign.save()

        # 🔔 Notify NGO
        Notification.objects.create(
            user=campaign.ngo.user,
            title="Campaign Status Updated",
            message=f"Your campaign '{campaign.title}' was {campaign.status}",
            type="campaign"
        )

        messages.success(request, "Campaign status updated")
        return redirect("campaigns")

        campaign.status = "active" if action == "approve" else "blocked"
        campaign.save()

        messages.success(request, "Campaign status updated")
        return redirect("campaigns")

    # -----------------------
    # FALLBACK
    # -----------------------
    messages.error(request, "Invalid operation")
    return redirect("campaigns")

def request_campaign_extension(request):

    if request.method == "POST":

        campaign_id = request.POST.get("campaign_id")
        new_date = request.POST.get("new_end_date")
        reason = request.POST.get("reason")
        campaign=Campaign.objects.get(id=campaign_id)

        extension = CampaignExtensionRequest.objects.create(
            campaign_id=campaign_id,
            requested_end_date=new_date,
            reason=reason
        )
        messages.success(request, " request submitted successfully.")


        # get admin
        admin = User.objects.filter(role="admin").first()

        # create notification
        Notification.objects.create(
            user=admin,
            title="Campaign Extension Request",
            message=f"New extension request for campaign {campaign.title}",
            type="campaign_extension"
        )

    return redirect('campaigns')



def campaign_categories(request):

    # 1️⃣ Handle STATUS TOGGLE (GET request)
    toggle_id = request.GET.get("toggle")
    if toggle_id:
        category = CampaignCategory.objects.get(id=toggle_id)
        category.is_active = not category.is_active
        category.save()
        return redirect("campaign_categories")

    # 2️⃣ Handle ADD category (POST request)
    if request.method == "POST":
        name = request.POST.get("name")
        icon_file = request.FILES.get("icon")

        if name:
            CampaignCategory.objects.get_or_create(
                name=name,
                defaults={'icon': icon_file}
            )
        return redirect("campaign_categories")

    # 3️⃣ Fetch all categories
    categories = CampaignCategory.objects.all()

    return render(request, "admin/categories.html", {
        "categories": categories
    })


def how_it_works(request):
    return render(request, 'home/how_it_works.html')

def volunteer_registration(request):
    return render(request, 'home/volunteer_registration.html')

def fund_reports(request):

    donations = Donation.objects.all()
    total_donated = donations.aggregate(total=Sum('amount'))['total'] or 0

    total_campaigns = Campaign.objects.count()
    active_campaigns = Campaign.objects.filter(status='active').count()
    completed_campaigns = Campaign.objects.filter(status='completed').count()

    if total_campaigns > 0:
        active_percent = round((active_campaigns / total_campaigns) * 100, 2)
        completed_percent = round((completed_campaigns / total_campaigns) * 100, 2)
    else:
        active_percent = completed_percent = 0

    total_active_campaigns = Campaign.objects.filter(status='active').count()

    used_categories = (
        Campaign.objects
        .filter(category__isnull=False, status='active')
        .values('category__name')
        .annotate(campaign_count=Count('id'))
        .order_by('-campaign_count')[:8]
    )

    category_data = []
    for c in used_categories:
        percent = (c['campaign_count'] / total_active_campaigns * 100) if total_active_campaigns > 0 else 0
        category_data.append({
            'name': c['category__name'],
            'count': c['campaign_count'],
            'percent': round(percent, 2)
        })

    # -------- NEW dynamic report sources --------
    campaign_docs = CampaignDocument.objects.select_related('campaign').order_by('-uploaded_at')
    utilization_docs = FundUtilization.objects.select_related('campaign').order_by('-updated_at')

    return render(request, 'home/fund_reports.html', {
        'total_donated': total_donated,
        'active_percent': active_percent,
        'completed_percent': completed_percent,
        'category_data': category_data,
        'campaign_docs': campaign_docs,
        'utilization_docs': utilization_docs,
    })
    
def impact(request):
    donor = DonorProfile.objects.get(user=request.session.get("log_id"))

    # Successful donations only
    donations = Donation.objects.filter(
        donor=donor,
        payment_status="success"
    ).select_related("campaign", "campaign__category")

    total_donated = donations.aggregate(total=Sum("amount"))["total"] or 0
    total_campaigns = donations.values("campaign").distinct().count()

    # Category wise total
    category_impact = (
        donations.values("campaign__category__name")
        .annotate(total=Sum("amount"))
    )

    # Blockchain
    blocks = BlockchainLedger.objects.filter(
        donation__donor=donor
    ).select_related("donation", "donation__campaign")

    # ✅ Get campaigns donated by this donor
    donated_campaigns = donations.values_list("campaign", flat=True)

    # ✅ Get fund utilization records for those campaigns
    utilizations = FundUtilization.objects.filter(
        campaign__in=donated_campaigns
    ).select_related("campaign")

    return render(request, "donor/impact.html", {
        "donations": donations,
        "total_donated": total_donated,
        "total_campaigns": total_campaigns,
        "blocks": blocks,
        "category_impact": category_impact,
        "utilizations": utilizations,   # 👈 Added here
    })

def ngo_campaign_analytics(request):

    # 🔐 Check NGO login
    if request.session.get("role") != "ngo":
        return redirect("login")

    ngo_id = request.session.get("ngo_id")

    if not ngo_id:
        return redirect("login")

    ngo = NGOProfile.objects.get(id=ngo_id)

    # ---------------- GLOBAL STATS ----------------
    result = Donation.objects.filter(
    campaign__ngo=ngo,
    payment_status="success"
    ).aggregate(total=Sum("amount"))

    total_raised = result.get("total") or 0
    

    total_used = FundUtilization.objects.filter(
        campaign__ngo=ngo
    ).aggregate(total=Sum("amount_used"))["total"] or 0

    balance = total_raised - total_used

    donors_count = Donation.objects.filter(
        campaign__ngo=ngo,
        payment_status="success"
    ).values("donor").distinct().count()

    transaction_count = BlockchainLedger.objects.filter(
        donation__campaign__ngo=ngo
    ).count()

    # ---------------- CAMPAIGN ANALYTICS ----------------
    campaigns = Campaign.objects.filter(ngo=ngo)

    campaign_data = []
    for c in campaigns:
        raised = Donation.objects.filter(
            campaign=c,
            payment_status="success"
        ).aggregate(total=Sum("amount"))["total"] or 0

        used = FundUtilization.objects.filter(
    campaign=c
).aggregate(total=Sum("amount_used"))["total"] or 0
 
        percent = (raised / c.target_amount * 100) if c.target_amount > 0 else 0

        campaign_data.append({
            "id": c.id,
            "title": c.title,
            "target": c.target_amount,
            "raised": c.collected_amount,
            "used": used,
            "balance": raised - used,
            "progress": round(percent, 1)
        })

    # ---------------- BLOCKCHAIN LEDGER ----------------
    ledger = BlockchainLedger.objects.filter(
        donation__campaign__ngo=ngo
    ).select_related("donation", "donation__campaign").order_by("-block_timestamp")

    # ---------------- FUND UTILIZATION ----------------
    utilization = FundUtilization.objects.filter(
        campaign__ngo=ngo
    ).select_related("campaign")
    print(total_raised)

    return render(request, "ngo/campaign_analytics.html", {
        "total_raised": total_raised,
        "total_used": total_used,
        "balance": balance,
        "donors_count": donors_count,
        "transaction_count": transaction_count,
        "campaigns": campaign_data,
        "ledger": ledger,
        "utilization": utilization,
    })
def ngo_donor_list(request):

    if request.session.get("role") != "ngo":
        return redirect("login")

    ngo = NGOProfile.objects.get(id=request.session.get("ngo_id"))

    donations = Donation.objects.filter(
        campaign__ngo=ngo,
        payment_status="success"
    ).select_related("donor", "donor__user")

    donors = donations.values(
        "donor",
        "donor__user__username",
        "is_anonymous",
        "payment_method"
    ).annotate(
        total=Sum("amount"),
        campaigns=Count("campaign", distinct=True),
        last_date=Max("donation_date")
    )

    donor_list = []
    for d in donors:
        donor_list.append({
            "name": "Anonymous" if d["is_anonymous"] else d["donor__user__username"],
            "total": d["total"],
            "campaigns": d["campaigns"],
            "last_date": d["last_date"],
            "is_anonymous": d["is_anonymous"],
            "wallet":d["payment_method"]
        })

    return render(request, "ngo/donor_list.html", {
        "donors": donor_list
    })

def ngo_wallet(request):

    if request.session.get("role") != "ngo":
        return redirect("login")

    ngo = NGOProfile.objects.get(id=request.session.get("ngo_id"))

    # 💰 Total received via donations
    total_received = Donation.objects.filter(
        campaign__ngo=ngo,
        payment_status="success"
    ).aggregate(total=Sum("amount"))["total"] or 0

    # 💸 Total used via fund utilization
    total_used = FundUtilization.objects.filter(
        campaign__ngo=ngo
    ).aggregate(total=Sum("amount_used"))["total"] or 0

    balance = total_received - total_used

    # 🔗 Blockchain Ledger
    ledger = BlockchainLedger.objects.filter(
        donation__campaign__ngo=ngo
    ).select_related("donation", "donation__campaign").order_by("-block_timestamp")

    return render(request, "ngo/wallet.html", {
        "ngo": ngo,
        "total_received": total_received,
        "total_used": total_used,
        "balance": balance,
        "ledger": ledger
    })

from itertools import chain

def ngo_transactions(request):

    if request.session.get("role") != "ngo":
        return redirect("login")

    ngo = NGOProfile.objects.get(id=request.session.get("ngo_id"))

    # 💰 Incoming Donations
    donations = Donation.objects.filter(
        campaign__ngo=ngo,
        payment_status="success"
    ).select_related("donor", "campaign")

    # 💸 Fund Utilization (Out)
    expenses = FundUtilization.objects.filter(
        campaign__ngo=ngo
    ).select_related("campaign")

    # Totals
    total_received = donations.aggregate(total=Sum("amount"))["total"] or 0
    total_spent = expenses.aggregate(total=Sum("amount_used"))["total"] or 0
    balance = total_received - total_spent

    # 🧾 Date resolver (prevents crash)
    def get_tx_date(obj):
        if isinstance(obj, Donation):
            return obj.donation_date or datetime.min
        return obj.updated_at or datetime.min

    # 🧾 Merge into blockchain-like timeline
    transactions = sorted(
        chain(donations, expenses),
        key=get_tx_date,
        reverse=True
    )

    return render(request, "ngo/transactions.html", {
        "transactions": transactions,
        "total_received": total_received,
        "total_spent": total_spent,
        "balance": balance
    })


def ngo_live_donations(request):

    if request.session.get("role") != "ngo":
        return redirect("login")

    ngo = NGOProfile.objects.get(id=request.session.get("ngo_id"))

    donations = Donation.objects.filter(
        campaign__ngo=ngo
    ).select_related("donor", "donor__user", "campaign").order_by("-donation_date")

    # Today’s total
    today = timezone.now().date()
    total_today = donations.filter(
        donation_date__date=today,
        payment_status="success"
    ).aggregate(total=Sum("amount"))["total"] or 0

    total_count = donations.count()
    pending_count = donations.filter(payment_status="pending").count()

    return render(request, "ngo/live_donations.html", {
        "donations": donations,
        "total_today": total_today,
        "total_count": total_count,
        "pending_count": pending_count
    })

from decimal import Decimal
from django.db.models import Sum

def fund_utilization_add(request, campaign_id):

    if request.session.get('role') != "ngo":
        return redirect("login")

    ngo = NGOProfile.objects.get(user_id=request.session.get('log_id'))
    campaign = get_object_or_404(Campaign, id=campaign_id, ngo=ngo)

    total_raised = campaign.collected_amount or Decimal("0.00")

    used = FundUtilization.objects.filter(
        campaign=campaign
    ).aggregate(total=Sum("amount_used"))["total"] or Decimal("0.00")

    balance = total_raised - used   # ✅ Always Decimal – Decimal

    if request.method == "POST":
        amount = Decimal(request.POST.get("amount"))
        purpose = request.POST.get("purpose")
        proof = request.FILES.get("proof_document")

        if amount > balance:
            messages.error(request, "Amount exceeds available balance")
            return redirect("fund_utilization_add", campaign_id=campaign.id)

        FundUtilization.objects.create(
            campaign=campaign,
            amount_used=amount,
            purpose=purpose,
            proof_document=proof
        )

        messages.success(request, "Fund utilization saved successfully")
        return redirect("ngo_campaign_analytics")

    return render(request, "ngo/fund_utilization_add.html", {
        "campaign": campaign,
        "balance": balance,
        "used": used
    })

def viewfundutilization_images(request,id):
    cat_name = FundUtilization.objects.filter(id=id).first()
    data = Fundutilization_images.objects.filter(fund_id=id)
    return render(request,'donor/Fund_gallery.html',{'data':data,'cat_name':cat_name})


def addutilization_images(request):
    if request.method == "POST":
        fund_id = request.POST.get('fund_id')
        images = request.FILES.getlist('images')

        fund = FundUtilization.objects.get(id=fund_id)

        upload_path = os.path.join(settings.MEDIA_ROOT, 'uploads', 'ngo', 'fund_proofs')

        if not os.path.exists(upload_path):
            os.makedirs(upload_path)

        fs = FileSystemStorage(location=upload_path)

        for img in images:
            # Save file
            filename = fs.save(img.name, img)

            # Save path to DB
            file_path = f"uploads/ngo/fund_proofs/{filename}"

            Fundutilization_images.objects.create(
                fund=fund,
                img=file_path
            )

        messages.success(request, "Images saved successfully")

    return redirect('ngo_campaign_analytics')
 
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages

def complaints(request):
    role = request.session.get('role')
    log_id = request.session.get('log_id')
    user = get_object_or_404(User, id=log_id) if log_id else None

    categories = CampaignCategory.objects.filter(is_active=True)
    campaigns = Campaign.objects.filter(status='active')

    # Category filter
    selected_category = request.GET.get("category")

    # =====================================================
    # HANDLE POST REQUESTS
    # =====================================================
    if request.method == "POST":

        # ---------------- DONOR ----------------
        if role == "donor":

            category_obj = get_object_or_404(
                CampaignCategory,
                id=request.POST.get("category")
            )

            campaign_obj = get_object_or_404(
                Campaign,
                id=request.POST.get("campaign")
            )

            description = request.POST.get("description")

            Complaint.objects.create(
                user=user,
                campaign=campaign_obj,
                complaint_type=category_obj.name,
                description=description,
            )

            messages.success(request, "Complaint submitted successfully.")
            return redirect("complaints")

        # ---------------- ADMIN ----------------
        elif role == "admin":

            complaint = get_object_or_404(
                Complaint,
                id=request.POST.get("complaint_id")
            )

            admin_reply = request.POST.get("admin_reply")
            status = request.POST.get("status")
            assign_to_ngo = request.POST.get("assign_to_ngo")

            # Save admin reply
            if admin_reply:
                complaint.admin_reply = admin_reply
                complaint.status = "in_progress"

            # Assign complaint to NGO
            if assign_to_ngo == "on":
                complaint.is_assigned_to_ngo = True
                complaint.assigned_ngo = complaint.campaign.ngo
                complaint.status = "in_progress"

                # Notify NGO
                Notification.objects.create(
                    user=complaint.campaign.ngo.user,
                    title="New Complaint Assigned",
                    message=f"A complaint was assigned for campaign '{complaint.campaign.title}'",
                    type="complaint"
                )

            # Resolve complaint if admin marks it
            if status == "resolved":
                complaint.status = "resolved"

            complaint.save()

            messages.success(request, "Complaint updated successfully.")
            return redirect("complaints")

        # ---------------- NGO ----------------
        elif role == "ngo":

            complaint = get_object_or_404(
                Complaint,
                id=request.POST.get("complaint_id")
            )

            ngo_reply = request.POST.get("ngo_reply")

            # Only assigned NGO can reply
            if complaint.assigned_ngo and complaint.assigned_ngo.user == user:
                complaint.ngo_reply = ngo_reply
                complaint.status = "resolved"
                complaint.save()

                # Notify admin that NGO replied
                admin_user = User.objects.filter(role="admin").first()
                if admin_user:
                    Notification.objects.create(
                        user=admin_user,
                        title="NGO Replied to Complaint",
                        message=f"NGO replied to complaint for campaign '{complaint.campaign.title}'",
                        type="complaint"
                    )

                messages.success(request, "Reply submitted successfully.")

            return redirect("complaints")

    # =====================================================
    # FETCH COMPLAINTS BASED ON ROLE
    # =====================================================

    # ---------------- DONOR ----------------
    if role == "donor":

        complaints_list = Complaint.objects.filter(user=user)

        total = complaints_list.count()
        opened = complaints_list.filter(status='open').count()
        resolved = complaints_list.filter(status='resolved').count()

        if selected_category:
            complaints_list = complaints_list.filter(
                complaint_type=selected_category
            )

        complaints_list = complaints_list.order_by("-created_at")

        return render(request, "donor/complaints.html", {
            "cat": categories,
            "campaign": campaigns,
            "complaints_list": complaints_list,
            "total": total,
            "opened": opened,
            "resolved": resolved,
        })

    # ---------------- ADMIN ----------------
    elif role == "admin":

        complaints_list = Complaint.objects.select_related(
            "user",
            "campaign",
            "assigned_ngo"
        ).filter(status="open")

        if selected_category:
            complaints_list = complaints_list.filter(
                complaint_type=selected_category
            )

        complaints_list = complaints_list.order_by("-created_at")

        return render(request, "admin/complaints.html", {
            "cat": categories,
            "campaign": campaigns,
            "complaints_list": complaints_list,
        })

    # ---------------- NGO ----------------
    elif role == "ngo":

        complaints_list = Complaint.objects.filter(
            assigned_ngo__user=user
        )

        if selected_category:
            complaints_list = complaints_list.filter(
                complaint_type=selected_category
            )

        complaints_list = complaints_list.order_by("-created_at")
        resolved_count = complaints_list.filter(status='resolved').count()
        open_count = complaints_list.filter(status='in_progress').count()
        total_count = complaints_list.count()

        return render(request, "ngo/complaints.html", {
            "cat": categories,
            "campaign": campaigns,
            "complaints_list": complaints_list,
            "resolved_count": resolved_count,
            "open_count": open_count,
            "total_count": total_count,
        })

    # ---------------- INVALID ROLE ----------------
    else:
        messages.error(request, "Invalid role.")
        return redirect("home")

def get_campaigns(request, category_id):

    campaigns = Campaign.objects.filter(
        category_id=category_id,
        status="active"
    )

    data = list(campaigns.values("id", "title"))

    return JsonResponse(data, safe=False)


def password_reset(request):
    if request.method == 'POST':
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        u_id = request.session.get('log_id')

        user = User.objects.get(id=u_id)

        # 1. Check current password
        if not user.check_password(current_password):
            messages.error(request, 'Current password is incorrect')
            return redirect('password_reset')

        # 2. Check new & confirm password
        if new_password != confirm_password:
            messages.error(request, 'New password and confirm password do not match')
            return redirect('password_reset')

        # 3. Update password securely
        user.set_password(new_password)
        user.save()

        # 4. Logout after password change
        logout(request)
        messages.success(request, 'Password updated successfully. Please login again.')

        return redirect('login')

    # GET request
    if request.session.get('role') == 'donor':
        return render(
            request,
            'donor/password_reset.html',
            {'data': User.objects.get(id=request.session.get('log_id'))}
        )
    elif(request.session.get('role') == 'ngo'):
        return render(
            request,
            'ngo/password_reset.html',
            {'data': User.objects.get(id=request.session.get('log_id'))}
        )
    else:
        return render(
            request,
            'admin/password_reset.html',
            {'data': User.objects.get(id=request.session.get('log_id'))}
        )

def profile(request):
    # user = request.user
    log_id = request.session.get('log_id')
    user= User.objects.get(id=log_id)
    
    if request.method == 'POST':

        user.phone = request.POST.get('phone')
        user.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile')
        
    if request.session.get('role') == 'donor':
        donor=DonorProfile.objects.get(user_id=log_id)
    
        return render(request, 'donor/profile.html',{'data':user,'donor':donor})
    elif request.session.get('role') == 'ngo':
        return render(request, 'ngo/profile.html',{'data':user})
    else:
        return render(request, 'admin/profile.html',{'data':user})

def anonymous_allowed(request):
    donor = DonorProfile.objects.get(user_id=request.session.get('log_id'))
    

    if request.method == "POST":
        if request.POST.get("anonymous")== "on":
            donor.anonymous_allowed = 1
        else:
            donor.anonymous_allowed = 0

        donor.save()
    

    return redirect('profile')

def delete_account(request):
    user_id = request.session.get('log_id')

    if not user_id:
        messages.error(request, "Unauthorized access")
        return redirect('login')

    if request.method == "POST":
        try:
            # get user and donor profile
            user = User.objects.get(id=user_id)
            donor = DonorProfile.objects.get(user_id=user_id)

            # delete donor profile first (FK safety)
            # donor.delete()

            # delete user account
            user.status = 'deactivated'
            user.save

            # logout and clear session
            logout(request)
            request.session.flush()

            messages.success(request, "Your account has been deleted successfully.")
            return redirect('home')

        except DonorProfile.DoesNotExist:
            messages.error(request, "Donor profile not found.")
            return redirect('profile')

        except User.DoesNotExist:
            messages.error(request, "User account not found.")
            return redirect('login')

    return redirect('profile')

def preferences(request):
    donor = DonorProfile.objects.get(user=request.session.get('log_id'))

    if request.method == "POST":
        donor.anonymous_allowed = request.POST.get("anonymous") == "on"
        donor.donation_visibility = request.POST.get("visibility")

        donor.notify_campaign = request.POST.get("notify_campaign") == "on"
        donor.notify_complaints = request.POST.get("notify_complaints") == "on"

        donor.save()
        messages.success(request, "Preferences updated successfully.")
        return redirect("preferences")

    return render(request, "donor/preference.html", {
        "donor": donor
    })

def trending_campaigns_view(request):
    # We define "Trending" as campaigns with the most donation transactions
    # and only show 'active' ones.
    trending = (
        Campaign.objects.filter(status='active')
        .annotate(donor_count=Count('donations')) # 'donations' is the related_name on your Donation model
        .order_by('-donor_count')[:3] # Get the top 3
    )
    
    # Calculate progress for each trending campaign
    for campaign in trending:
        if campaign.target_amount > 0:
            campaign.progress_percent = (campaign.collected_amount / campaign.target_amount) * 100
        else:
            campaign.progress_percent = 0
            
    return render(request, 'admin/trending.html', {'trending_campaigns': trending})
def donors_view(request):
    # Fetch all donor users with their profile and donation totals
    donors = DonorProfile.objects.select_related('user').annotate(
    total_donated=Sum('donations__amount'),
    donation_count=Count('donations'),
    total_campaigns=Count('donations__campaign', distinct=True)
).order_by('-total_donated')
    return render(request, 'admin/donors.html', {
        'donors': donors
    })

def download_receipt_pdf(request, donation_id):

    donation = Donation.objects.select_related(
        "campaign",
        "campaign__ngo",
        "donor"
    ).get(id=donation_id)

    template = get_template("donor/receipt.html")

    context = {
        "donation": donation
    }

    html = template.render(context)

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="receipt_{donation.id}.pdf"'

    pisa.CreatePDF(html, dest=response)

    return response

    return render(request, "donor/receipt.html", context)
def toggle_campaign_status(request):
    if request.method == "POST":
        data = json.loads(request.body)
        campaign_id = data.get("campaign_id")
        action = data.get("action")

        try:
            campaign = Campaign.objects.get(id=campaign_id)

            if action == "activate":
                campaign.status = "active"
            elif action == "deactivate":
                campaign.status = "blocked"  # or 'inactive' based on your logic
            else:
                return JsonResponse({"status": "error", "message": "Invalid action"})

            campaign.save()
            return JsonResponse({"status": "success", "message": f"Campaign status updated to {campaign.status}"})
        except Campaign.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Campaign not found"})

    return JsonResponse({"status": "error", "message": "Invalid request"})

@csrf_exempt
def toggle_org_status(request):
    if request.method == "POST":

        data = json.loads(request.body)
        org_id = data.get("org_id")
        action = data.get("action")   # NEW (toggle / block)

        try:
            org = NGOProfile.objects.get(id=org_id)
            # 🚫 BLOCK
            if action == "block":
                org.verification_status = "blocked"
                org.user.status = "blocked"
                org.user.is_active = False
                msg = "Organization blocked successfully"

            # 🔓 ACTIVATE / DEACTIVATE
            else:
                if org.verification_status == "active":
                    org.verification_status = "inactive"
                    org.user.status = "inactive"
                    org.user.is_active = False
                    msg = "Organization deactivated successfully"
                else:
                    org.verification_status = "active"
                    org.user.status = "active"
                    org.user.is_active = True
                    msg = "Organization activated successfully"

            # Save both models
            org.user.save()
            org.save()

            return JsonResponse({
                "status": "success",
                "message": msg
            })

        except NGOProfile.DoesNotExist:
            return JsonResponse({
                "status": "error",
                "message": "Organization not found"
            })


def ngo(request):
    ngo_data=NGOProfile.objects.all()
    return render(request, 'admin/organizations.html', {'ngo_data': ngo_data})

def urgent_causes(request):
    role = request.session.get("role")
    ngo_id = request.session.get("ngo_id")

    # Base urgent campaigns
    campaigns = Campaign.objects.filter(is_urgent=True,status='active') \
        .select_related("ngo") \
        .prefetch_related("documents")

    # 🔐 Role-based filtering
    if role == "admin":
        # Admin sees everything
        pass

    elif role == "ngo":
        # NGO sees only their campaigns
        campaigns = campaigns.filter(ngo_id=ngo_id)

    else:
        # Donor & Public (Home) – only safe, visible campaigns
        campaigns = campaigns.exclude(status__in=["pending", "blocked", "rejected"])

    # 🎯 Calculate progress
    for campaign in campaigns:
        target = float(campaign.target_amount or 0)
        collected = float(campaign.collected_amount or 0)
        campaign.progress_percent = min((collected / target) * 100, 100) if target > 0 else 0
        campaign.main_image = campaign.documents.first()

    # 📄 Render correct template
    if role == "admin":
        template = "admin/urgent_causes.html"
    elif role == "ngo":
        template = "ngo/urgent_causes.html"
    elif role == "donor":
        template = "donor/urgent_causes.html"
    else:
        template = "home/urgent_causes.html"

    return render(request, template, {
        "campaigns": campaigns
    })


def notifications(request):
    return render(request, 'admin/notifications.html')
    
def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email")

        try:
            user = User.objects.get(email=email)
            messages.success(request, "Email verified successfully")
            return redirect("verify_user", user_id=user.id)

        except User.DoesNotExist:
            messages.error(request, "Email not registered")

    return render(request, "home/forgot_password.html")


# Step 2: Confirm user identity (simple academic verification)
def verify_user(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if request.method == "POST":
        username = request.POST.get("username")

        if username == user.username:
            messages.success(request, "Username verified successfully")
            return redirect("reset_password", user_id=user.id)
        else:
            messages.error(request, "Username does not match")

    return render(request, "home/verify_user.html", {"user": user})


# Step 3: Set new password
def reset_password(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if request.method == "POST":
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        if password1 == password2:
            user.set_password(password1)
            user.save()
            messages.success(request, "Password updated successfully")
            return redirect("login")
        else:
            messages.error(request, "Passwords do not match")

    return render(request, "home/reset_password.html")

def logout_view(request):
    logout(request)
    return redirect('login')