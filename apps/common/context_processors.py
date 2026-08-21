def site_settings(request):
    """
    Exposes global platform settings to all Django templates.
    """
    return {
        "SITE_NAME": "Atmiya",
        "SITE_TAGLINE": "India's Premier Multi-Vendor Marketplace",
        "CURRENCY_SYMBOL": "₹",
    }
