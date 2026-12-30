function loadRazorpayCheckout() {
  if (window.Razorpay) {
    return Promise.resolve();
  }

  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = 'https://checkout.razorpay.com/v1/checkout.js';
    script.onload = resolve;
    script.onerror = () => reject(new Error('Secure checkout could not be loaded. Please try again.'));
    document.head.appendChild(script);
  });
}

document.querySelectorAll('.donation-checkout-form').forEach((form) => {
  const submitButton = form.querySelector('[type="submit"]');
  const status = form.querySelector('[data-payment-status]');
  const anonymousInput = form.querySelector('[name="is_anonymous"]');
  const donorNameInput = form.querySelector('[name="donor_name"]');

  if (anonymousInput && donorNameInput) {
    const updateDonorNameRequirement = () => {
      donorNameInput.required = !anonymousInput.checked;
    };
    anonymousInput.addEventListener('change', updateDonorNameRequirement);
    updateDonorNameRequirement();
  }

  if (form.dataset.checkoutEnabled !== 'true') {
    submitButton.disabled = true;
    status.textContent = 'Online donations are temporarily unavailable. The site administrator must configure Razorpay first.';
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (form.dataset.checkoutEnabled !== 'true') {
      return;
    }

    const originalText = submitButton.textContent;
    const formData = new FormData(form);
    formData.set('is_anonymous', Boolean(anonymousInput && anonymousInput.checked));
    submitButton.disabled = true;
    submitButton.textContent = 'Opening secure checkout...';
    status.textContent = '';

    try {
      const orderResponse = await fetch(form.dataset.orderUrl, {
        method: 'POST',
        body: formData,
      });
      const order = await orderResponse.json();
      if (!orderResponse.ok || !order.success) {
        throw new Error(order.message || 'Could not start secure checkout.');
      }

      await loadRazorpayCheckout();
      const options = {
        key: order.key_id,
        amount: order.amount,
        currency: order.currency,
        name: 'EcoTrack',
        description: 'EcoTrack donation',
        order_id: order.order_id,
        prefill: {
          name: order.donor_name,
          email: order.donor_email,
        },
        method: {
          upi: order.payment_method === 'upi',
          card: order.payment_method === 'card',
          netbanking: order.payment_method === 'netbanking',
        },
        theme: { color: '#2e7d32' },
        handler: async (payment) => {
          const verificationData = new FormData();
          verificationData.set('csrfmiddlewaretoken', formData.get('csrfmiddlewaretoken') || '');
          verificationData.set('donation_id', order.donation_id);
          verificationData.set('razorpay_order_id', payment.razorpay_order_id);
          verificationData.set('razorpay_payment_id', payment.razorpay_payment_id);
          verificationData.set('razorpay_signature', payment.razorpay_signature);

          try {
            const verificationResponse = await fetch(form.dataset.verifyUrl, {
              method: 'POST',
              body: verificationData,
            });
            const result = await verificationResponse.json();
            if (!verificationResponse.ok || !result.success) {
              throw new Error(result.message || 'Payment is not verified yet.');
            }

            status.textContent = result.message;
            form.reset();
            if (form.closest('.donation-modal') && typeof window.closeDonationModal === 'function') {
              window.closeDonationModal();
            }
            window.alert(result.message);
          } catch (error) {
            status.textContent = error.message;
            window.alert(error.message);
          } finally {
            submitButton.disabled = false;
            submitButton.textContent = originalText;
          }
        },
        modal: {
          ondismiss: () => {
            submitButton.disabled = false;
            submitButton.textContent = originalText;
            status.textContent = 'Checkout was closed. No payment confirmation was recorded.';
          },
        },
      };

      const checkout = new window.Razorpay(options);
      checkout.on('payment.failed', () => {
        status.textContent = 'Payment was not completed. You can try again.';
        submitButton.disabled = false;
        submitButton.textContent = originalText;
      });
      checkout.open();
    } catch (error) {
      status.textContent = error.message;
      submitButton.disabled = false;
      submitButton.textContent = originalText;
    }
  });
});
