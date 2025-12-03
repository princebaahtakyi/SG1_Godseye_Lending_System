# core/admin.py

from django.contrib import admin
from .models import Borrower, Loan, Payment, RepaymentInstallment


# ======================================================================
# BORROWER ADMIN
# ======================================================================
@admin.register(Borrower)
class BorrowerAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'name', 'phone', 'email',
        'gender', 'created_at'
    )
    search_fields = ('name', 'phone', 'email')
    list_filter = ('gender',)
    ordering = ('-created_at',)


# ======================================================================
# INSTALLMENT INLINE (Appears in Loan Details)
# ======================================================================
class InstallmentInline(admin.TabularInline):
    model = RepaymentInstallment
    extra = 0
    can_delete = False

    readonly_fields = (
        "installment_number",
        "due_date",
        "principal_component",
        "interest_component",
        "amount_due",
        "balance_after",
        "status",
        "paid_amount",
        "paid_at",
    )

    ordering = ("installment_number",)


# ======================================================================
# LOAN ADMIN (Main Loan View)
# ======================================================================
@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):

    list_display = (
        'id', 'borrower', 'amount', 'term_months',
        'interest_rate', 'status', 'created_at',
        'total_interest_display',
        'total_paid_display',
        'balance_display',
    )

    list_filter = ('status', 'created_at')
    search_fields = ('borrower__name', 'id')
    ordering = ('-created_at',)

    inlines = [InstallmentInline]

    # ---- COMPUTED DISPLAY FIELDS ----
    def total_interest_display(self, obj):
        return obj.total_interest()
    total_interest_display.short_description = "Total Interest"

    def total_paid_display(self, obj):
        return obj.total_paid()
    total_paid_display.short_description = "Total Paid"

    def balance_display(self, obj):
        return obj.balance()
    balance_display.short_description = "Balance"


# ======================================================================
# PAYMENT ADMIN
# ======================================================================
@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'loan', 'amount', 'paid_at',
    )
    list_filter = ('paid_at',)
    search_fields = ('loan__borrower__name', 'loan__id')
    ordering = ('-paid_at',)

    # Auto update loan when payment is saved
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        obj.loan.update_status()


# ======================================================================
# INSTALLMENT ADMIN
# ======================================================================
@admin.register(RepaymentInstallment)
class RepaymentInstallmentAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'loan', 'installment_number',
        'due_date', 'amount_due',
        'status', 'paid_amount', 'paid_at',
    )
    list_filter = ('status',)
    search_fields = ('loan__id', 'loan__borrower__name')
    ordering = ('loan', 'installment_number')