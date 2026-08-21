from django.shortcuts import redirect, get_object_or_404
from django.views.generic import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.http import JsonResponse

from apps.catalog.models import Product
from apps.reviews.models import Review
from apps.reviews.services import (
    create_or_update_review,
    vote_review_helpful,
    add_vendor_reply,
)

class CreateReviewView(LoginRequiredMixin, View):
    """
    Submits a customer product review.
    """
    def post(self, request, slug, *args, **kwargs):
        product = get_object_or_404(Product, slug=slug)
        rating = request.POST.get("rating")
        title = request.POST.get("title", "")
        comment = request.POST.get("comment", "")
        images = request.FILES.getlist("images")

        try:
            rating = int(rating)
            create_or_update_review(
                user=request.user,
                product=product,
                rating=rating,
                title=title,
                comment=comment,
                images=images,
            )
            messages.success(request, _("Thank you! Your review has been published."))
        except Exception as e:
            messages.error(request, str(e))

        return redirect("catalog:product_detail", slug=product.slug)


class VoteHelpfulView(LoginRequiredMixin, View):
    """
    Records customer helpful upvote.
    """
    def post(self, request, review_id, *args, **kwargs):
        review = get_object_or_404(Review, id=review_id)
        try:
            voted = vote_review_helpful(user=request.user, review_id=review.id)
            if voted:
                messages.success(request, _("Thank you for your feedback."))
            else:
                messages.info(request, _("You have already voted on this review."))
        except Exception as e:
            messages.error(request, str(e))

        return redirect("catalog:product_detail", slug=review.product.slug)


class VendorReplyView(LoginRequiredMixin, View):
    """
    Allows store owners to post official seller responses to customer reviews.
    """
    def post(self, request, review_id, *args, **kwargs):
        review = get_object_or_404(Review, id=review_id)
        reply_text = request.POST.get("reply_text", "")

        try:
            add_vendor_reply(
                vendor_user=request.user,
                review_id=review.id,
                reply_text=reply_text,
            )
            messages.success(request, _("Seller reply posted successfully."))
        except Exception as e:
            messages.error(request, str(e))

        return redirect("catalog:product_detail", slug=review.product.slug)
