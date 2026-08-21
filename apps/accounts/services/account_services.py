from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from apps.accounts.models import User, Address

@transaction.atomic
def register_user(
    *,
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    role: str = User.Role.CUSTOMER,
    phone_number: str = "",
) -> User:
    """
    Service to register a new user account with transaction safety.
    """
    email = email.lower().strip()
    if User.objects.filter(email__iexact=email).exists():
        raise ValidationError({"email": _("A user with this email address already exists.")})

    user = User.objects.create_user(
        email=email,
        password=password,
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        role=role,
        phone_number=phone_number.strip(),
    )
    return user


@transaction.atomic
def update_user_profile(
    *,
    user: User,
    first_name: str,
    last_name: str,
    phone_number: str,
    avatar=None,
) -> User:
    """
    Updates basic user profile details.
    """
    user.first_name = first_name.strip()
    user.last_name = last_name.strip()
    user.phone_number = phone_number.strip()
    if avatar:
        user.avatar = avatar
    user.save()
    return user


@transaction.atomic
def create_user_address(
    *,
    user: User,
    full_name: str,
    phone_number: str,
    address_line_1: str,
    address_line_2: str = "",
    landmark: str = "",
    city: str,
    state: str,
    postal_code: str,
    country: str = "India",
    address_type: str = Address.AddressType.SHIPPING,
    is_default: bool = False,
) -> Address:
    """
    Creates a new delivery or billing address for a user.
    """
    address = Address.objects.create(
        user=user,
        full_name=full_name.strip(),
        phone_number=phone_number.strip(),
        address_line_1=address_line_1.strip(),
        address_line_2=address_line_2.strip(),
        landmark=landmark.strip(),
        city=city.strip(),
        state=state.strip(),
        postal_code=postal_code.strip(),
        country=country.strip(),
        address_type=address_type,
        is_default=is_default,
    )
    return address


@transaction.atomic
def update_user_address(
    *,
    address: Address,
    full_name: str,
    phone_number: str,
    address_line_1: str,
    address_line_2: str = "",
    landmark: str = "",
    city: str,
    state: str,
    postal_code: str,
    country: str = "India",
    address_type: str = None,
    is_default: bool = None,
) -> Address:
    """
    Updates an existing user address.
    """
    address.full_name = full_name.strip()
    address.phone_number = phone_number.strip()
    address.address_line_1 = address_line_1.strip()
    address.address_line_2 = address_line_2.strip()
    address.landmark = landmark.strip()
    address.city = city.strip()
    address.state = state.strip()
    address.postal_code = postal_code.strip()
    address.country = country.strip()
    
    if address_type is not None:
        address.address_type = address_type
    if is_default is not None:
        address.is_default = is_default

    address.save()
    return address


@transaction.atomic
def delete_user_address(*, address: Address) -> None:
    """
    Safely deletes an address and ensures another address becomes default if needed.
    """
    user = address.user
    addr_type = address.address_type
    was_default = address.is_default

    address.delete()

    if was_default:
        next_default = Address.objects.filter(user=user, address_type=addr_type).order_by("-created_at").first()
        if next_default:
            next_default.is_default = True
            next_default.save()


@transaction.atomic
def set_default_address(*, user: User, address_id: int) -> Address:
    """
    Marks a specific address as default for its type.
    """
    address = Address.objects.get(id=address_id, user=user)
    address.is_default = True
    address.save()
    return address
