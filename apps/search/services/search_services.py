import logging
from typing import Optional
from django.utils import timezone
from apps.accounts.models import User
from apps.search.models import SearchQueryLog

logger = logging.getLogger(__name__)

def log_search_query(
    *,
    query: str,
    results_count: int,
    user: Optional[User] = None,
    session_key: Optional[str] = None,
) -> Optional[SearchQueryLog]:
    """
    Logs user search execution with de-duplication within a 2-minute window.
    """
    clean_query = query.strip()
    if not clean_query:
        return None

    # Check recent identical query
    recent = SearchQueryLog.objects.filter(
        query__iexact=clean_query,
        user=user if user and user.is_authenticated else None,
        session_key=session_key if (not user or not user.is_authenticated) else "",
        searched_at__gte=timezone.now() - timezone.timedelta(minutes=2),
    ).first()

    if recent:
        return recent

    return SearchQueryLog.objects.create(
        query=clean_query,
        results_count=results_count,
        user=user if user and user.is_authenticated else None,
        session_key=session_key if (not user or not user.is_authenticated) else "",
    )
