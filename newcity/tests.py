import hashlib
import hmac
from unittest.mock import patch

from django.contrib.auth.models import User
from django.contrib import admin
from django.test import TestCase, override_settings
from django.urls import reverse
from newcity.models import Donation, GovernmentOfficial, Volunteer


class RegistrationTests(TestCase):
    def test_registration_page_renders(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Register')

    def test_registration_creates_and_logs_in_user(self):
        response = self.client.post(reverse('register'), {
            'username': 'newcity-user',
            'email': 'newcity@example.com',
            'password': 'StrongPass123!',
            'confirm_password': 'StrongPass123!',
        })

        self.assertRedirects(response, reverse('home'))
        self.assertTrue(User.objects.filter(username='newcity-user').exists())
        self.assertIn('_auth_user_id', self.client.session)

    def test_password_mismatch_does_not_create_user(self):
        response = self.client.post(reverse('register'), {
            'username': 'mismatch-user',
            'email': 'mismatch@example.com',
            'password': 'StrongPass123!',
            'confirm_password': 'DifferentPass123!',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Passwords do not match')
        self.assertFalse(User.objects.filter(username='mismatch-user').exists())


class PublicPageTests(TestCase):
    def test_event_pages_render(self):
        for name in ('events', 'add_event'):
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_report_quick_action_is_available_sitewide_and_on_report_form(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'class="report-quick-action"')
        self.assertContains(response, 'href="/report-pollution/"')

        response = self.client.get(reverse('report_pollution'))
        self.assertContains(response, 'id="report-form"')
        self.assertContains(response, 'href="#report-form"')

    def test_resources_page_uses_valid_footer_route(self):
        response = self.client.get(reverse('refer'))
        self.assertEqual(response.status_code, 200)

    def test_volunteer_search_controls_render_database_records(self):
        volunteer = Volunteer.objects.create(
            name='Test Volunteer',
            email='volunteer@example.com',
            volunteer_type='community_organizer',
            organization='Green Test Group',
            location='Bangalore',
        )

        response = self.client.get(reverse('volunteer_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'volunteerSearch')
        self.assertContains(response, 'volunteerTypeFilter')
        self.assertContains(response, f'data-volunteer-id="{volunteer.id}"')

    def test_government_search_controls_render_database_records(self):
        official = GovernmentOfficial.objects.create(
            name='Test Official',
            position='Environment Officer',
            email='official@example.com',
            department='environmental_protection',
            office_location='Bangalore',
            jurisdiction_area='Central District',
        )

        response = self.client.get(reverse('government_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'officialSearch')
        self.assertContains(response, 'officialDepartmentFilter')
        self.assertContains(response, f'data-official-id="{official.id}"')

    def test_volunteer_application_is_saved_pending_review(self):
        response = self.client.post(reverse('volunteer_apply'), {
            'name': 'New Volunteer',
            'email': 'new.volunteer@example.com',
            'phone': '555-0101',
            'volunteer_type': 'community_organizer',
            'organization': 'Community Green Group',
            'location': 'Mysuru',
            'description': 'Organizes local tree planting and cleanup activities.',
        }, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'submitted for review')
        volunteer = Volunteer.objects.get(email='new.volunteer@example.com')
        self.assertFalse(volunteer.is_active)
        self.assertNotContains(response, 'New Volunteer')

    def test_duplicate_volunteer_email_is_rejected(self):
        Volunteer.objects.create(
            name='Existing Volunteer',
            email='existing.volunteer@example.com',
            volunteer_type='community_organizer',
            organization='Existing Group',
            location='Mysuru',
        )

        response = self.client.post(reverse('volunteer_apply'), {
            'name': 'Duplicate Volunteer',
            'email': 'existing.volunteer@example.com',
            'volunteer_type': 'community_organizer',
            'organization': 'Another Group',
            'location': 'Mysuru',
            'description': 'This application should be rejected as a duplicate.',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already exists')
        self.assertEqual(Volunteer.objects.filter(email='existing.volunteer@example.com').count(), 1)

    def test_admin_can_manage_volunteers_and_government_records(self):
        self.assertIn(Volunteer, admin.site._registry)
        self.assertIn(GovernmentOfficial, admin.site._registry)


@override_settings(RAZORPAY_KEY_ID='rzp_test_key', RAZORPAY_KEY_SECRET='test-secret')
class DonationPaymentTests(TestCase):
    def donation_payload(self, **overrides):
        payload = {
            'amount': '123.45',
            'donor_name': 'Test Donor',
            'donor_email': 'donor@example.com',
            'payment_method': 'upi',
        }
        payload.update(overrides)
        return payload

    @override_settings(RAZORPAY_KEY_ID='', RAZORPAY_KEY_SECRET='')
    def test_public_donation_forms_show_unavailable_state_without_keys(self):
        for route in ('home', 'awareness', 'refer'):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Online donations are temporarily unavailable')
                self.assertContains(response, 'data-checkout-enabled="false"')
                self.assertNotContains(response, 'name="payment_reference"')

    @override_settings(RAZORPAY_KEY_ID='', RAZORPAY_KEY_SECRET='')
    @patch('newcity.views._razorpay_api_request')
    def test_order_is_not_created_without_merchant_configuration(self, razorpay_request):
        response = self.client.post(reverse('process_donation'), self.donation_payload())

        self.assertEqual(response.status_code, 503)
        self.assertFalse(response.json()['success'])
        self.assertFalse(Donation.objects.exists())
        razorpay_request.assert_not_called()

    @patch('newcity.views._razorpay_api_request')
    def test_order_creation_stays_pending_and_never_stores_payment_details(self, razorpay_request):
        razorpay_request.return_value = {
            'id': 'order_test_123',
            'amount': 12345,
            'currency': 'INR',
            'status': 'created',
        }

        response = self.client.post(reverse('process_donation'), self.donation_payload())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['order_id'], 'order_test_123')
        donation = Donation.objects.get()
        self.assertEqual(donation.status, 'pending')
        self.assertEqual(str(donation.amount), '123.45')
        self.assertEqual(donation.gateway_order_id, 'order_test_123')
        self.assertEqual(donation.transaction_id, '')
        self.assertFalse(hasattr(donation, 'payment_reference'))
        razorpay_request.assert_called_once()

    @patch('newcity.views._razorpay_api_request')
    def test_signature_mismatch_does_not_verify_or_complete_donation(self, razorpay_request):
        razorpay_request.return_value = {
            'id': 'order_test_123',
            'amount': 12345,
            'currency': 'INR',
            'status': 'created',
        }
        created = self.client.post(reverse('process_donation'), self.donation_payload())
        donation_id = created.json()['donation_id']

        response = self.client.post(reverse('verify_donation'), {
            'donation_id': donation_id,
            'razorpay_order_id': 'order_test_123',
            'razorpay_payment_id': 'pay_test_123',
            'razorpay_signature': 'invalid-signature',
        })

        self.assertEqual(response.status_code, 400)
        self.assertEqual(razorpay_request.call_count, 1)
        self.assertEqual(Donation.objects.get(pk=donation_id).status, 'pending')

    @patch('newcity.views._razorpay_api_request')
    def test_only_a_signature_verified_captured_payment_completes_donation(self, razorpay_request):
        razorpay_request.side_effect = [
            {
                'id': 'order_test_123',
                'amount': 12345,
                'currency': 'INR',
                'status': 'created',
            },
            {
                'id': 'pay_test_123',
                'order_id': 'order_test_123',
                'amount': 12345,
                'currency': 'INR',
                'status': 'captured',
                'method': 'upi',
            },
        ]
        created = self.client.post(reverse('process_donation'), self.donation_payload())
        donation_id = created.json()['donation_id']
        signed_message = b'order_test_123|pay_test_123'
        signature = hmac.new(b'test-secret', signed_message, hashlib.sha256).hexdigest()

        response = self.client.post(reverse('verify_donation'), {
            'donation_id': donation_id,
            'razorpay_order_id': 'order_test_123',
            'razorpay_payment_id': 'pay_test_123',
            'razorpay_signature': signature,
        })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        donation = Donation.objects.get(pk=donation_id)
        self.assertEqual(donation.status, 'completed')
        self.assertEqual(donation.transaction_id, 'pay_test_123')
        self.assertEqual(donation.payment_method, 'upi')
        self.assertEqual(razorpay_request.call_count, 2)
