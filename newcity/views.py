import base64
import hashlib
import hmac
import json
import logging
import smtplib
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal, InvalidOperation

from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.views.decorators.http import require_POST
from django.db.models import Q
from .models import PollutionReport, CleanupChallenge, Volunteer, GovernmentOfficial, Event, RSVP, EcoProduct, EcoOrder, Donation
from .forms import EventForm, VolunteerApplicationForm

logger = logging.getLogger(__name__)


class RazorpayAPIError(Exception):
    pass


def _razorpay_configured():
    return bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)


def _razorpay_api_request(method, path, payload=None):
    credentials = f'{settings.RAZORPAY_KEY_ID}:{settings.RAZORPAY_KEY_SECRET}'.encode('utf-8')
    authorization = base64.b64encode(credentials).decode('ascii')
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    request = urllib.request.Request(
        f'https://api.razorpay.com/v1{path}',
        data=data,
        headers={
            'Authorization': f'Basic {authorization}',
            'Content-Type': 'application/json',
        },
        method=method,
    )

    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        logger.warning('Razorpay API returned HTTP %s.', exc.code)
        raise RazorpayAPIError('The payment provider could not process the request.') from exc
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        logger.warning('Razorpay API request failed.')
        raise RazorpayAPIError('The payment provider could not be reached. Please try again.') from exc

    if not isinstance(result, dict):
        raise RazorpayAPIError('The payment provider returned an invalid response.')
    return result


# Create your views here.
def home(request):
    # Include upcoming published events (show next few) on the home page
    try:
        today = timezone.localdate()
    except Exception:
        # fallback if timezone.localdate is unavailable
        from datetime import date
        today = date.today()

    upcoming_events = Event.objects.filter(is_published=True, date__gte=today).order_by('date')[:4]
    return render(request, 'index.html', {
        'upcoming_events': upcoming_events,
        'donation_checkout_enabled': _razorpay_configured(),
    })

def register(request):
    # Simple registration handling: create a new Django User on POST.
    plants_param = request.GET.get('plants')
    if plants_param is not None:
        plants_off = plants_param.lower() in ('0', 'false', 'no', 'off')
        show_plants = not plants_off
    else:
        show_plants = True

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm = request.POST.get('confirm_password', '')

        if not username or not email or not password or not confirm:
            messages.error(request, 'All fields are required.')
            return render(request, 'register.html', {'show_plants': show_plants})

        if password != confirm:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'register.html', {'show_plants': show_plants})

        if User.objects.filter(username__iexact=username).exists():
            messages.error(request, 'That username is already taken.')
            return render(request, 'register.html', {'show_plants': show_plants})

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, 'An account with that email already exists.')
            return render(request, 'register.html', {'show_plants': show_plants})

        # Create the user
        user = User.objects.create_user(username=username, email=email, password=password)
        user.save()
        messages.success(request, 'Account created — you are now logged in.')
        # Log the user in and redirect home
        login(request, user)
        return redirect('home')

    return render(request, 'register.html', {'show_plants': show_plants})

def login_view(request):
    # Improved login: support login by username or email, trim input, and use messages for feedback
    if request.method == 'POST':
        username_or_email = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(request, username=username_or_email, password=password)
        # If no user found, and the input looks like an email or matches an email, try to resolve to username
        if user is None:
            try:
                u = User.objects.get(email__iexact=username_or_email)
                user = authenticate(request, username=u.username, password=password)
            except User.DoesNotExist:
                user = None

        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            # respect next parameter when present
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('home')

