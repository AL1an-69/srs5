from django.db import models


class Market(models.Model):
    name = models.CharField(max_length=80, unique=True)

    def __str__(self):
        return self.name


class Invoice(models.Model):
    number = models.CharField(max_length=16, unique=True)
    date = models.DateField(db_index=True)
    market = models.ForeignKey(Market, on_delete=models.PROTECT, related_name='invoices')
    line_count = models.PositiveIntegerField()
    units = models.PositiveIntegerField()
    total = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ['-date', '-number']


class SavedInvoice(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='saved_entries')
    owner = models.UUIDField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['owner', 'invoice'], name='retail_saved_owner_invoice_unique'),
        ]
