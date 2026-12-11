from django.db import models

from django.core.validators import RegexValidator

phone_validator = RegexValidator(
    regex=r'^(\+91[\-\s]?)?[6-9]\d{9}$',
    message="Enter a valid 10-digit mobile number (e.g., +919876543210 or 9876543210)."
)


class MembershipPlan(models.Model):
    """The rules a membership tier gives: rates and discounts."""

    GOLD = "GOLD"
    SILVER = "SILVER"
    JUNIOR = "JUNIOR"
    TIER_CHOICES = [
        (GOLD, "Gold"),
        (SILVER, "Silver"),
        (JUNIOR, "Junior"),
    ]

    name = models.CharField(max_length=10, choices=TIER_CHOICES, unique=True)
    court_rate_per_hour = models.DecimalField(max_digits=6, decimal_places=2)
    shop_discount_percent = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    bar_discount_percent = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    validity_days = models.PositiveIntegerField(default=365)

    def __str__(self):
        return self.get_name_display()


class Member(models.Model):
    """A person who has joined the club under a plan."""

    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=10, unique=True,validators=[phone_validator])
    photo = models.ImageField(upload_to="member_photos/", blank=True, null=True)
    plan = models.ForeignKey(
        MembershipPlan, on_delete=models.PROTECT, related_name="members"
    )
    join_date = models.DateField(auto_now_add=True)
    expiry_date = models.DateField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.full_name} ({self.plan})"
