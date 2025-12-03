# core/models.py
from django.db import models
from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime
from typing import Optional


# ---------------------------------------------------
# Helper: Add months safely (used for installment schedule)
# ---------------------------------------------------
def add_months(orig_date: datetime, months: int) -> datetime:
    """
    Shift orig_date forward by `months` months. Uses day=min(orig_date.day, 28)
    to avoid invalid dates (Feb 30, Apr 31, etc).
    """
    year = orig_date.year + (orig_date.month - 1 + months) // 12
    month = (orig_date.month - 1 + months) % 12 + 1
    # Avoid invalid dates (Feb 30, April 31)
    day = min(orig_date.day, 28)

    return datetime(
        year,
        month,
        day,
        orig_date.hour,
        orig_date.minute,
        orig_date.second,
        tzinfo=orig_date.tzinfo,
    )


# ---------------------------------------------------
# Borrower
# ---------------------------------------------------
class Borrower(models.Model):
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    gender = models.CharField(max_length=10, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.name


# ---------------------------------------------------
# Loan (flat-rate interest model)
# ---------------------------------------------------
class Loan(models.Model):
    """
    Flat-rate loan model.

    Note on flat-rate calculation (what you asked for):
      If principal=1000, monthly_rate=5% (i.e. 5.0 stored),
      term_months=3:
        total_interest = principal * (monthly_rate/100) * term_months
                       = 1000 * 0.05 * 3 = 150
        total_repayment = principal + total_interest = 1150
        monthly_installment = total_repayment / term_months = 383.33...
    """

    borrower = models.ForeignKey(
        Borrower,
        on_delete=models.CASCADE,
        related_name="loans",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)  # principal
    term_months = models.IntegerField()
    interest_rate = models.DecimalField(
        max_digits=5, decimal_places=2
    )  # store monthly percent (e.g., 5.00 for 5% per month)
    status = models.CharField(max_length=20, default="active")
    created_at = models.DateTimeField(auto_now_add=True)

    # ----------------------------
    # Money helpers
    # ----------------------------
    def _D(self, value) -> Decimal:
        """Ensure value is Decimal and quantized to 2 dp"""
        d = Decimal(value)
        return d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # ----------------------------
    # Flat-rate interest calculations
    # ----------------------------
    def total_interest(self) -> Decimal:
        """
        Flat-rate total interest over the whole term using monthly interest_rate.
        Formula: principal * (interest_rate/100) * term_months
        Example: 1000 * 0.05 * 3 = 150
        """
        principal = self._D(self.amount)
        monthly_rate = Decimal(self.interest_rate) / Decimal("100")
        term = Decimal(int(self.term_months))
        interest = principal * monthly_rate * term
        return interest.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def total_repayment(self) -> Decimal:
        """
        Principal + total interest (rounded to 2 dp)
        """
        return (self._D(self.amount) + self.total_interest()).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    def monthly_installment(self) -> Decimal:
        """
        The equal monthly installment under flat-rate:
          monthly_installment = total_repayment / term_months
        If term_months <= 0 -> return 0
        """
        term = int(self.term_months or 0)
        if term <= 0:
            return Decimal("0.00")
        monthly = (self.total_repayment() / Decimal(term)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return monthly

    # ----------------------------
    # Payments / balance
    # ----------------------------
    def total_paid(self) -> Decimal:
        paid = (
            self.payments.all().aggregate(total=models.Sum("amount"))["total"]
            or Decimal("0.00")
        )
        return Decimal(paid).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def balance(self) -> Decimal:
        """
        Remaining balance = total_repayment - total_paid
        (quantized to 2 dp)
        """
        bal = self.total_repayment() - self.total_paid()
        return bal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def is_overdue(self) -> bool:
        last_payment = self.payments.order_by("-paid_at").first()
        check_date = last_payment.paid_at if last_payment else self.created_at
        return (timezone.now() - check_date).days > 30

    def update_status(self) -> None:
        """
        Update status to 'paid' if balance <= 0, 'defaulted' if overdue, else 'active'
        """
        if self.balance() <= Decimal("0.00"):
            new = "paid"
        elif self.is_overdue():
            new = "defaulted"
        else:
            new = "active"

        if new != self.status:
            self.status = new
            self.save(update_fields=["status"])

    # ----------------------------
    # Installment schedule generator (can be called from signals)
    # ----------------------------
    def create_installment_schedule(self, start_date: Optional[datetime] = None) -> None:
        """
        Create RepaymentInstallment rows for this loan using flat-rate monthly_installment.

        This method is *idempotent*: it will not create duplicates if installments exist.
        """
        from .models import RepaymentInstallment  # local import to avoid import cycles

        if self.installments.exists():
            return

        start = start_date or getattr(self, "created_at", None) or timezone.now()
        principal = self._D(self.amount)
        monthly_rate = Decimal(self.interest_rate) / Decimal("100")
        term = int(self.term_months or 0)
        if term <= 0:
            return

        total_interest = (principal * monthly_rate * Decimal(term)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        total_repayment = (principal + total_interest).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        monthly_installment = (total_repayment / Decimal(term)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        remaining_principal = principal

        for n in range(1, term + 1):
            # interest component (flat-rate simple): principal * monthly_rate
            interest_comp = (principal * monthly_rate).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            # principal component is installment - interest (for most installments)
            principal_comp = (monthly_installment - interest_comp).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )

            # For last installment, adjust principal component to remaining principal (avoids rounding residue)
            if n == term:
                principal_comp = remaining_principal
                monthly_installment = (principal_comp + interest_comp).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )

            remaining_principal = (remaining_principal - principal_comp).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )

            due_date = add_months(start, n)  # due after n months

            RepaymentInstallment.objects.create(
                loan=self,
                installment_number=n,
                due_date=due_date,
                principal_component=principal_comp,
                interest_component=interest_comp,
                amount_due=monthly_installment,
                balance_after=remaining_principal,
                status="upcoming",
            )

    def __str__(self) -> str:
        return f"Loan {self.id} - {self.borrower.name}"


# ---------------------------------------------------
# Payment
# ---------------------------------------------------
class Payment(models.Model):
    loan = models.ForeignKey(
        Loan, on_delete=models.CASCADE, related_name="payments"
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid_at = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # after saving, update loan status (and optionally trigger allocation in signals)
        self.loan.update_status()

    def __str__(self) -> str:
        return f"Payment {self.amount} for Loan {self.loan.id}"


# ---------------------------------------------------
# Repayment Installments
# ---------------------------------------------------
class RepaymentInstallment(models.Model):
    STATUS_CHOICES = [
        ("upcoming", "Upcoming"),
        ("due", "Due"),
        ("paid", "Paid"),
        ("overdue", "Overdue"),
    ]

    loan = models.ForeignKey(
        Loan, on_delete=models.CASCADE, related_name="installments"
    )
    installment_number = models.IntegerField()
    due_date = models.DateTimeField()

    principal_component = models.DecimalField(max_digits=12, decimal_places=2)
    interest_component = models.DecimalField(max_digits=12, decimal_places=2)
    amount_due = models.DecimalField(max_digits=12, decimal_places=2)

    balance_after = models.DecimalField(max_digits=12, decimal_places=2)

    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="upcoming")
    paid_at = models.DateTimeField(null=True, blank=True)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        ordering = ("installment_number",)

    def __str__(self) -> str:
        return f"Installment {self.installment_number} for Loan {self.loan_id}"