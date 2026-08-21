from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import View, ListView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.utils.translation import gettext_lazy as _

from apps.vendors.models import Vendor
from apps.vendors.forms import VendorApplicationForm, VendorSettingsForm
from apps.vendors.services import apply_for_vendor, update_vendor_profile
from apps.vendors.selectors import (
    get_vendor_by_user,
    get_vendor_by_slug,
    get_approved_vendors,
)

class VendorApplyView(LoginRequiredMixin, View):
    """
    Allows a customer or new seller to apply for a vendor storefront.
    """
    template_name = "vendors/apply.html"

    def get(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if vendor:
            return redirect("vendors:status")

        form = VendorApplicationForm(initial={"support_email": request.user.email})
        return render(request, self.template_name, {"form": form})

    def post(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if vendor:
            return redirect("vendors:status")

        form = VendorApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            vendor = apply_for_vendor(
                user=request.user,
                store_name=form.cleaned_data["store_name"],
                description=form.cleaned_data["description"],
                support_email=form.cleaned_data["support_email"],
                support_phone=form.cleaned_data.get("support_phone", ""),
                business_address=form.cleaned_data["business_address"],
                tax_number=form.cleaned_data.get("tax_number", ""),
                logo=form.cleaned_data.get("logo"),
                banner=form.cleaned_data.get("banner"),
            )
            messages.success(
                request,
                _("Your vendor application for '{}' has been submitted for review!").format(vendor.store_name)
            )
            return redirect("vendors:status")

        return render(request, self.template_name, {"form": form})


class VendorOnboardingStatusView(LoginRequiredMixin, View):
    """
    Displays the current status of the user's vendor application.
    """
    template_name = "vendors/status.html"

    def get(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        return render(request, self.template_name, {"vendor": vendor})


class VendorPublicStoreListView(ListView):
    """
    Public directory of all approved marketplace vendors.
    """
    template_name = "vendors/store_list.html"
    context_object_name = "vendors"
    paginate_by = 12

    def get_queryset(self):
        return get_approved_vendors()


class VendorPublicStoreDetailView(View):
    """
    Public storefront page for a specific vendor.
    """
    template_name = "vendors/store_detail.html"

    def get(self, request, slug, *args, **kwargs):
        vendor = get_object_or_404(
            Vendor.objects.select_related("user"),
            slug=slug,
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        return render(request, self.template_name, {"vendor": vendor})


class VendorSettingsView(LoginRequiredMixin, View):
    """
    Vendor settings page to manage store description, contact info, and status.
    """
    template_name = "vendors/settings.html"

    def get(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        form = VendorSettingsForm(instance=vendor)
        return render(request, self.template_name, {"form": form, "vendor": vendor})

    def post(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        form = VendorSettingsForm(request.POST, request.FILES, instance=vendor)
        if form.is_valid():
            form.save()
            messages.success(request, _("Store settings updated successfully."))
            return redirect("vendors:settings")

        return render(request, self.template_name, {"form": form, "vendor": vendor})


from apps.catalog.models import Product, Category
from apps.catalog.services import create_product
from apps.vendors.selectors import (
    get_vendor_dashboard_metrics,
    get_vendor_top_products,
    get_vendor_order_status_distribution,
    get_vendor_recent_sales_trend,
)

class VendorDashboardView(LoginRequiredMixin, View):
    """
    Seller Central executive analytics cockpit.
    Visualizes revenue, net payouts, orders, review ratings, and inventory alerts.
    """
    template_name = "vendors/dashboard.html"

    def get(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        if vendor.approval_status != Vendor.ApprovalStatus.APPROVED:
            return redirect("vendors:status")

        metrics = get_vendor_dashboard_metrics(vendor)
        top_products = get_vendor_top_products(vendor, limit=5)
        status_dist = get_vendor_order_status_distribution(vendor)
        sales_trend = get_vendor_recent_sales_trend(vendor, days=7)
        low_stock_items = Product.objects.filter(vendor=vendor, stock__lte=5, stock__gt=0)[:5]
        out_of_stock_items = Product.objects.filter(vendor=vendor, stock=0)[:5]

        context = {
            "vendor": vendor,
            "metrics": metrics,
            "top_products": top_products,
            "status_dist": status_dist,
            "sales_trend": sales_trend,
            "low_stock_items": low_stock_items,
            "out_of_stock_items": out_of_stock_items,
        }
        return render(request, self.template_name, context)


class VendorProductsManageView(LoginRequiredMixin, View):
    """
    Seller inventory & product catalog manager.
    """
    template_name = "vendors/products_manage.html"

    def get(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        products = Product.objects.filter(vendor=vendor).select_related("category").order_by("-created_at")
        categories = Category.objects.filter(is_active=True)

        return render(request, self.template_name, {
            "vendor": vendor,
            "products": products,
            "categories": categories,
        })


class VendorProductCreateView(LoginRequiredMixin, View):
    """
    Form view allowing sellers to add new items to the marketplace catalog.
    """
    def post(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        name = request.POST.get("name")
        brand = request.POST.get("brand")
        sku = request.POST.get("sku")
        description = request.POST.get("description")
        base_price = request.POST.get("base_price")
        discount_price = request.POST.get("discount_price") or None
        stock = request.POST.get("stock", 0)
        category_id = request.POST.get("category_id")

        category = get_object_or_404(Category, id=category_id)

        try:
            prod = create_product(
                vendor=vendor,
                category=category,
                name=name,
                sku=sku,
                brand=brand,
                description=description,
                base_price=base_price,
                discount_price=discount_price,
                stock=int(stock),
            )
            messages.success(request, _("Product '{}' has been added to your catalog.").format(prod.name))
        except Exception as e:
            messages.error(request, str(e))

        return redirect("vendors:products_manage")


class VendorProductToggleActiveView(LoginRequiredMixin, View):
    """
    Instant switch to activate or deactivate a product listing.
    """
    def post(self, request, product_id, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        product = get_object_or_404(Product, id=product_id, vendor=vendor)
        product.is_active = not product.is_active
        product.save(update_fields=["is_active", "updated_at"])

        status_str = "activated" if product.is_active else "deactivated"
        messages.info(request, _("Product '{}' has been {}.").format(product.name, status_str))
        return redirect("vendors:products_manage")


class VendorProductImagesManageView(LoginRequiredMixin, View):
    """
    Allows sellers to manage multi-image galleries, upload new WebP-optimized photos,
    set primary thumbnail, and reorder.
    """
    template_name = "vendors/product_images_manage.html"

    def get(self, request, product_id, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        product = get_object_or_404(Product, id=product_id, vendor=vendor)
        images = product.images.all()

        context = {
            "vendor": vendor,
            "product": product,
            "images": images,
        }
        return render(request, self.template_name, context)

    def post(self, request, product_id, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        product = get_object_or_404(Product, id=product_id, vendor=vendor)
        uploaded_files = request.FILES.getlist("images")

        if uploaded_files:
            from apps.catalog.services.image_services import bulk_upload_product_images
            bulk_upload_product_images(product=product, images_list=uploaded_files)
            messages.success(request, _("Successfully uploaded and optimized {} image(s).").format(len(uploaded_files)))
        else:
            messages.warning(request, _("No image files were selected."))

        return redirect("vendors:product_images", product_id=product.id)


class VendorProductImageDeleteView(LoginRequiredMixin, View):
    """
    Deletes a product gallery image and triggers physical file removal from storage.
    """
    def post(self, request, image_id, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        image = get_object_or_404(ProductImage, id=image_id, product__vendor=vendor)
        product_id = image.product_id
        image.delete()

        messages.info(request, _("Image deleted successfully."))
        return redirect("vendors:product_images", product_id=product_id)


