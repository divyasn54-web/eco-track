from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('report-pollution/', views.report_pollution, name='report_pollution'),
    path('pollution-reports/', views.pollution_reports_list, name='pollution_reports_list'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('awareness/', views.awareness, name='awareness'),
    path('events/', views.events, name='events'),
    path('events/add/', views.add_event, name='add_event'),
    path('events/<int:event_id>/rsvp/', views.rsvp_event, name='rsvp_event'),
    # Feature 3: Before & After Cleanup Challenge
    path('cleanups/', views.cleanup_gallery, name='cleanup_gallery'),
    path('reports/<int:report_id>/submit-cleanup/', views.submit_cleanup, name='submit_cleanup'),
    # Feature 4: Volunteers & Government Officials
    path('volunteers/', views.volunteer_list, name='volunteer_list'),
    path('volunteers/apply/', views.volunteer_apply, name='volunteer_apply'),
    path('volunteers/<int:volunteer_id>/', views.volunteer_detail, name='volunteer_detail'),
    path('government/', views.government_list, name='government_list'),
    path('government/<int:official_id>/', views.government_detail, name='government_detail'),
    # Eco Donation Module
    path('eco-products/', views.eco_products, name='eco_products'),
    path('eco-products/<int:product_id>/', views.eco_product_detail, name='eco_product_detail'),
    path('eco-products/<int:product_id>/buy/', views.buy_eco_product, name='buy_eco_product'),
    path('eco-products/<int:product_id>/add-to-cart/', views.add_to_cart, name='add_to_cart'),
    # upload-image route removed for eco shop, feature retired
    path('cart/', views.view_cart, name='view_cart'),
    path('cart/remove/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('my-orders/', views.my_eco_orders, name='my_eco_orders'),
    # Donation Module
    path('donate/', views.process_donation, name='process_donation'),
    path('donate/verify/', views.verify_donation_payment, name='verify_donation'),
    # Social Media & Resources
    path('refer/', views.resources, name='refer'),
]