def report_pollution(request):
    """Handle pollution report form submission and display"""
    message = ''
    error = ''
    
    # Check for coordinates from map click
    lat_from_url = request.GET.get('lat')
    lng_from_url = request.GET.get('lng')
    
    if request.method == 'POST':
        location = request.POST.get('location', '').strip()
        pollution_type = request.POST.get('pollution_type', '').strip()
        severity = request.POST.get('severity', 'medium').strip()
        description = request.POST.get('description', '').strip()
        image = request.FILES.get('image', None)
        lat = request.POST.get('latitude', '').strip()
        lon = request.POST.get('longitude', '').strip()
        
        # Validation
        if not location or not pollution_type or not description:
            error = 'Location, pollution type, and description are required.'
        elif image is None:
            error = 'Please upload an image to support your report.'
        elif len(description) < 10:
            error = 'Description must be at least 10 characters long.'
        elif pollution_type not in dict(PollutionReport.POLLUTION_TYPES):
            error = 'Invalid pollution type selected.'
        else:
            # Validate image MIME type and size
            valid_mime_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp']
            if image.content_type not in valid_mime_types:
                error = 'Invalid image format. Only JPG, PNG, GIF, or WebP allowed.'
            elif image.size > 5242880:  # 5MB
                error = 'Image file is too large. Maximum 5MB allowed.'
            elif image.size < 5000:  # too small, likely not a real pollution image
                error = 'Image file is too small. Please upload a real pollution/waste photo.'
            else:
                # Create report
                report = PollutionReport(
                    location=location,
                    pollution_type=pollution_type,
                    severity=severity,
                    description=description,
                    image=image,
                    user=request.user if request.user.is_authenticated else None,
                )
                # parse and set latitude/longitude when provided
                try:
                    if lat:
                        report.latitude = float(lat)
                    if lon:
                        report.longitude = float(lon)
                except ValueError:
                    # ignore parse errors; still save report without coords
                    pass
                report.save()
                message = '✅ Thank you! Your pollution report has been submitted successfully.'
    
    # Get recent reports to display
    recent_reports = PollutionReport.objects.all()[:10]
    pollution_types = PollutionReport.POLLUTION_TYPES
    severity_levels = PollutionReport.SEVERITY_LEVELS
    
    context = {
        'message': message,
        'error': error,
        'recent_reports': recent_reports,
        'pollution_types': pollution_types,
        'severity_levels': severity_levels,
    }
    
    # Add coordinates from URL if present
    if lat_from_url and lng_from_url:
        context['initial_lat'] = lat_from_url
        context['initial_lng'] = lng_from_url
        context['initial_location'] = f"{lat_from_url}, {lng_from_url}"
    
    return render(request, 'report_pollution.html', context)

def pollution_reports_list(request):
    """Display all pollution reports"""
    all_reports = PollutionReport.objects.all()
    filter_type = request.GET.get('type', '')
    
    if filter_type and filter_type in dict(PollutionReport.POLLUTION_TYPES):
        all_reports = all_reports.filter(pollution_type=filter_type)
    
    pollution_types = PollutionReport.POLLUTION_TYPES
    context = {
        'reports': all_reports,
        'pollution_types': pollution_types,
        'selected_type': filter_type,
    }
    return render(request, 'pollution_reports_list.html', context)

def about(request):
    """Static about page"""
    return render(request, 'about.html')

def contact(request):
    """Contact page with a simple form that shows a confirmation message on submit."""
    error = ''
    success = ''
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        message = request.POST.get('message', '').strip()
        if not name or not email or not message:
            error = 'Please provide your name, email and a short message.'
        else:
            # For now we don't send email; just show a thank-you message.
            success = 'Thank you — we received your message and will review it shortly.'
    return render(request, 'contact.html', {'error': error, 'success': success})

def awareness(request):
    """Environmental awareness and education page"""
    return render(request, 'awareness.html', {
        'donation_checkout_enabled': _razorpay_configured(),
    })

# ===== FEATURE 3: BEFORE & AFTER CLEANUP CHALLENGE =====
def cleanup_gallery(request):
    """Display all verified cleanup challenges"""
    cleanups = CleanupChallenge.objects.filter(verification_status='verified').order_by('-verified_at')
    
    context = {
        'cleanups': cleanups,
    }
    return render(request, 'cleanup_gallery.html', context)

@login_required(login_url='login')
def submit_cleanup(request, report_id):
    """Submit a cleanup challenge for a reported pollution site"""
    report = get_object_or_404(PollutionReport, id=report_id)
    error = ''
    success = ''
    
    if request.method == 'POST':
        after_photo = request.FILES.get('after_photo')
        completion_date = request.POST.get('completion_date', '')
        improvement_note = request.POST.get('improvement_note', '')
        
        if not after_photo:
            error = 'Please upload an after cleanup photo.'
        elif not completion_date:
            error = 'Please provide the date the cleanup was completed.'
        else:
            # Validate image
            valid_mime_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp']
            if after_photo.content_type not in valid_mime_types:
                error = 'Invalid image format. Only JPG, PNG, GIF, or WebP allowed.'
            elif after_photo.size > 5242880:  # 5MB
                error = 'Image file is too large. Maximum 5MB allowed.'
            else:
                # Create cleanup challenge
                cleanup = CleanupChallenge(
                    initial_report=report,
                    user=request.user,
                    before_photo=report.image,  # Use the original pollution report image
                    after_photo=after_photo,
                    completion_date=completion_date,
                    improvement_note=improvement_note,
                    verification_status='pending'
                )
                cleanup.save()
                success = '✅ Thank you! Your cleanup proof has been submitted. Awaiting verification. 🌱'
    
    context = {
        'report': report,
        'error': error,
        'success': success,
    }
    return render(request, 'submit_cleanup.html', context)

