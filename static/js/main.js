document.addEventListener('DOMContentLoaded', function () {

  // WISHLIST AJAX - KHONG TAI LAI TRANG
  document.addEventListener('submit', async function (event) {
    const wishlistForm = event.target;

    if (
      !(wishlistForm instanceof HTMLFormElement) ||
      !wishlistForm.classList.contains('wishlist-form')
    ) {
      return;
    }

    event.preventDefault();

    const button = wishlistForm.querySelector(
      'button[type="submit"]'
    );

    if (!button || button.disabled) return;

    const oldText = button.textContent;
    button.disabled = true;

    try {
      const response = await fetch(wishlistForm.action, {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'X-Requested-With': 'XMLHttpRequest'
        },
        body: new FormData(wishlistForm)
      });

      const contentType =
        response.headers.get('content-type') || '';

      if (
        !response.ok ||
        !contentType.includes('application/json')
      ) {
        throw new Error('Wishlist request failed');
      }

      const data = await response.json();
      const saved = data.saved === true;
      const productName =
        wishlistForm.dataset.productName || 'sản phẩm';

      // Cap nhat nut ngay tai cho
      button.textContent = saved
        ? '♥ Đã yêu thích'
        : '♡ Yêu thích';

      button.classList.toggle('is-saved', saved);

      button.setAttribute(
        'aria-pressed',
        String(saved)
      );

      button.setAttribute(
        'aria-label',
        saved
          ? `Bỏ ${productName} khỏi yêu thích`
          : `Thêm ${productName} vào yêu thích`
      );

      // Chuyen URL cho lan bam tiep theo
      wishlistForm.action = saved
        ? wishlistForm.dataset.removeUrl
        : wishlistForm.dataset.addUrl;

      // Tai trang Wishlist: bo the san pham da xoa
      if (
        !saved &&
        window.location.pathname === '/wishlist/'
      ) {
        const card = wishlistForm.closest('.product-card');
        const grid = card?.closest('.product-grid');

        if (card) card.remove();

        if (grid && !grid.querySelector('.product-card')) {
          grid.outerHTML = `
            <div class="empty-state">
              <h2>Chưa có sản phẩm yêu thích</h2>
              <p>Hãy khám phá SportShop và lưu sản phẩm phù hợp.</p>
              <a href="/products/" class="btn">
                Khám phá sản phẩm
              </a>
            </div>
          `;
        }
      }

    } catch (error) {
      console.error('Wishlist error:', error);
      button.textContent = oldText;

      window.alert(
        'Không thể cập nhật yêu thích. Vui lòng thử lại.'
      );
    } finally {
      button.disabled = false;
    }
  });


  const menu = document.querySelector('.menu-toggle');
  const nav = document.getElementById('main-nav');
  if (menu && nav) {
    menu.addEventListener('click', () => {
      const open = nav.classList.toggle('open');
      menu.setAttribute('aria-expanded', String(open));
    });
  }

 
  // SO SANH SAN PHAM - KHONG XUNG DOT VOI WISHLIST
  const form = document.getElementById('compare-form');

  if (form) {
    // Bao gom checkbox lien ket qua form="compare-form"
    const boxes = Array.from(form.elements).filter(
      el => el.matches('input[name="product"]')
    );

    boxes.forEach(box => {
      box.addEventListener('change', () => {
        const selected = boxes.filter(item => item.checked);

        const categories = new Set(
          selected.map(item => item.dataset.category)
        );

        if (
          selected.length > 3 ||
          categories.size > 1
        ) {
          box.checked = false;

          window.alert(
            'Chỉ được chọn tối đa 3 sản phẩm trong cùng một danh mục.'
          );
        }
      });
    });

    form.addEventListener('submit', e => {
      const selected = boxes.filter(item => item.checked);

      if (selected.length < 2) {
        e.preventDefault();

        window.alert(
          'Vui lòng chọn ít nhất 2 sản phẩm để so sánh.'
        );
      }
    });
  }



  const kind = document.getElementById('id_kind');
  if (kind) {
    const surfaceSelect = document.getElementById('id_surface');
    const usualSurfaces = [
      ['', 'Chọn loại sân'],
      ['TF', 'Sân cỏ nhân tạo (TF)'],
      ['AG', 'Cỏ nhân tạo sợi dài (AG)'],
      ['MG', 'Đa mặt sân phù hợp đế MG'],
      ['FG', 'Sân cỏ tự nhiên (FG)'],
      ['IC', 'Sân trong nhà (IC)'],
    ];
   
const indoorShoeSurfaces = [
  ['', 'Chọn loại sân'],
  ['IC', 'Sân trong nhà (IC)'],
  ['PVC_WOOD', 'Thảm PVC, sàn gỗ'],
  ['CONCRETE', 'Sân bê tông'],
];


    function changeQuestions() {
      const isShoes = ['shoes', 'volleyball-shoes', 'badminton-shoes'].includes(kind.value);
      const racketQuestions = document.getElementById('racket-questions');
      const shoesQuestions = document.getElementById('shoes-questions');
      if (racketQuestions) racketQuestions.hidden = isShoes;
      if (shoesQuestions) shoesQuestions.hidden = !isShoes;

      if (surfaceSelect) {
        const previousValue = surfaceSelect.value;
        const choices = ['volleyball-shoes', 'badminton-shoes'].includes(kind.value) ? indoorShoeSurfaces : usualSurfaces;
        surfaceSelect.replaceChildren();
        for (const [value, label] of choices) {
          const option = document.createElement('option');
          option.value = value;
          option.textContent = label;
          surfaceSelect.appendChild(option);
        }
        // Chi giu lua chon cu neu no hop le voi nhom san pham moi.
        if (choices.some(([value]) => value === previousValue)) {
          surfaceSelect.value = previousValue;
        }
      }
      // Django kiem tra lai lua chon loai san o phia may chu.
    }
    kind.addEventListener('change', changeQuestions);
    changeQuestions();
  }
});
