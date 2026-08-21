from django.apps import AppConfig

class CommonConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.common"

    def ready(self):
        from apps.common.caching import connect_cache_invalidation_signals
        from apps.common.signals import connect_file_cleanup_signals
        connect_cache_invalidation_signals()
        connect_file_cleanup_signals()

        # OpenAPI 3.0 Enum overrides for drf-spectacular
        try:
            from drf_spectacular.settings import spectacular_settings
            from apps.orders.models import Order, SubOrder
            from apps.payments.models import Payment
            from apps.vendors.models import Vendor
            from apps.accounts.models import User
            from apps.promotions.models import Coupon

            spectacular_settings.ENUM_NAME_OVERRIDES = {
                "UserRoleEnum": User.Role.choices,
                "VendorApprovalEnum": Vendor.ApprovalStatus.choices,
                "VendorBusinessStatusEnum": Vendor.BusinessStatus.choices,
                "OrderStatusEnum": Order.OrderStatus.choices,
                "SubOrderStatusEnum": SubOrder.SubOrderStatus.choices,
                "OrderPaymentMethodEnum": Order.PaymentMethod.choices,
                "PaymentStatusEnum": Payment.PaymentStatus.choices,
                "CouponDiscountTypeEnum": Coupon.DiscountType.choices,
            }
        except Exception:
            pass