def volunteer_list(request):
    """Display all volunteers and NSS groups"""
    volunteers = Volunteer.objects.filter(is_active=True)
    bangalore_volunteers = volunteers.filter(location__icontains='Bangalore')
    
    context = {
        'volunteers': volunteers,
        'bangalore_volunteers': bangalore_volunteers,
        'volunteer_types': Volunteer.VOLUNTEER_TYPES,
    }
    return render(request, 'volunteer_list.html', context)

def volunteer_apply(request):
    """Accept volunteer applications for admin review before publishing."""
    if request.method == 'POST':
        form = VolunteerApplicationForm(request.POST)
        if form.is_valid():
            volunteer = form.save(commit=False)
            volunteer.is_active = False
            volunteer.save()
            messages.success(
                request,
                'Your volunteer application was submitted for review. It will appear in the directory after approval.',
            )
            return redirect('volunteer_list')
    else:
        form = VolunteerApplicationForm()

    return render(request, 'volunteer_apply.html', {'form': form})

def volunteer_detail(request, volunteer_id):
    """Display detailed information about a volunteer or NSS group"""
    volunteer = get_object_or_404(Volunteer, id=volunteer_id, is_active=True)
    
    context = {
        'volunteer': volunteer,
    }
    return render(request, 'volunteer_detail.html', context)

def government_list(request):
    """Display all government officials and departments"""
    officials = GovernmentOfficial.objects.filter(is_active=True).order_by('name')

    total_officials = officials.count()
    total_departments = officials.values('department').distinct().count()
    total_jurisdictions = officials.values('jurisdiction_area').distinct().count()

    bangalore_officials = officials.filter(office_location__icontains='Bangalore')

    context = {
        'officials': officials,
        'total_officials': total_officials,
        'total_departments': total_departments,
        'total_jurisdictions': total_jurisdictions,
        'bangalore_officials': bangalore_officials,
        'official_departments': GovernmentOfficial.DEPARTMENT_TYPES,
    }
    return render(request, 'government_list.html', context)


def government_detail(request, official_id):
    """Display detailed information about a government official or department"""
    official = get_object_or_404(GovernmentOfficial, id=official_id, is_active=True)
    
    context = {
        'official': official,
    }
    return render(request, 'government_detail.html', context)

# ===== ECO DONATION MODULE =====
def eco_products(request):
    """Display all available eco-friendly products"""
    products = EcoProduct.objects.filter(is_available=True).order_by('-created_at')
    categories = sorted(list(set(EcoProduct.objects.filter(is_available=True).values_list('category', flat=True))))
    
    category_filter = request.GET.get('category')
    if category_filter:
        products = products.filter(category=category_filter)

    context = {
        'products': products,
        'categories': categories,
        'selected_category': category_filter,
    }
    return render(request, 'eco_products.html', context)


def eco_product_detail(request, product_id):
    """Display detailed view of a specific eco product"""
    product = get_object_or_404(EcoProduct, id=product_id, is_available=True)
    context = {
        'product': product,
    }
    return render(request, 'eco_product_detail.html', context)


@login_required(login_url='login')
def upload_product_image(request, product_id):
    """Feature disabled: eco shop no longer supports direct image upload."""
    messages.warning(request, 'Product image upload has been disabled for Eco Shop.')
    return redirect('eco_products')

def add_to_cart(request, product_id):
    """Add a product to session-based cart"""
    product = get_object_or_404(EcoProduct, id=product_id, is_available=True)
    qty = int(request.POST.get('quantity', 1))
    cart = request.session.get('cart', {})
    key = str(product_id)
    cart[key] = cart.get(key, 0) + qty
    request.session['cart'] = cart
    messages.success(request, f'Added {qty} × {product.name} to cart.')
    return redirect('eco_products')

