from decimal import Decimal
from django.core.management.base import BaseCommand
from apps.accounts.models import User, Address

class Command(BaseCommand):
    help = "Seeds initial demo users and addresses for Atmiya platform."

    def handle(self, *args, **options):
        self.stdout.write("Seeding initial users...")

        # 1. Admin Superuser
        admin_email = "admin@atmiya.com"
        if not User.objects.filter(email=admin_email).exists():
            admin_user = User.objects.create_superuser(
                email=admin_email,
                password="AdminPassword123!",
                first_name="Atmiya",
                last_name="SuperAdmin",
                role=User.Role.ADMIN,
                is_verified=True,
            )
            self.stdout.write(self.style.SUCCESS(f"Created Admin: {admin_email} (Password: AdminPassword123!)"))
        else:
            self.stdout.write(f"Admin {admin_email} already exists.")

        # 2. Demo Customer
        customer_email = "customer@atmiya.com"
        if not User.objects.filter(email=customer_email).exists():
            customer = User.objects.create_user(
                email=customer_email,
                password="CustomerPassword123!",
                first_name="Aarav",
                last_name="Patel",
                phone_number="+91 9876543210",
                role=User.Role.CUSTOMER,
                is_verified=True,
            )
            # Create default address for customer
            Address.objects.create(
                user=customer,
                full_name="Aarav Patel",
                phone_number="9876543210",
                address_line_1="402, Shivalik High Street",
                address_line_2="Near IIM Cross Roads, Vastrapur",
                landmark="Opposite Alpha One Mall",
                city="Ahmedabad",
                state="Gujarat",
                postal_code="380015",
                country="India",
                address_type=Address.AddressType.SHIPPING,
                is_default=True,
            )
            self.stdout.write(self.style.SUCCESS(f"Created Customer: {customer_email} (Password: CustomerPassword123!)"))
        else:
            self.stdout.write(f"Customer {customer_email} already exists.")

        # 3. Demo Vendors (5 realistic vendors)
        vendors_data = [
            {
                "email": "vendor.tech@atmiya.com",
                "first_name": "Rajesh",
                "last_name": "Shah",
                "phone": "+91 9823456789",
                "store_name": "Apex Electronics & Gadgets",
                "description": "Authorized dealer for premium smartphones, gaming laptops, wireless audio, and smart home appliances.",
                "support_email": "support@apexgadgets.in",
                "support_phone": "+91 9823456789",
                "address": "401 Cyber Heights, SG Highway, Ahmedabad, Gujarat 380054",
                "tax_number": "24ABCDE1234F1Z5",
                "commission": 8.50,
            },
            {
                "email": "vendor.fashion@atmiya.com",
                "first_name": "Pooja",
                "last_name": "Mehta",
                "phone": "+91 9876501234",
                "store_name": "Vogue Trendz Lifestyle",
                "description": "Curated ethnic couture, designer sarees, western partywear, and handcrafted vegan leather accessories.",
                "support_email": "care@voguetrendz.in",
                "support_phone": "+91 9876501234",
                "address": "12 Fashion Street, Bandra West, Mumbai, Maharashtra 400050",
                "tax_number": "27FGHIJ5678K1Z2",
                "commission": 12.00,
            },
            {
                "email": "vendor.home@atmiya.com",
                "first_name": "Vikram",
                "last_name": "Singh",
                "phone": "+91 9811223344",
                "store_name": "Urban Living Decor & Kitchen",
                "description": "Modern minimalist solid wood furniture, non-stick cookware, aroma diffusers, and luxury bed linen.",
                "support_email": "hello@urbanliving.in",
                "support_phone": "+91 9811223344",
                "address": "Plot 88, Okhla Industrial Area Phase III, New Delhi 110020",
                "tax_number": "07KLMNO9012P1Z8",
                "commission": 10.00,
            },
            {
                "email": "vendor.organic@atmiya.com",
                "first_name": "Kavita",
                "last_name": "Reddy",
                "phone": "+91 9700112233",
                "store_name": "Pure Roots Organic & Wellness",
                "description": "Certified organic farm honey, cold-pressed oils, herbal teas, and chemical-free wellness supplements.",
                "support_email": "orders@pureroots.in",
                "support_phone": "+91 9700112233",
                "address": "Green Acres Farm, Near Outer Ring Road, Hyderabad, Telangana 500075",
                "tax_number": "36QRSTU3456V1Z4",
                "commission": 9.00,
            },
            {
                "email": "vendor.beauty@atmiya.com",
                "first_name": "Ananya",
                "last_name": "Deshmukh",
                "phone": "+91 9933445566",
                "store_name": "Glow Essence Skincare",
                "description": "Dermatologist-tested serums, botanical sunscreen, Korean beauty essentials, and cruelty-free makeup.",
                "support_email": "care@glowessence.in",
                "support_phone": "+91 9933445566",
                "address": "Tower B, Koregaon Park Plaza, Pune, Maharashtra 411001",
                "tax_number": "27WXYZ07890A1Z9",
                "commission": 11.50,
            },
        ]

        from django.utils import timezone
        from apps.vendors.models import Vendor
        from apps.catalog.models import Category, Product, ProductVariant

        # 4. Seed Hierarchical Categories
        categories_map = {}
        category_tree = [
            {
                "name": "Electronics",
                "icon": "bi-laptop",
                "sub": ["Mobiles & Tablets", "Laptops & Computers", "Audio & Headphones", "Smartwatches & Wearables", "Cameras & Photography"],
            },
            {
                "name": "Fashion",
                "icon": "bi-bag-heart",
                "sub": ["Men's Clothing", "Women's Ethnic Wear", "Footwear", "Watches & Accessories", "Bags & Luggage"],
            },
            {
                "name": "Home & Kitchen",
                "icon": "bi-house-door",
                "sub": ["Cookware & Dining", "Home Decor", "Furniture", "Bedding & Linen", "Home Appliances"],
            },
            {
                "name": "Beauty & Personal Care",
                "icon": "bi-flower1",
                "sub": ["Skincare", "Haircare", "Fragrances", "Makeup", "Men's Grooming"],
            },
            {
                "name": "Grocery & Gourmet Foods",
                "icon": "bi-basket",
                "sub": ["Organic Honey & Spices", "Cold Pressed Oils", "Dry Fruits & Nuts", "Tea & Coffee", "Health Foods"],
            },
        ]

        for cat_info in category_tree:
            parent_cat, _ = Category.objects.get_or_create(
                name=cat_info["name"],
                defaults={"icon": cat_info["icon"], "description": f"Shop {cat_info['name']} on Atmiya."}
            )
            categories_map[cat_info["name"]] = parent_cat
            for sub_name in cat_info["sub"]:
                sub_cat, _ = Category.objects.get_or_create(
                    name=sub_name,
                    parent=parent_cat,
                    defaults={"icon": cat_info["icon"], "description": f"Shop {sub_name} in {cat_info['name']}."}
                )
                categories_map[sub_name] = sub_cat

        self.stdout.write(self.style.SUCCESS(f"Created {Category.objects.count()} Categories & Subcategories."))

        # 5. Seed 50 Realistic Products across 5 Vendors
        v_tech = Vendor.objects.get(store_name="Apex Electronics & Gadgets")
        v_fashion = Vendor.objects.get(store_name="Vogue Trendz Lifestyle")
        v_home = Vendor.objects.get(store_name="Urban Living Decor & Kitchen")
        v_organic = Vendor.objects.get(store_name="Pure Roots Organic & Wellness")
        v_beauty = Vendor.objects.get(store_name="Glow Essence Skincare")

        products_data = [
            # Tech Store (Apex Electronics)
            (v_tech, "Mobiles & Tablets", "Apple iPhone 15 Pro Max", "APPL-IP15PM", "Apple", "6.7-inch Super Retina XDR display with ProMotion. A17 Pro chip with 6-core GPU. 48MP Main camera with 5x Telephoto optical zoom. Titanium aerospace-grade design.", 159900, 149900, True, 4.8, 128, True, [
                ("256GB / Natural Titanium", "APPL-IP15PM-256-NAT", 159900, 149900, 15, "Natural Titanium", "256GB"),
                ("512GB / Blue Titanium", "APPL-IP15PM-512-BLU", 179900, 169900, 8, "Blue Titanium", "512GB"),
                ("1TB / Black Titanium", "APPL-IP15PM-1TB-BLK", 199900, 189900, 4, "Black Titanium", "1TB"),
            ]),
            (v_tech, "Mobiles & Tablets", "Samsung Galaxy S24 Ultra 5G", "SMSG-S24U", "Samsung", "Galaxy AI is here. 200MP camera with Quad Tele System. Snapdragon 8 Gen 3 for Galaxy processor. Built-in S Pen.", 129999, 119999, True, 4.7, 95, True, [
                ("12GB / 256GB Titanium Gray", "SMSG-S24U-256-GRY", 129999, 119999, 20, "Titanium Gray", "256GB"),
                ("12GB / 512GB Titanium Black", "SMSG-S24U-512-BLK", 139999, 129999, 10, "Titanium Black", "512GB"),
            ]),
            (v_tech, "Mobiles & Tablets", "OnePlus 12 5G", "1PLS-12", "OnePlus", "Snapdragon 8 Gen 3, 50MP Sony LYT-808 with OIS, 100W SUPERVOOC charging with 5400mAh battery.", 64999, 59999, False, 4.6, 64, False, []),
            (v_tech, "Mobiles & Tablets", "Google Pixel 8 Pro", "GOOG-P8P", "Google", "Google Tensor G3 chip, fully upgraded pro triple cameras, 6.7-inch Super Actua display, Temperature sensor.", 106999, 94999, False, 4.5, 48, False, []),
            (v_tech, "Laptops & Computers", "Apple MacBook Air 15-inch M3", "APPL-MBA15-M3", "Apple", "Strikingly thin design with blazing-fast M3 chip. Up to 18 hours of battery life. Liquid Retina display.", 134900, 124900, True, 4.9, 82, True, [
                ("8GB / 256GB Midnight", "APPL-MBA15-M3-256", 134900, 124900, 12, "Midnight", "256GB"),
                ("16GB / 512GB Space Gray", "APPL-MBA15-M3-512", 154900, 144900, 6, "Space Gray", "512GB"),
            ]),
            (v_tech, "Laptops & Computers", "ASUS ROG Zephyrus G16 OLED Gaming", "ASUS-ROG-G16", "ASUS", "Intel Core Ultra 9, NVIDIA GeForce RTX 4080, 2.5K 240Hz ROG Nebula OLED display, CNC aluminum chassis.", 249990, 229990, False, 4.8, 31, False, []),
            (v_tech, "Laptops & Computers", "Dell XPS 13 Plus Core i7", "DELL-XPS13P", "Dell", "13.4-inch 3.5K OLED touch screen, 13th Gen Intel Core i7-1360P, 16GB LPDDR5 RAM, 1TB PCIe NVMe SSD.", 168000, 149000, False, 4.4, 22, False, []),
            (v_tech, "Laptops & Computers", "HP Pavilion Plus 14 AMD Ryzen 7", "HP-PAV-14", "HP", "AMD Ryzen 7 7840H processor, 2.8K OLED display, 16GB LPDDR5x RAM, 1TB SSD, 5MP IR Camera with shutter.", 79999, 69999, False, 4.3, 19, False, []),
            (v_tech, "Audio & Headphones", "Sony WH-1000XM5 Wireless ANC Headphones", "SONY-WH1000XM5", "Sony", "Industry-leading noise cancellation with 8 microphones and Auto NC Optimizer. 30 hours battery life.", 34990, 26990, True, 4.8, 142, True, [
                ("Black", "SONY-XM5-BLK", 34990, 26990, 25, "Black", "Over-Ear"),
                ("Silver", "SONY-XM5-SLV", 34990, 26990, 18, "Silver", "Over-Ear"),
                ("Midnight Blue", "SONY-XM5-MBLU", 34990, 28990, 10, "Midnight Blue", "Over-Ear"),
            ]),
            (v_tech, "Audio & Headphones", "Apple AirPods Pro (2nd Generation) USB-C", "APPL-APP2-USBC", "Apple", "H2 chip for smarter noise cancellation and 3D sound. Adaptive Audio and Transparency mode.", 24900, 21900, False, 4.7, 210, False, []),
            (v_tech, "Smartwatches & Wearables", "Apple Watch Ultra 2 GPS + Cellular", "APPL-AW-ULTRA2", "Apple", "Rugged 49mm titanium case, Precision dual-frequency GPS, up to 36 hours battery life, 100m water resistant.", 89900, 84900, False, 4.8, 77, False, []),
            (v_tech, "Smartwatches & Wearables", "Samsung Galaxy Watch6 Classic 47mm", "SMSG-GW6C", "Samsung", "Rotating bezel, sapphire crystal glass, Advanced Sleep Coaching, ECG and blood pressure monitoring.", 40999, 33999, False, 4.5, 45, False, []),

            # Fashion Store (Vogue Trendz Lifestyle)
            (v_fashion, "Women's Ethnic Wear", "Royal Banarasi Silk Zari Saree", "VOG-SAR-BAN01", "Vogue Heritage", "Handwoven pure Katan Banarasi silk saree with intricate golden zari floral motifs. Includes unstitched blouse piece.", 14999, 8999, True, 4.9, 86, True, [
                ("Crimson Red", "VOG-SAR-BAN01-RED", 14999, 8999, 12, "Red", "Free Size"),
                ("Emerald Green", "VOG-SAR-BAN01-GRN", 14999, 8999, 8, "Green", "Free Size"),
                ("Royal Navy", "VOG-SAR-BAN01-NAV", 14999, 8999, 6, "Navy", "Free Size"),
            ]),
            (v_fashion, "Women's Ethnic Wear", "Embroidered Anarkali Kurta Set with Dupatta", "VOG-ANAR-02", "Vogue Trendz", "Chikankari hand embroidery on premium georgette fabric with santoon inner and organza dupatta.", 6999, 3499, False, 4.6, 52, True, [
                ("Size: M", "VOG-ANAR-02-M", 6999, 3499, 15, "Pastel Pink", "M"),
                ("Size: L", "VOG-ANAR-02-L", 6999, 3499, 20, "Pastel Pink", "L"),
                ("Size: XL", "VOG-ANAR-02-XL", 6999, 3499, 10, "Pastel Pink", "XL"),
            ]),
            (v_fashion, "Men's Clothing", "Tailored Fit Pure Linen Casual Shirt", "VOG-LIN-SH01", "Vogue Men", "100% French linen long sleeve shirt, button-down collar, breathable weave ideal for Indian summers.", 3499, 1999, False, 4.5, 39, True, [
                ("White / M", "VOG-LIN-SH01-WHT-M", 3499, 1999, 20, "White", "M"),
                ("White / L", "VOG-LIN-SH01-WHT-L", 3499, 1999, 25, "White", "L"),
                ("Sky Blue / M", "VOG-LIN-SH01-BLU-M", 3499, 1999, 15, "Sky Blue", "M"),
                ("Sky Blue / L", "VOG-LIN-SH01-BLU-L", 3499, 1999, 18, "Sky Blue", "L"),
            ]),
            (v_fashion, "Men's Clothing", "Italian Wool Blend Bandhgala Jodhpuri Suit", "VOG-JODH-01", "Vogue Royal", "Classic tailored bandhgala jacket with matching trousers, metallic crested buttons, satin lining.", 18999, 12999, True, 4.8, 18, False, []),
            (v_fashion, "Footwear", "Handcrafted Goodyear Welted Leather Oxford Shoes", "VOG-OXF-01", "Vogue Artisan", "Full grain Italian calfskin leather, leather sole with rubber heel insert, Goodyear welted construction.", 8999, 5499, False, 4.7, 28, False, []),
            (v_fashion, "Footwear", "Comfort Knit Breathable Running Sneakers", "VOG-SNK-02", "Vogue Active", "Engineered mesh upper, responsive high-rebound foam midsole, anti-slip rubber outsole.", 4499, 2499, False, 4.4, 43, False, []),
            (v_fashion, "Bags & Luggage", "Full-Grain Leather Duffle Travel Bag", "VOG-BAG-DUF", "Vogue Leather", "Spacious 45L weekend holdall with brass hardware, detachable padded shoulder strap, shoe compartment.", 9999, 6499, False, 4.8, 35, False, []),
            (v_fashion, "Watches & Accessories", "Automatic Skeleton Mechanical Dress Watch", "VOG-WTC-SKEL", "Vogue Horology", "Self-winding mechanical movement, scratch-resistant sapphire crystal glass, genuine leather strap.", 12499, 7999, False, 4.6, 26, False, []),

            # Home & Kitchen Store (Urban Living Decor & Kitchen)
            (v_home, "Cookware & Dining", "Tri-Ply Stainless Steel 5-Piece Cookware Set", "URB-CKW-5P", "Urban Chef", "Heavy gauge 18/8 food grade steel, aluminum core for uniform heat distribution, induction compatible.", 8999, 5499, True, 4.8, 67, False, []),
            (v_home, "Cookware & Dining", "Handmade Ceramic Stoneware 16-Piece Dinner Set", "URB-DIN-16P", "Urban Living", "Microwave, dishwasher and oven safe stoneware plates and bowls with artisan glazed finish.", 6499, 3999, False, 4.7, 44, False, []),
            (v_home, "Home Decor", "Nordic Solid Teak Wood Floor Lamp with Linen Shade", "URB-DEC-LMP", "Urban Living", "Hand-turned natural teak tripod frame with textured off-white Belgian linen drum shade.", 5999, 3799, False, 4.6, 29, False, []),
            (v_home, "Home Decor", "Handwoven Moroccan Wool Area Rug 5x7 Ft", "URB-RUG-MOR", "Urban Living", "100% natural New Zealand wool, geometric tribal diamond pattern, plush 1.2-inch pile height.", 15999, 9999, False, 4.9, 16, False, []),
            (v_home, "Furniture", "Solid Sheesham Wood 6-Seater Dining Table", "URB-FURN-DIN6", "Urban Craft", "Premium Indian Rosewood dining table with honey oak matte finish, mortise & tenon joints.", 32999, 21999, True, 4.7, 14, False, []),
            (v_home, "Furniture", "Ergonomic High-Back Executive Mesh Office Chair", "URB-FURN-CHR", "Urban Ergonomics", "Synchronized tilt mechanism with 3-position lock, adjustable lumbar support, 4D armrests.", 14999, 8999, False, 4.6, 53, False, []),
            (v_home, "Bedding & Linen", "1000 Thread Count Egyptian Cotton King Bed Sheet Set", "URB-BED-1000TC", "Urban Luxury", "Sateen weave ultra-soft long staple Egyptian cotton with 2 matching pillow covers.", 5499, 3299, False, 4.8, 38, False, []),
            (v_home, "Home Appliances", "Smart Inverter Top Load Dishwasher 14 Place", "URB-APPL-DW14", "Urban Tech", "Hygiene wash at 70°C, 8 washing programs, half load eco-mode, ultra silent 44dB operation.", 48990, 36990, False, 4.5, 23, False, []),
            (v_home, "Home Appliances", "Digital Air Fryer with Dual Heating Technology 6L", "URB-APPL-AF6", "Urban Chef", "Rapid air convection with transparent viewing window, 12 presets, non-stick ceramic basket.", 9999, 6499, False, 4.7, 72, False, []),

            # Organic & Wellness Store (Pure Roots Organic)
            (v_organic, "Organic Honey & Spices", "Raw Himalayan Wild Forest Honey 500g", "ROOT-HNY-500", "Pure Roots", "Unprocessed, unpasteurized monofloral honey collected from wild hives in Kashmir valleys.", 650, 499, True, 4.9, 134, False, []),
            (v_organic, "Organic Honey & Spices", "Kashmir Mogra Saffron (Kesar) 1g A++ Grade", "ROOT-SAF-1G", "Pure Roots", "100% pure certified Grade 1 Kashmiri Lacha saffron strands with highest safranal content.", 750, 599, False, 4.9, 98, False, []),
            (v_organic, "Organic Honey & Spices", "Organic Lakadong Turmeric Powder (9% Curcumin) 250g", "ROOT-TUR-250", "Pure Roots", "Sourced from Jaintia Hills, Meghalaya with guaranteed high curcumin potency.", 350, 275, False, 4.8, 76, False, []),
            (v_organic, "Cold Pressed Oils", "Wood Pressed Yellow Mustard Oil 1 Litre", "ROOT-OIL-MUS1L", "Pure Roots", "Kachi Ghani cold pressed in traditional wooden Kolhu to retain natural aroma and pungent kick.", 399, 299, False, 4.7, 63, False, []),
            (v_organic, "Cold Pressed Oils", "Cold Pressed Extra Virgin Coconut Oil 500ml", "ROOT-OIL-COC500", "Pure Roots", "Centrifuged cold-processed virgin oil from freshly harvested organic coconuts.", 450, 360, False, 4.8, 88, False, []),
            (v_organic, "Dry Fruits & Nuts", "Premium California Whole Almonds (Badam) 500g", "ROOT-NUT-ALM500", "Pure Roots", "Jumbo grade crunchy whole almonds, 100% natural, vacuum packed for freshness.", 699, 520, False, 4.7, 115, False, []),
            (v_organic, "Dry Fruits & Nuts", "Kashmiri Walnut Kernels (Akhrot Giri) 500g", "ROOT-NUT-WAL500", "Pure Roots", "Snow white halves, high in Omega-3 fatty acids, unsalted and chemical-free.", 899, 699, False, 4.8, 92, False, []),
            (v_organic, "Tea & Coffee", "Single Estate Darjeeling First Flush Black Tea 100g", "ROOT-TEA-DAR100", "Pure Roots", "Spring harvest whole leaf orthodox tea with muscatel floral aroma from Castleton Estate.", 850, 680, False, 4.9, 41, False, []),
            (v_organic, "Tea & Coffee", "Chikmagalur Single Origin Arabica Coffee Beans 250g", "ROOT-COF-ARA250", "Pure Roots", "Medium-dark roasted artisanal coffee beans with notes of dark chocolate and roasted hazelnut.", 550, 440, False, 4.7, 54, False, []),

            # Skincare & Beauty Store (Glow Essence)
            (v_beauty, "Skincare", "Advanced 10% Niacinamide & Zinc Clarifying Serum 30ml", "GLOW-SER-NIA30", "Glow Essence", "Dermatologist-formulated serum to minimize enlarged pores, reduce blemishes and balance sebum.", 699, 499, True, 4.7, 168, False, []),
            (v_beauty, "Skincare", "Hyaluronic Acid 2% + B5 Deep Hydration Booster 30ml", "GLOW-SER-HA30", "Glow Essence", "Multi-molecular weight hyaluronic acid formula penetrating deep layers for plump skin.", 599, 449, False, 4.8, 142, False, []),
            (v_beauty, "Skincare", "Ceramide & Centella Barrier Repair Moisturizer 50g", "GLOW-CRM-CER50", "Glow Essence", "Soothing barrier cream with 5 essential ceramides and Madecassoside for irritated skin.", 749, 575, False, 4.8, 110, False, []),
            (v_beauty, "Skincare", "Ultra-Light Invisible Sunscreen Gel SPF 50 PA++++ 50g", "GLOW-SUN-50G", "Glow Essence", "Zero white cast, non-comedogenic, blue light defense with water resistance up to 80 mins.", 599, 479, False, 4.9, 230, False, []),
            (v_beauty, "Haircare", "Redensyl 3% & Anagain Hair Growth Serum 50ml", "GLOW-HAIR-GROW", "Glow Essence", "Clinically proven peptide complex activating dormant hair follicles for increased hair density.", 999, 749, True, 4.6, 95, False, []),
            (v_beauty, "Haircare", "Argan Oil & Keratin Deep Conditioning Hair Mask 200g", "GLOW-HAIR-MSK", "Glow Essence", "Intensive repair mask for color-treated and heat-damaged dry hair with Moroccan argan oil.", 849, 599, False, 4.7, 62, False, []),
            (v_beauty, "Fragrances", "Oud Wood & Amber Eau De Parfum 100ml", "GLOW-PERF-OUD", "Glow Essence", "Long-lasting unisex luxury fragrance with opening notes of cardamom, rosewood and smoky oud.", 2499, 1749, False, 4.8, 79, False, []),
            (v_beauty, "Fragrances", "Aqua Marine & Bergamot Fresh Citrus Cologne 100ml", "GLOW-PERF-AQU", "Glow Essence", "Crisp oceanic scent with sparkling Italian bergamot, sea salt, and white musk undertones.", 1899, 1299, False, 4.6, 58, False, []),
            (v_beauty, "Men's Grooming", "Tea Tree & Vitamin E Beard Growth Oil 30ml", "GLOW-MEN-BEARD", "Glow Essence", "Non-greasy fast-absorbing conditioning oil for soft, itch-free and thicker beard growth.", 499, 349, False, 4.5, 47, False, []),
            (v_beauty, "Men's Grooming", "Charcoal & Volcanic Clay Deep Pore Face Wash 100ml", "GLOW-MEN-WASH", "Glow Essence", "Detoxifying daily face wash that lifts dirt, dead skin and excess oil without stripping moisture.", 349, 249, False, 4.6, 68, False, []),
        ]

        created_products_count = 0
        for p_data in products_data:
            vendor, cat_name, name, sku, brand, desc, base_p, disc_p, is_feat, rating, reviews, has_vars, variants_info = p_data
            category = categories_map.get(cat_name) or Category.objects.filter(name__icontains=cat_name.split()[0]).first()

            if not Product.objects.filter(sku=sku).exists():
                product = Product.objects.create(
                    vendor=vendor,
                    category=category,
                    name=name,
                    sku=sku,
                    brand=brand,
                    description=desc,
                    base_price=Decimal(str(base_p)),
                    discount_price=Decimal(str(disc_p)) if disc_p else None,
                    is_featured=is_feat,
                    is_active=True,
                    has_variants=has_vars,
                    stock=25 if not has_vars else 0,
                    average_rating=Decimal(str(rating)),
                    total_reviews=reviews,
                )
                for var_info in variants_info:
                    v_name, v_sku, v_price, v_disc, v_stock, v_color, v_size = var_info
                    ProductVariant.objects.create(
                        product=product,
                        name=v_name,
                        sku=v_sku,
                        price=Decimal(str(v_price)),
                        discount_price=Decimal(str(v_disc)) if v_disc else None,
                        stock=v_stock,
                        color=v_color,
                        size=v_size,
                        is_active=True,
                    )
                created_products_count += 1

        self.stdout.write(self.style.SUCCESS(f"Seeded {created_products_count} Products with full attributes & variants."))

        # 6. Seed Promotional Coupons
        from datetime import timedelta
        from apps.promotions.models import Coupon

        now = timezone.now()
        cat_fashion = Category.objects.filter(name="Fashion").first()
        coupons_data = [
            ("WELCOME100", "Welcome Bonus - Flat ₹100 Off", Coupon.DiscountType.FLAT, Decimal("100.00"), Decimal("499.00"), None, None, None),
            ("ATMIYA20", "Festival Offer - 20% Off All Orders", Coupon.DiscountType.PERCENTAGE, Decimal("20.00"), Decimal("999.00"), Decimal("500.00"), None, None),
            ("TECHSAVE500", "Apex Electronics Mega Voucher", Coupon.DiscountType.FLAT, Decimal("500.00"), Decimal("2999.00"), None, v_tech, None),
            ("FASHION25", "Vogue Fashion Spree - 25% Off", Coupon.DiscountType.PERCENTAGE, Decimal("25.00"), Decimal("1499.00"), Decimal("750.00"), None, cat_fashion),
            ("ORGANIC15", "Pure Roots Wellness 15% Savings", Coupon.DiscountType.PERCENTAGE, Decimal("15.00"), Decimal("599.00"), Decimal("300.00"), v_organic, None),
        ]

        created_coupons = 0
        for code, title, dtype, dval, min_p, max_d, vend, cat in coupons_data:
            if not Coupon.objects.filter(code=code).exists():
                Coupon.objects.create(
                    code=code,
                    title=title,
                    discount_type=dtype,
                    discount_value=dval,
                    min_purchase_amount=min_p,
                    max_discount_amount=max_d,
                    vendor=vend,
                    category=cat,
                    valid_from=now - timedelta(days=2),
                    valid_to=now + timedelta(days=60),
                    usage_limit_total=500,
                    usage_limit_per_user=2,
                    is_active=True,
                )
                created_coupons += 1

        self.stdout.write(self.style.SUCCESS(f"Seeded {created_coupons} Promotional Coupons & Vouchers."))
        self.stdout.write(self.style.SUCCESS("Phase 6 seeding completed successfully!"))
