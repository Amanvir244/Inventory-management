from django.db import models

class InventoryItem(models.Model):
    item = models.CharField(max_length=200)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2)
    gst = models.DecimalField(max_digits=5, decimal_places=2, help_text="GST in %")
    date_of_bill = models.DateField()
    quantity_in_stock = models.IntegerField()
    weight_quantity = models.CharField(max_length=100)
   

    def __str__(self):
        return self.item