def view_cart(request):
    """Display current cart contents"""
    cart = request.session.get('cart', {})
    items = []
    total = 0

    # remove stale/removed products from cart session
    for pid in list(cart.keys()):
        try:
            EcoProduct.objects.get(pk=pid)
        except EcoProduct.DoesNotExist:
            del cart[pid]

    request.session['cart'] = cart

    for pid, qty in cart.items():
        try:
            p = EcoProduct.objects.get(pk=pid)
        except EcoProduct.DoesNotExist:
            # already cleaned, but just in case
            continue
        subtotal = p.price * qty
        items.append({'product': p, 'quantity': qty, 'subtotal': subtotal})
        total += subtotal

    return render(request, 'cart.html', {'items': items, 'total': total})

def remove_from_cart(request, product_id):
    """Remove a product from session-based cart"""
    cart = request.session.get('cart', {})
    key = str(product_id)
    if key in cart:
        product = get_object_or_404(EcoProduct, id=product_id)
        qty_removed = cart[key]
        del cart[key]
        request.session['cart'] = cart
        messages.success(request, f'Removed {qty_removed} × {product.name} from cart.')
    else:
        messages.error(request, 'Item not found in cart.')
    return redirect('view_cart')

@login_required(login_url='login')
def checkout(request):
    """Process cart checkout, create orders and clear cart"""
    cart = request.session.get('cart', {})
    if not cart:
        messages.error(request, 'Your cart is empty.')
        return redirect('eco_products')
    if request.method == 'POST':
        shipping_address = request.POST.get('shipping_address', '').strip()
        selected_method = request.POST.get('payment_method', 'cod')
        if not shipping_address:
            messages.error(request, 'Please provide a shipping address.')
            return redirect('view_cart')

        # normalize payment method to EcoOrder choices
        if selected_method == 'cod':
            payment_method = 'cod'
        else:
            payment_method = 'online'

        # create orders and adjust stock
        missing_products = []
        for pid, qty in list(cart.items()):
            try:
                p = EcoProduct.objects.get(pk=pid)
            except EcoProduct.DoesNotExist:
                missing_products.append(pid)
                del cart[pid]
                continue

            if qty > p.stock_quantity:
                messages.error(request, f'Not enough stock for {p.name}.')
                request.session['cart'] = cart
                return redirect('view_cart')

            total_price = p.price * qty
            try:
                order = EcoOrder.objects.create(
                    user=request.user,
                    product=p,
                    quantity=qty,
                    total_price=total_price,
                    shipping_address=shipping_address,
                    payment_method=payment_method,
                )
            except Exception as e:
                messages.error(request, 'Unable to create order: ' + str(e))
                request.session['cart'] = cart
                return redirect('view_cart')

            p.stock_quantity -= qty
            if p.stock_quantity <= 0:
                p.is_available = False
            p.save()

        if missing_products:
            messages.warning(request, 'Some products were removed from your cart because they are no longer available.')
            request.session['cart'] = cart
            if not cart:
                return redirect('eco_products')

        request.session['cart'] = {}
        messages.success(request, 'Order placed successfully! Thank you for shopping with Green City — we look forward to seeing you again.', extra_tags='order')
        messages.success(request, 'Thanks for visiting & shopping — we appreciate your support!', extra_tags='thankyou')
        return redirect('my_eco_orders')
    else:
        # show confirmation page
        items = []
        total = 0
        for pid, qty in cart.items():
            try:
                p = EcoProduct.objects.get(pk=pid)
            except EcoProduct.DoesNotExist:
                continue
            subtotal = p.price * qty
            items.append({'product': p, 'quantity': qty, 'subtotal': subtotal})
            total += subtotal
        return render(request, 'checkout.html', {'items': items, 'total': total})

@login_required(login_url='login')
def buy_eco_product(request, product_id):
    """Handle purchase of an eco product"""
    product = get_object_or_404(EcoProduct, id=product_id, is_available=True)

    if request.method == 'GET':
        # Quick Buy button from product list: add one to cart and go to checkout.
        if product.stock_quantity <= 0:
            messages.error(request, 'This product is out of stock.')
            return redirect('eco_products')

        cart = request.session.get('cart', {})
        key = str(product_id)
        cart[key] = cart.get(key, 0) + 1
        request.session['cart'] = cart
        messages.success(request, f'Added 1 x {product.name} to cart. Proceed to checkout to complete purchase.')
        return redirect('view_cart')

    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        shipping_address = request.POST.get('shipping_address', '').strip()

        if quantity > product.stock_quantity:
            messages.error(request, 'Not enough stock available.')
            return redirect('eco_product_detail', product_id=product_id)

        if not shipping_address:
            # if no shipping address provided, route to quick cart buy flow
            cart = request.session.get('cart', {})
            key = str(product_id)
            cart[key] = cart.get(key, 0) + quantity
            request.session['cart'] = cart
            messages.info(request, 'Quantity added to cart. Please complete shipping details in checkout.')
            return redirect('view_cart')

        total_price = product.price * quantity

        # Create order
        order = EcoOrder.objects.create(
            user=request.user,
            product=product,
            quantity=quantity,
            total_price=total_price,
            shipping_address=shipping_address,
        )

        # Update stock
        product.stock_quantity -= quantity
        if product.stock_quantity <= 0:
            product.is_available = False
        product.save()

        messages.success(request, f'Order placed successfully! Order ID: {order.id}')
        return redirect('eco_products')

    return redirect('eco_product_detail', product_id=product_id)

