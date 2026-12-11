from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import models

from members.models import Member


class Court(models.Model):
    TENNIS = "TENNIS"
    CRICKET = "CRICKET"
    SPORT_CHOICES = [
        (TENNIS, "Tennis"),
        (CRICKET, "Cricket"),
    ]

    name = models.CharField(max_length=50)
    sport = models.CharField(max_length=10, choices=SPORT_CHOICES)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.get_sport_display()})"


class Booking(models.Model):
    """One exclusive hour on one court, for one member or walk-in."""

    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    STATUS_CHOICES = [
        (CONFIRMED, "Confirmed"),
        (CANCELLED, "Cancelled"),
    ]

    court = models.ForeignKey(Court, on_delete=models.CASCADE, related_name="bookings")
    # Null member = walk-in. A walk-in still needs a name for the front desk.
    member = models.ForeignKey(
        Member, on_delete=models.SET_NULL, null=True, blank=True, related_name="bookings"
    )
    walk_in_name = models.CharField(max_length=150, blank=True)

    start_time = models.DateTimeField()
    # Stored, not derived at query time — sessions are always 1 hour, but
    # storing it makes overlap queries simple and future-proofs odd cases.
    end_time = models.DateTimeField()

    price = models.DecimalField(max_digits=6, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=CONFIRMED)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["start_time"]

    def __str__(self):
        who = self.member.full_name if self.member else self.walk_in_name
        return f"{self.court} — {who} @ {self.start_time:%Y-%m-%d %H:%M}"

    def clean(self):
        # Rule: a member must be set, or a walk-in name must be set — not neither.
        if not self.member and not self.walk_in_name:
            raise ValidationError("A booking needs either a member or a walk-in name.")

        if self.end_time <= self.start_time:
            raise ValidationError("end_time must be after start_time.")

        # Rule: two people never hold the same court at the same time.
        # Overlap test: existing.start < new.end AND existing.end > new.start
        overlapping = Booking.objects.filter(
            court=self.court,
            status=self.CONFIRMED,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        ).exclude(pk=self.pk)
        if overlapping.exists():
            raise ValidationError("This court is already booked for that time.")

        # Rule: a member plays at most twice a day.
        if self.member:
            same_day_count = Booking.objects.filter(
                member=self.member,
                status=self.CONFIRMED,
                start_time__date=self.start_time.date(),
            ).exclude(pk=self.pk).count()
            if same_day_count >= 2:
                raise ValidationError(
                    f"{self.member.full_name} already has 2 bookings on this day."
                )


class SocialSession(models.Model):
    """Friday night social play: many members share one court."""

    court = models.ForeignKey(Court, on_delete=models.CASCADE, related_name="social_sessions")
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    capacity = models.PositiveIntegerField(default=8)
    participants = models.ManyToManyField(Member, blank=True, related_name="social_sessions")

    def __str__(self):
        return f"Social play — {self.court} @ {self.start_time:%Y-%m-%d %H:%M}"