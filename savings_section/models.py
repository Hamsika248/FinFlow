from django.conf import settings
from django.db import models
from django.utils.text import slugify
import uuid


def _unique_slug(base_slug, model_class, instance_pk=None):
    """Return a slug that is unique in the given model's table."""
    slug = base_slug
    qs = model_class.objects.filter(slug=slug)
    if instance_pk:
        qs = qs.exclude(pk=instance_pk)
    if qs.exists():
        slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"
    return slug


class SavingsAccount(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=50, null=False, blank=False)
    balance = models.DecimalField(max_digits=10, decimal_places=2)
    slug = models.SlugField(blank=True, null=True, unique=True)
    description = models.TextField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(slugify(self.name), SavingsAccount, self.pk)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Deposit(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=50, null=False, blank=False)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    savings = models.ForeignKey(SavingsAccount, on_delete=models.CASCADE)
    slug = models.SlugField(blank=True, null=True, unique=True)
    description = models.TextField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(slugify(self.name), Deposit, self.pk)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.name} (${self.amount})'


class Withdrawal(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=50, null=False, blank=False)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    savings = models.ForeignKey(SavingsAccount, on_delete=models.CASCADE)
    slug = models.SlugField(blank=True, null=True, unique=True)
    description = models.TextField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(slugify(self.name), Withdrawal, self.pk)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.name} (${self.amount})'


class SavingsGoal(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=50, null=False, blank=False)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    savings = models.ForeignKey(SavingsAccount, on_delete=models.CASCADE)
    slug = models.SlugField(blank=True, null=True, unique=True)
    description = models.TextField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(slugify(self.name), SavingsGoal, self.pk)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.name} (goal: ${self.amount})'