@login_required(login_url='login')
def my_eco_orders(request):
    """Display user's eco product orders"""
    orders = EcoOrder.objects.filter(user=request.user).order_by('-order_date')
    
    context = {
        'orders': orders,
    }
    return render(request, 'my_eco_orders.html', context)

def resources(request):
    """Display social media links, YouTube channels, WhatsApp groups, and helpful resources"""
    resources_data = {
        'youtube': [
            {'title': 'How to Reduce Pollution', 'channel': 'Eco Channel', 'url': 'https://www.youtube.com/embed/abc123', 'icon': '🌍'},
            {'title': 'Cleanup Drives 101', 'channel': 'Green Earth', 'url': 'https://www.youtube.com/embed/def456', 'icon': '🧹'},
            {'title': 'Protecting Wildlife', 'channel': 'Nature First', 'url': 'https://www.youtube.com/embed/ghi789', 'icon': '🐾'},
        ],
        'whatsapp': [
            {'title': 'Environmental Action Group', 'description': 'Join local environmental activists', 'phone': '+91-98765-43210', 'icon': '💚'},
            {'title': 'Green City Community', 'description': 'Connect with local guardians', 'phone': '+91-87654-32109', 'icon': '🌿'},
            {'title': 'Cleanup Volunteers', 'description': 'Join cleanup drives in your area', 'phone': '+91-76543-21098', 'icon': '♻️'},
        ],
        'social': [
            {'platform': 'Instagram', 'handle': '@GreenCityInitiative', 'url': 'https://www.instagram.com/explore/tags/greencity/', 'icon': '📷', 'description': 'Environmental tips & success stories'},
            {'platform': 'Twitter/X', 'handle': '@GreenCityMove', 'url': 'https://twitter.com/search?q=green+city+initiative', 'icon': '𝕏', 'description': 'Real-time updates & discussions'},
            {'platform': 'Facebook', 'handle': 'Green City Community', 'url': 'https://www.facebook.com/search/top/?q=green%20city%20environment', 'icon': '👍', 'description': 'Community posts & events'},
            {'platform': 'Reddit', 'handle': 'r/environmental_action', 'url': 'https://www.reddit.com/r/environment/', 'icon': '🔗', 'description': 'Discussion forums & ideas'},
        ],
        'apps': [
            {
                'name': 'iNaturalist',
                'description': 'Share biodiversity & wildlife photos',
                'url': 'https://www.inaturalist.org/',
                'icon': '🦋',
                'ideas': [
                    'Log sightings in Cubbon Park (Bengaluru) and share species photos.',
                    'Start a local species checklist for Kukkarahalli Lake (Mysuru).',
                    'Organize a neighborhood biodiversity walk and upload observations to iNaturalist.'
                ]
            },
            {
                'name': 'CBNRM',
                'description': 'Community-based natural resource management',
                'url': 'https://www.cbnrm.org/',
                'icon': '🌳',
                'ideas': [
                    'Use CBNRM to map community green spaces in your ward and propose guardianship.',
                    'Run a local meeting in your Panchayat to discuss waste management responsibilities.',
                    'Pilot a small composting group and track progress with community reports.'
                ]
            },
            {
                'name': 'Safecast',
                'description': 'Track environmental radiation levels',
                'url': 'https://safecast.org/',
                'icon': '☢️',
                'ideas': [
                    'Use Safecast data to compare background readings near industrial areas vs parks.',
                    'Organize a community demo to show how low-cost sensors collect environmental data.',
                    'Share findings with local schools to build citizen science lessons.'
                ]
            },
            {
                'name': 'BirdLife International',
                'description': 'Bird conservation app',
                'url': 'https://www.birdlife.org/',
                'icon': '🦅',
                'ideas': [
                    'Run a morning birdwatch at Marina Beach (Chennai) or Cubbon Park (Bengaluru).',
                    'Create a local “birds to look for” pamphlet and hand it out at community events.',
                    'Partner with schools to teach children how to identify common urban birds.'
                ]
            },
        ]
    }
    
    context = {
        'resources_data': resources_data,
        'donation_checkout_enabled': _razorpay_configured(),
    }
    return render(request, 'refer.html', context)

