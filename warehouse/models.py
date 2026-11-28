from django.db import models

# Create your models here.

# WAREHOUSE LOCATION CLASS
class WarehouseLocation(models.Model):
    LOCATION_TYPES = [
        ('STORAGE', 'Storage'),
        ('TRANSFER', 'Transfer')
    ]

    # Columns
    code = models.CharField(max_length=3, unique=True)
    row = models.PositiveSmallIntegerField()
    column = models.PositiveSmallIntegerField()
    location_type = models.CharField(max_length=10, choices=LOCATION_TYPES)

    # Meta class to give the constraints to database.
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['row', 'column'],
                name='unique_warehouse_coordinates'
            )
        ]

    def __str__(self):
        return self.code

# PRODUCT CLASS

class Product(models.Model):
    # Columns
    product_name = models.CharField(max_length=150)
    barcode = models.CharField(max_length=100, unique=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.product_name


# PALLETS CLASS
class Pallet(models.Model):
    # Columns
    pallet_number = models.CharField(max_length=50, unique=True)
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='pallets'
    )
    quantity = models.PositiveIntegerField(default=0)
    capacity = models.PositiveIntegerField(default=50)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    current_location = models.ForeignKey(
        WarehouseLocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pallet'
    )
    def __str__(self):
        return self.pallet_number

# STOCK OPERATION CLASS
class StockOperation(models.Model):
    OPERATION_TYPE = [
        ('LOAD', 'Load'),
        ('UNLOAD', 'Unload')
    ]

    # Columns
    pallet = models.ForeignKey(Pallet, on_delete=models.PROTECT, related_name='operations')
    operation_type = models.CharField(max_length=10, choices=OPERATION_TYPE)
    location = models.ForeignKey(WarehouseLocation, on_delete=models.PROTECT, related_name='operations')
    product_name = models.CharField(max_length=150)
    barcode = models.CharField(max_length=100)
    quantity = models.PositiveIntegerField()
    performed_by = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='stock_operations')
    performed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.operation_type} - {self.pallet.pallet_number}"

# SHUTTLES CLASS
class Shuttle(models.Model):
    STATUS_CHOICES = [
        ('IDLE', 'Idle'),
        ('BUSY', 'Busy'),
        ('MAINTENANCE', 'Maintenance'),
    ]

    # Columns
    shuttle_number = models.CharField(max_length=50, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    battery_percentage = models.PositiveSmallIntegerField(default=100)
    updated_at = models.DateTimeField(auto_now=True)

    # Meta Constraint
    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(battery_percentage__lte=100),
                name='shuttle_battery_max_100'
            )
        ]

    def __str__(self):
        return self.shuttle_number

# OCCUPANCY HISTORY CLASS
class OccupancyHistory(models.Model):
    SOURCE_CHOICES = [
        ('SAMPLE', 'Sample'),
        ('ACTUAL', 'Actual')
    ]

    # Columns
    history_date = models.DateField(unique=True)
    occupied_count = models.PositiveSmallIntegerField()
    free_count = models.PositiveSmallIntegerField()
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    # Meta Constraints
    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(occupied_count__lte=24),
                name='history_occupied_max_24'
            ),
            models.CheckConstraint(
                condition=models.Q(free_count__lte=24),
                name='history_free_max_24'
            ),
            models.CheckConstraint(
                condition=models.Q(occupied_count = models.F('free_count') * -1 + 24),
                name='history_capacity_equals_24'
            ),
        ]

    def __str__(self):
        return str(self.history_date)