from .models import *

def global_notifications(request):
    log_id = request.session.get("log_id")

    if log_id:
        unread_notifications = Notification.objects.filter(
            user_id=log_id,
            is_read=False
        ).order_by("-created_at")

        return {
            "notifications": unread_notifications[:5],
            "unread_notifications_count": unread_notifications.count()
        }

    return {}

def logged_user(request):
    user_data = None
    ngo = None

    user_id = request.session.get("log_id")
    role = request.session.get("role")

    # Fetch logged user safely
    if user_id:
        user_data = User.objects.filter(id=user_id).first()

    # Fetch NGO profile safely
    if role == 'ngo' and user_id:
        ngo = NGOProfile.objects.filter(user_id=user_id).first()

    if role == 'donor' and user_id:
        user_info = DonorProfile.objects.filter(user_id=user_id).first()

    return {
        "logged_user": user_data,
        "ngo": ngo,
        "donor_info": user_info if role == 'donor' else None
    }