def events(request):
    """Render events from the DB with simple tag/month filters and image fallbacks."""
    from django.templatetags.static import static

    qs = Event.objects.filter(is_published=True).order_by('date')

    # Simple filters: ?tag=cleanup or ?month=YYYY-MM
    tag = request.GET.get('tag', '').strip()
    month = request.GET.get('month', '').strip()
    if tag:
        qs = qs.filter(tags__icontains=tag)
    if month:
        try:
            year, mon = month.split('-')
            from datetime import date
            start = date(int(year), int(mon), 1)
            if int(mon) == 12:
                end = date(int(year) + 1, 1, 1)
            else:
                end = date(int(year), int(mon) + 1, 1)
            qs = qs.filter(date__gte=start, date__lt=end)
        except Exception:
            pass

    # map tag -> static image as fallback
    tag_map = {
        'cleanup': static('images/cleanup.svg'),
        'tree-planting': static('images/tree-planting.svg'),
        'awareness': static('images/awareness-walk.svg'),
        'rally': static('images/rally.svg'),
    }

    upcoming = []
    for e in qs:
        tags_list = [t.strip() for t in (e.tags or '').split(',') if t.strip()]
        image_url = None
        if e.image:
            try:
                image_url = e.image.url
            except Exception:
                image_url = None
        # fallback to tag-based image
        if not image_url:
            for t in tags_list:
                if t in tag_map:
                    image_url = tag_map[t]
                    break
        if not image_url:
            image_url = static('images/cleanup.svg')

        attendee_count = RSVP.objects.filter(event=e).count()
        upcoming.append({
            'id': e.id,
            'date': e.date,
            'title': e.title,
            'summary': e.description,
            'location': e.location,
            'rsvp': e.rsvp_url or '#',
            'tags': tags_list,
            'image': image_url,
            'attendee_count': attendee_count,
        })

    # prepare available tags for filter UI
    all_tags = set()
    for ev in Event.objects.filter(is_published=True):
        for t in (ev.tags or '').split(','):
            t = t.strip()
            if t:
                all_tags.add(t)

    context = {
        'upcoming': upcoming,
        'available_tags': sorted(all_tags),
        'selected_tag': tag,
        'selected_month': month,
    }
    return render(request, 'events.html', context)

def add_event(request):
    """Simple page to submit a community event. Events are saved as unpublished for moderation."""
    success = ''
    error = ''
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            ev = form.save(commit=False)
            if request.user.is_authenticated:
                ev.created_by = request.user
            # Keep unpublished until admin approves
            ev.is_published = False
            ev.save()
            success = '✅ Thank you — your event has been submitted and will be reviewed shortly.'
            return redirect('events')
        else:
            error = 'Please fix the errors below and resubmit.'
    else:
        form = EventForm()

    return render(request, 'events_add.html', {'form': form, 'success': success, 'error': error})

