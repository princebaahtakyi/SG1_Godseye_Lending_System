
from django.db import models
class Borrower(models.Model):
    first_name = models.CharField(max_length=120)
    last_name = models.CharField(max_length=120)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class Loan(models.Model):
    borrower = models.ForeignKey(Borrower, on_delete=models.CASCADE, related_name='loans')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    term_months = models.IntegerField()
    interest_rate = models.DecimalField(max_digits=6, decimal_places=4)
    status = models.CharField(max_length=30, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

class Payment(models.Model):
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid_at = models.DateTimeField()
    method = models.CharField(max_length=50, blank=True, null=True)

class ExportLog(models.Model):
    user_id = models.IntegerField(null=True, blank=True)
    type = models.CharField(max_length=50)
    file_path = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
