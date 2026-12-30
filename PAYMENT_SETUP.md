# Donation checkout setup

EcoTrack uses Razorpay Checkout for UPI, card, and net banking. Donors enter payment details only in Razorpay's hosted checkout; EcoTrack does not request or store card numbers, CVVs, or bank credentials.

## Configure a Razorpay account

1. Sign in to the organization's Razorpay account and enable the payment methods you intend to accept.
2. Use test-mode API keys while developing. Do not send API secrets in chat, add them to source control, or put them in templates.
3. Set both environment variables before starting Django. In PowerShell:

   ```powershell
   $env:RAZORPAY_KEY_ID = "rzp_test_your_key_id"
   $env:RAZORPAY_KEY_SECRET = "your_test_key_secret"
   python manage.py runserver
   ```

4. For production, configure the corresponding live-mode values in the hosting provider's secret/environment-variable settings, then restart the app. A Razorpay merchant account must be activated for live payments.

The app does not need a UPI ID entered by the donor or a hard-coded UPI ID in source code. Razorpay routes UPI payments using the merchant account's dashboard configuration. The checkout can display a UPI QR/intent option when Razorpay and the donor's device/account support it.

Until both keys are configured, donation submit buttons are disabled and the donation endpoints reject order creation. A donation is marked completed only after the server verifies the Razorpay signature and confirms the captured payment, order, currency, and amount with Razorpay.

## Database update

Run `python manage.py migrate` after deploying this change. The migration removes the old `payment_reference` column, which could contain raw card or bank details, and adds a field for the Razorpay order ID. Existing values in that column are intentionally discarded.
