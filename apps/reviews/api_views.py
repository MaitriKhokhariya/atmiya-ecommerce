from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema

from apps.catalog.models import Product
from apps.reviews.models import Review
from apps.reviews.serializers import ReviewSerializer, CreateReviewSerializer, VendorReplySerializer
from apps.reviews.selectors import get_approved_reviews_for_product
from apps.reviews.services import (
    create_or_update_review,
    vote_review_helpful,
    add_vendor_reply,
)

class APIProductReviewListView(generics.ListAPIView):
    """
    List all customer reviews for a specific product.
    """
    serializer_class = ReviewSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        product_slug = self.kwargs.get("slug")
        product = get_object_or_404(Product, slug=product_slug)
        return get_approved_reviews_for_product(product=product)

    @extend_schema(summary="List approved customer reviews for a product")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class APICreateReviewView(APIView):
    """
    Post or update a customer review for a product.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=CreateReviewSerializer, responses={200: ReviewSerializer}, summary="Submit customer product review")
    def post(self, request):
        serializer = CreateReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product = get_object_or_404(Product, id=serializer.validated_data["product_id"])

        review = create_or_update_review(
            user=request.user,
            product=product,
            rating=serializer.validated_data["rating"],
            title=serializer.validated_data["title"],
            comment=serializer.validated_data["comment"],
        )
        return Response(ReviewSerializer(review).data, status=status.HTTP_200_OK)


class APIVoteHelpfulView(APIView):
    """
    Upvote a review as helpful.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=None,
        responses={200: {"type": "object", "properties": {"success": {"type": "boolean"}, "new_vote": {"type": "boolean"}}}},
        summary="Vote a review as helpful",
        tags=["reviews"],
    )
    def post(self, request, review_id):
        try:
            voted = vote_review_helpful(user=request.user, review_id=review_id)
            return Response({"success": True, "new_vote": voted})
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class APIVendorReplyView(APIView):
    """
    Seller reply to a customer review.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=VendorReplySerializer, responses={200: ReviewSerializer}, summary="Post seller reply to a review")
    def post(self, request, review_id):
        serializer = VendorReplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            review = add_vendor_reply(
                vendor_user=request.user,
                review_id=review_id,
                reply_text=serializer.validated_data["reply_text"],
            )
            return Response(ReviewSerializer(review).data)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
