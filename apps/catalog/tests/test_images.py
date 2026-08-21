import io
import os
from decimal import Decimal
from PIL import Image
from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product, ProductImage
from apps.common.image_services import optimize_and_convert_to_webp, generate_thumbnail
from apps.catalog.services.image_services import save_optimized_product_image, bulk_upload_product_images

User = get_user_model()

def create_dummy_image(format="PNG", size=(600, 600), color=(255, 0, 0)) -> SimpleUploadedFile:
    """Helper to generate a memory image file."""
    buf = io.BytesIO()
    img = Image.new("RGB", size, color)
    img.save(buf, format=format)
    buf.seek(0)
    return SimpleUploadedFile(f"test_image.{format.lower()}", buf.getvalue(), content_type=f"image/{format.lower()}")


class ImageProcessingPipelineTests(TestCase):
    def setUp(self):
        self.vendor_user = User.objects.create_user(
            email="img_vendor@example.com",
            password="Password123!",
            first_name="Image",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Image Test Store",
            support_email="img@store.in",
            business_address="Mumbai",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Smart Devices")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Smart AI Voice Speaker",
            sku="SPK-AI-01",
            brand="Atmiya Voice",
            base_price=Decimal("3499.00"),
            stock=20,
        )

    def test_webp_conversion_and_thumbnail_generation(self):
        dummy_png = create_dummy_image(format="PNG", size=(1600, 1200))
        
        # 1. Optimize & Convert to WebP
        webp_file = optimize_and_convert_to_webp(dummy_png, max_size=(1200, 1200), quality=80)
        self.assertTrue(webp_file.name.endswith(".webp"))

        # Verify output is valid image
        out_img = Image.open(webp_file)
        self.assertEqual(out_img.format, "WEBP")
        self.assertLessEqual(out_img.width, 1200)
        self.assertLessEqual(out_img.height, 1200)

        # 2. Generate Square Thumbnail
        thumb_file = generate_thumbnail(dummy_png, size=(150, 150))
        thumb_img = Image.open(thumb_file)
        self.assertEqual(thumb_img.size, (150, 150))

    def test_bulk_product_image_upload_and_primary_assignment(self):
        img1 = create_dummy_image(format="JPEG", color=(0, 255, 0))
        img2 = create_dummy_image(format="PNG", color=(0, 0, 255))

        images = bulk_upload_product_images(product=self.product, images_list=[img1, img2])
        self.assertEqual(len(images), 2)

        # First image must be set as primary
        self.assertTrue(images[0].is_primary)
        self.assertFalse(images[1].is_primary)
        self.assertEqual(images[0].display_order, 0)
        self.assertEqual(images[1].display_order, 1)

    def test_physical_file_cleanup_on_delete_signal(self):
        img_file = create_dummy_image()
        prod_img = save_optimized_product_image(product=self.product, image_file=img_file)
        file_path = prod_img.image.path
        
        self.assertTrue(os.path.isfile(file_path))

        # Delete database record
        prod_img.delete()

        # Physical file should be purged by post_delete signal
        self.assertFalse(os.path.isfile(file_path))
