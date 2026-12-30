from django.contrib import admin
from .models import PollutionReport, Volunteer, GovernmentOfficial

from .models import Event
from .models import RSVP

from .models import EcoProduct
from .models import EcoOrder
from .models import Donation

# Customize Django admin branding
admin.site.site_header = "EcoTrack administration"
admin.site.site_title = "EcoTrack"
admin.site.index_title = "EcoTrack"

# Register your models here.


@admin.register(PollutionReport)
class PollutionReportAdmin(admin.ModelAdmin):
    list_display = ('location', 'pollution_type', 'severity', 'date_reported', 'is_verified', 'user')
    list_filter = ('pollution_type', 'severity', 'date_reported', 'is_verified')
    search_fields = ('location', 'description')
    readonly_fields = ('date_reported', 'date_updated')
    fieldsets = (
        ('Report Info', {'fields': ('user', 'location', 'latitude', 'longitude')}),
        ('Pollution Details', {'fields': ('pollution_type', 'severity', 'description')}),
        ('Media & Status', {'fields': ('image', 'is_verified')}),
        ('Timestamps', {'fields': ('date_reported', 'date_updated'), 'classes': ('collapse',)}),
    )


@admin.register(Volunteer)
class VolunteerAdmin(admin.ModelAdmin):
    list_display = ('name', 'volunteer_type', 'organization', 'location', 'is_active')
    list_filter = ('is_active', 'volunteer_type')
    list_editable = ('is_active',)
    search_fields = ('name', 'email', 'organization', 'location')
    fieldsets = (
        ('Volunteer Details', {'fields': ('name', 'email', 'phone', 'volunteer_type', 'organization', 'location', 'description')}),
        ('Directory Listing', {'fields': ('is_active', 'experience_years', 'latitude', 'longitude', 'profile_image')}),
    )


@admin.register(GovernmentOfficial)
class GovernmentOfficialAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'jurisdiction_area', 'office_location', 'is_active')
    list_filter = ('is_active', 'department')
    list_editable = ('is_active',)
    search_fields = ('name', 'email', 'position', 'department', 'office_location', 'jurisdiction_area')
    fieldsets = (
        ('Official Details', {'fields': ('name', 'position', 'department', 'email', 'phone')}),
        ('Office & Jurisdiction', {'fields': ('office_location', 'jurisdiction_area', 'latitude', 'longitude')}),
        ('Directory Listing', {'fields': ('is_active', 'description', 'profile_image', 'designation_date')}),
    )


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'date', 'location', 'organizer_name', 'is_published', 'created_at')
    list_filter = ('date', 'is_published')
    search_fields = ('title', 'location', 'description', 'organizer_name')
    readonly_fields = ('created_at',)
    fieldsets = (
        (None, {'fields': ('title', 'description', 'image')}),
        ('When & Where', {'fields': ('date', 'start_time', 'end_time', 'location')}),
        ('Organizer', {'fields': ('organizer_name', 'organizer_contact', 'rsvp_url')}),
        ('Meta', {'fields': ('tags', 'created_by', 'is_published', 'created_at')}),
    )


@admin.register(RSVP)
class RSVPAdmin(admin.ModelAdmin):
    list_display = ('event', 'name', 'email', 'user', 'created_at')
    search_fields = ('name', 'email', 'event__title')
    list_filter = ('created_at',)


@admin.register(EcoProduct)
class EcoProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock_quantity', 'is_available', 'created_at')
    list_filter = ('category', 'is_available', 'created_at')
    search_fields = ('name', 'description')
    readonly_fields = ('created_at',)
    fieldsets = (
        (None, {'fields': ('name', 'description', 'image')}),
        ('Product Details', {'fields': ('price', 'category', 'stock_quantity', 'is_available')}),
        ('Timestamps', {'fields': ('created_at',), 'classes': ('collapse',)}),
    )


@admin.register(EcoOrder)
class EcoOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'product', 'quantity', 'total_price', 'status', 'order_date')
    list_filter = ('status', 'order_date')
    search_fields = ('user__username', 'product__name')
    readonly_fields = ('order_date',)
    fieldsets = (
        (None, {'fields': ('user', 'product', 'quantity', 'total_price')}),
        ('Order Details', {'fields': ('status', 'shipping_address')}),
        ('Timestamps', {'fields': ('order_date',), 'classes': ('collapse',)}),
    )


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ('donor_display_name', 'amount', 'payment_method', 'status', 'created_at')
    list_filter = ('status', 'payment_method', 'created_at', 'is_anonymous')
    search_fields = ('donor_name', 'donor_email', 'message', 'gateway_order_id', 'transaction_id')
    readonly_fields = ('created_at', 'updated_at', 'donor_display_name', 'gateway_order_id', 'transaction_id')
    fieldsets = (
        ('Donor Information', {'fields': ('donor_name', 'donor_email', 'user', 'is_anonymous')}),
        ('Donation Details', {'fields': ('amount', 'payment_method', 'gateway_order_id', 'transaction_id', 'status')}),
        ('Message', {'fields': ('message',)}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )
    
    def donor_display_name(self, obj):
        return obj.donor_display_name
    donor_display_name.short_description = "Donor"