@require_POST
def rsvp_event(request, event_id):
    """Handle sign-up POST requests for an event. Accepts optional name/email."""
    event = get_object_or_404(Event, id=event_id, is_published=True)
    name = request.POST.get('name', '').strip()
    email = request.POST.get('email', '').strip()
    user = request.user if request.user.is_authenticated else None

    # Prevent obvious duplicates: by user, then by email, then by ip+name
    exists = False
    if user:
        exists = RSVP.objects.filter(event=event, user=user).exists()
    elif email:
        exists = RSVP.objects.filter(event=event, email__iexact=email).exists()
    else:
        ip = request.META.get('REMOTE_ADDR', '')
        if name:
            exists = RSVP.objects.filter(event=event, ip_address=ip, name__iexact=name).exists()

    if exists:
        return JsonResponse({'success': False, 'message': 'You have already signed up for this event.'})

    ip_address = request.META.get('REMOTE_ADDR', '')
    r = RSVP.objects.create(event=event, user=user, name=name, email=email, ip_address=ip_address)
    count = RSVP.objects.filter(event=event).count()
    # Send confirmation email to attendee if they provided an email, and notify event creator if possible.
    try:
        if email:
            subject = f"Sign-up Confirmation — {event.title}"
            body = (
                f"Thank you for signing up for '{event.title}' on {event.date}.\n\n"
                f"Location: {event.location}\n"
                f"Organizer: {event.organizer_name or 'N/A'}\n\n"
                "See you there — Green City"
            )
            send_mail(subject, body, getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@green-city.local'), [email], fail_silently=True)

        # notify event creator if they exist and have an email
        if event.created_by and getattr(event.created_by, 'email', None):
            admin_subject = f"New signup for {event.title}"
            admin_body = (
                f"{ name or (user.username if user else 'Anonymous') } has signed up for {event.title}.\n\n"
                f"Email: {email or 'N/A'}\n"
                f"Event: {event.title} on {event.date} at {event.location}\n"
            )
            send_mail(admin_subject, admin_body, getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@green-city.local'), [event.created_by.email], fail_silently=True)
    except Exception:
        # Do not interrupt the sign-up flow if email sending fails; log silently.
        pass

    resp = JsonResponse({'success': True, 'message': 'Thanks — your sign-up has been recorded.', 'count': count})
    # set a browser cookie to help prevent duplicates
    resp.set_cookie(f'signedup_{event_id}', '1', max_age=60 * 60 * 24 * 365)
    return resp


# ===== DONATION MODULE =====
@require_POST
def process_donation(request):
    """Create a pending donation and a matching Razorpay order."""
    amount_text = request.POST.get('amount', '').strip()
    donor_name = request.POST.get('donor_name', '').strip()
    donor_email = request.POST.get('donor_email', '').strip()
    payment_method = request.POST.get('payment_method', 'upi').strip()
    is_anonymous = request.POST.get('is_anonymous', '').lower() in ('1', 'true', 'on', 'yes')
    message = request.POST.get('message', '').strip()

    if not amount_text:
        return JsonResponse({'success': False, 'message': 'Please enter a donation amount.'}, status=400)

    try:
        amount = Decimal(amount_text)
        amount_with_two_decimals = amount.quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError):
        return JsonResponse({'success': False, 'message': 'Invalid donation amount.'}, status=400)

    if (
        not amount.is_finite()
        or amount <= 0
        or amount != amount_with_two_decimals
        or amount > Decimal('9999999999.99')
    ):
        return JsonResponse({'success': False, 'message': 'Enter an amount greater than zero with up to two decimal places.'}, status=400)

    if not is_anonymous and not donor_name:
        return JsonResponse({'success': False, 'message': 'Please enter your name or choose anonymous donation.'}, status=400)

    if not donor_email:
        return JsonResponse({'success': False, 'message': 'Please enter your email address.'}, status=400)
    try:
        validate_email(donor_email)
    except ValidationError:
        return JsonResponse({'success': False, 'message': 'Please enter a valid email address.'}, status=400)

    valid_methods = ('upi', 'card', 'netbanking')
    if payment_method not in valid_methods:
        return JsonResponse({'success': False, 'message': 'Choose UPI, card, or net banking.'}, status=400)

    if not _razorpay_configured():
        return JsonResponse({
            'success': False,
            'message': 'Secure payments are not configured yet. Please contact the site administrator.',
        }, status=503)

    donation = Donation.objects.create(
        donor_name=donor_name,
        donor_email=donor_email,
        amount=amount_with_two_decimals,
        payment_method=payment_method,
        is_anonymous=is_anonymous,
        message=message,
        user=request.user if request.user.is_authenticated else None,
        status='initiated',
    )
    amount_paise = int(amount_with_two_decimals * 100)

    try:
        order = _razorpay_api_request('POST', '/orders', {
            'amount': amount_paise,
            'currency': 'INR',
            'receipt': f'ecotrack-donation-{donation.id}',
            'notes': {'donation_id': str(donation.id)},
        })
    except RazorpayAPIError as exc:
        donation.status = 'failed'
        donation.save(update_fields=['status', 'updated_at'])
        return JsonResponse({'success': False, 'message': str(exc)}, status=502)

    order_id = order.get('id')
    if (
        not order_id
        or order.get('amount') != amount_paise
        or order.get('currency') != 'INR'
        or order.get('status') not in ('created', 'attempted')
    ):
        logger.error('Razorpay returned an invalid order for donation %s.', donation.id)
        donation.status = 'failed'
        donation.save(update_fields=['status', 'updated_at'])
        return JsonResponse({
            'success': False,
            'message': 'The payment provider returned an invalid order. Please try again.',
        }, status=502)

    donation.gateway_order_id = order_id
    donation.status = 'pending'
    donation.save(update_fields=['gateway_order_id', 'status', 'updated_at'])
    return JsonResponse({
        'success': True,
        'donation_id': donation.id,
        'order_id': order_id,
        'amount': amount_paise,
        'currency': 'INR',
        'key_id': settings.RAZORPAY_KEY_ID,
        'donor_name': '' if is_anonymous else donor_name,
        'donor_email': donor_email,
        'payment_method': payment_method,
    })


@require_POST
def verify_donation_payment(request):
    """Verify Razorpay's signature and captured payment before completing a donation."""
    if not _razorpay_configured():
        return JsonResponse({'success': False, 'message': 'Secure payments are not configured yet.'}, status=503)

    donation_id = request.POST.get('donation_id', '').strip()
    order_id = request.POST.get('razorpay_order_id', '').strip()
    payment_id = request.POST.get('razorpay_payment_id', '').strip()
    signature = request.POST.get('razorpay_signature', '').strip()
    if not all((donation_id, order_id, payment_id, signature)):
        return JsonResponse({'success': False, 'message': 'Payment verification details are incomplete.'}, status=400)

    try:
        donation = Donation.objects.get(pk=donation_id)
    except (Donation.DoesNotExist, ValueError):
        return JsonResponse({'success': False, 'message': 'Donation order was not found.'}, status=404)

    if order_id != donation.gateway_order_id:
        return JsonResponse({'success': False, 'message': 'Payment order does not match this donation.'}, status=400)

    expected_signature = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode('utf-8'),
        f'{order_id}|{payment_id}'.encode('utf-8'),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected_signature, signature):
        return JsonResponse({'success': False, 'message': 'Payment signature could not be verified.'}, status=400)

    if donation.status == 'completed' and donation.transaction_id == payment_id:
        return JsonResponse({'success': True, 'message': 'Donation payment is verified.'})
    if donation.status != 'pending':
        return JsonResponse({'success': False, 'message': 'This donation order is not awaiting payment.'}, status=409)

    try:
        payment = _razorpay_api_request(
            'GET',
            f'/payments/{urllib.parse.quote(payment_id, safe="")}',
        )
    except RazorpayAPIError as exc:
        return JsonResponse({'success': False, 'message': str(exc)}, status=502)

    if (
        payment.get('order_id') != donation.gateway_order_id
        or payment.get('amount') != int(donation.amount * 100)
        or payment.get('currency') != 'INR'
    ):
        logger.warning('Razorpay payment details did not match donation %s.', donation.id)
        return JsonResponse({'success': False, 'message': 'Payment details do not match this donation.'}, status=400)

    if payment.get('status') != 'captured':
        if payment.get('status') == 'failed':
            donation.status = 'failed'
            donation.save(update_fields=['status', 'updated_at'])
        return JsonResponse({'success': False, 'message': 'Payment has not been captured yet.'}, status=409)

    method = payment.get('method', '')
    payment_method = method if method in ('upi', 'card', 'netbanking') else 'cod'
    updated = Donation.objects.filter(pk=donation.pk, status='pending').update(
        payment_method=payment_method,
        transaction_id=payment_id,
        status='completed',
        updated_at=timezone.now(),
    )
    if not updated:
        donation.refresh_from_db()
        if donation.status == 'completed' and donation.transaction_id == payment_id:
            return JsonResponse({'success': True, 'message': 'Donation payment is verified.'})
        return JsonResponse({'success': False, 'message': 'This donation order is not awaiting payment.'}, status=409)

    try:
        send_mail(
            'Thank You for Your Donation!',
            f'Your EcoTrack donation of ₹{donation.amount} has been verified.\n'
            f'Donation ID: {donation.id}\nPayment ID: {payment_id}',
            getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@green-city.local'),
            [donation.donor_email],
            fail_silently=False,
        )
    except (smtplib.SMTPException, OSError):
        logger.exception('Could not send receipt email for donation %s.', donation.id)

    return JsonResponse({'success': True, 'message': 'Payment verified. Thank you for supporting EcoTrack!'})
