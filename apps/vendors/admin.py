from django.contrib import admin
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from apps.vendors.models import Vendor

@admin.action(description=_("Approve selected vendor applications"))
def approve_vendors(modeladmin, request, queryset):
    updated = queryset.filter(approval_status=Vendor.ApprovalStatus.PENDING).update(
        approval_status=Vendor.ApprovalStatus.APPROVED,
        business_status=Vendor.BusinessStatus.ACTIVE,
        approved_at=timezone.now(),
        rejection_reason="",
    )
    modeladmin.message_user(request, _(f"Successfully approved {updated} vendor(s)."))


@admin.action(description=_("Reject selected vendor applications"))
def reject_vendors(modeladmin, request, queryset):
    updated = queryset.update(
        approval_status=Vendor.ApprovalStatus.REJECTED,
        rejection_reason="Application did not meet marketplace minimum verification requirements.",
    )
    modeladmin.message_user(request, _(f"Marked {updated} vendor(s) as rejected."))


@admin.action(description=_("Suspend selected active vendors"))
def suspend_vendors(modeladmin, request, queryset):
    updated = queryset.update(
        business_status=Vendor.BusinessStatus.SUSPENDED,
    )
    modeladmin.message_user(request, _(f"Suspended {updated} vendor(s)."))


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = (
        "store_name",
        "user",
        "approval_status",
        "business_status",
        "commission_percentage",
        "support_email",
        "approved_at",
        "created_at",
    )
    list_filter = ("approval_status", "business_status", "commission_percentage")
    search_fields = ("store_name", "slug", "user__email", "support_email", "tax_number")
    prepopulated_fields = {"slug": ("store_name",)}
    actions = [approve_vendors, reject_vendors, suspend_vendors]
    readonly_fields = ("approved_at", "created_at", "updated_at")
    fieldsets = (
        (_("Storefront Information"), {
            "fields": ("user", "store_name", "slug", "description", "logo", "banner"),
        }),
        (_("Contact & Legal"), {
            "fields": ("support_email", "support_phone", "business_address", "tax_number"),
        }),
        (_("Marketplace Status & Commission"), {
            "fields": ("approval_status", "business_status", "commission_percentage", "rejection_reason", "approved_at"),
        }),
        (_("System Timestamps"), {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )
