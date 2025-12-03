# core/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from decimal import Decimal
from .models import Loan, Payment, RepaymentInstallment


# ---------------------------------------------------------
# LOAN CREATED → AUTO GENERATE FLAT-RATE INSTALLMENT SCHEDULE
# ---------------------------------------------------------
@receiver(post_save, sender=Loan)
def generate_installments_on_loan_create(sender, instance: Loan, created, **kwargs):
    """
    When a loan is created, automatically generate
    its flat-rate repayment schedule using the model's
    built-in .create_installment_schedule() method.

    This avoids duplicates AND keeps schedule logic inside models.py.
    """
    if not created:
        return

    # Prevent duplicate schedule creation
    if instance.installments.exists():
        return

    instance.create_installment_schedule()   # << uses the new model method
    instance.update_status()


# ---------------------------------------------------------
# PAYMENT CREATED → APPLY TO INSTALLMENTS (EARLIEST FIRST)
# ---------------------------------------------------------
@receiver(post_save, sender=Payment)
def apply_payment_to_installments(sender, instance: Payment, created, **kwargs):
    """
    When a Payment is made:
      - Apply amount to earliest unpaid installments
      - Mark installment "paid" if fully covered
      - Partial payments are stored and reduce next due
    """
    if not created:
        return

    amt = Decimal(instance.amount)
    now = timezone.now()

    # Earliest unpaid installments
    unpaid = (
        RepaymentInstallment.objects
        .filter(loan=instance.loan)
        .exclude(status="paid")
        .order_by("installment_number")
    )

    for inst in unpaid:
        if amt <= 0:
            break

        remaining_due = inst.amount_due - inst.paid_amount

        if amt >= remaining_due:
            # FULL PAYMENT for this installment
            inst.paid_amount = inst.amount_due
            inst.paid_at = now
            inst.status = "paid"
            inst.save()
            amt -= remaining_due

        else:
            # PARTIAL PAYMENT
            inst.paid_amount = inst.paid_amount + amt
            inst.save()
            amt = Decimal("0")
            break

    # Update main loan status after payment allocation
    instance.loan.update_status()