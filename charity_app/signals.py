from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db.models import F
from .models import *


@receiver(post_save, sender=Donation)
def donation_success_notification(sender, instance, created, **kwargs):

    # Only when payment becomes success
    if instance.payment_status == "success":

        # Prevent duplicate notification
        if not Notification.objects.filter(
            user=instance.donor.user,
            type="payment",
            message__contains=str(instance.amount)
        ).exists():

            Notification.objects.create(
                user=instance.donor.user,
                title="Payment Successful ✅",
                message=f"Your donation of ₹{instance.amount} to '{instance.campaign.title}' was successful.",
                type="payment"
            )

@receiver(post_save, sender=BlockchainLedger)
def blockchain_notification(sender, instance, created, **kwargs):

    if created:
        Notification.objects.create(
            user=instance.donation.donor.user,
            title="Donation Verified 🔗",
            message="Your donation has been recorded on Blockchain.",
            type="blockchain"
        )

@receiver(post_save, sender=BlockchainLedger)
def blockchain_notification(sender, instance, created, **kwargs):

    if created:
        Notification.objects.create(
            user=instance.donation.donor.user,
            title="Donation Verified 🔗",
            message="Your donation has been recorded on Blockchain.",
            type="blockchain"
        )

@receiver(post_save, sender=Donation)
def campaign_goal_notification(sender, instance, **kwargs):

    campaign = instance.campaign

    if campaign.collected_amount >= campaign.target_amount:

        donors = Donation.objects.filter(
            campaign=campaign,
            payment_status="success"
        )

        for donation in donors:
            Notification.objects.get_or_create(
                user=donation.donor.user,
                type="campaign",
                message=f"The campaign '{campaign.title}' has reached its goal! 🎉",
                defaults={
                    "title": "Campaign Goal Reached 🎯"
                }
            )