// SportShop Reviews: save and delete in place without navigating or scrolling.
document.addEventListener('submit', async function (event) {
  const form = event.target;
  if (!(form instanceof HTMLFormElement) ||
      !form.matches('.review-form, .review-delete-form')) {
    return;
  }

  event.preventDefault();
  const section = form.closest('#reviews');
  const button = form.querySelector('button[type="submit"]');
  if (!section || !button || button.disabled) return;

  if (form.matches('.review-delete-form') &&
      !window.confirm('Bạn có chắc muốn xóa đánh giá của mình?')) {
    return;
  }

  button.disabled = true;
  try {
    const response = await fetch(form.action, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
      body: new FormData(form)
    });
    const contentType = response.headers.get('content-type') || '';
    if (!contentType.includes('application/json')) {
      throw new Error('Expected a JSON response. Session may have expired.');
    }
    const payload = await response.json();
    if (!payload || typeof payload.html !== 'string') {
      throw new Error('Unexpected reviews response');
    }

    const parsed = document.createElement('template');
    parsed.innerHTML = payload.html.trim();
    const updatedSection = parsed.content.querySelector('#reviews');
    if (!updatedSection) throw new Error('Missing #reviews in response');

    // Preserve the current URL and scroll position; no page reload.
    section.replaceWith(updatedSection);
  } catch (error) {
    console.error('SportShop reviews:', error);
    let notice = section.querySelector('.review-feedback--error');
    if (!notice) {
      notice = document.createElement('div');
      notice.className = 'review-feedback review-feedback--error';
      notice.setAttribute('role', 'alert');
      section.querySelector('.review-columns')?.before(notice);
    }
    notice.textContent = 'Không gửi được đánh giá. Vui lòng thử lại hoặc tải lại trang.';
  } finally {
    button.disabled = false;
  }
});
