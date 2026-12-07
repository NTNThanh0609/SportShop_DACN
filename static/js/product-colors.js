
document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('color-buy-form');
  if (!form) return;

  const dataTag = document.getElementById('product-variant-data');
  const variants = JSON.parse(dataTag.textContent);

  const colorButtons = [
    ...document.querySelectorAll('.color-choice')
  ];

  const thumbButtons = [
    ...document.querySelectorAll('.gallery-thumb')
  ];

  const largeImage = document.getElementById('gallery-main-image');
  const fallback = document.getElementById('gallery-fallback');
  const chosenColor = document.getElementById('chosen-color');
  const sizes = document.getElementById('size-options');
  const selectedId = document.getElementById('selected-variant-id');
  const price = document.getElementById('chosen-price');
  const skuText = document.getElementById('chosen-sku');
  const quantity = document.getElementById('qty');
  const addButton = document.getElementById('add-button');
  const notice = document.getElementById('selection-notice');

  const money = amount =>
    new Intl.NumberFormat('vi-VN').format(amount) + ' đ';

  function chooseColor(name) {
    const chosenButton = colorButtons.find(
      button => button.dataset.color === name
    );

    if (!chosenButton) return;

    chosenColor.textContent = name;

    // Danh dau nut mau va anh thu nho dang chon
    colorButtons.forEach(button => {
      const active = button.dataset.color === name;
      button.classList.toggle('active', active);
      button.setAttribute('aria-pressed', String(active));
    });

    thumbButtons.forEach(button => {
      const active = button.dataset.color === name;
      button.classList.toggle('active', active);
      button.setAttribute('aria-pressed', String(active));
    });

    // Doi anh lon theo mau
    const url = chosenButton.dataset.image;

    if (url) {
      largeImage.src = url;
      largeImage.hidden = false;
      fallback.hidden = true;
    } else {
      largeImage.removeAttribute('src');
      largeImage.hidden = true;
      fallback.hidden = false;
    }

    // Doi mau thi xoa lua chon size cu
    selectedId.value = '';
    addButton.disabled = true;
    quantity.value = '1';
    quantity.max = '100';
    skuText.textContent = 'Chưa chọn kích cỡ';
    sizes.replaceChildren();

    const matches = variants
      .filter(v => v.color === name)
      .sort((a, b) =>
        String(a.size).localeCompare(
          String(b.size), 'vi', { numeric: true }
        )
      );

    const available = matches.filter(v => v.stock > 0);

    price.textContent = available.length
      ? 'Từ ' + money(Math.min(...available.map(v => v.price)))
      : 'Tạm hết hàng';

    notice.textContent = available.length
      ? 'Chọn kích cỡ để mua màu ' + name
      : 'Màu này hiện hết hàng';

    if (available.length > 0) {
      document.dispatchEvent(
        new Event('sportshop:variant-available')
      );
    } else {
      document.dispatchEvent(
        new CustomEvent(
          'sportshop:variant-unavailable',
          { detail: {} }
        )
      );
    }

    // Tao nut size dua tren SKU trong database
    matches.forEach(variant => {
      const button = document.createElement('button');

      button.type = 'button';
      button.className = 'size-choice';

      button.textContent = [
        variant.size ? 'Size ' + variant.size : 'Một cỡ',
        variant.surface || ''
      ].filter(Boolean).join(' · ');

      
      if (variant.stock < 1) {
        button.classList.add('is-sold-out');
        button.textContent += ' · Hết hàng';
      }

      button.setAttribute('aria-pressed', 'false');

      button.addEventListener('click', () => {
        sizes.querySelectorAll('.size-choice').forEach(other => {
          other.classList.remove('active');
          other.setAttribute('aria-pressed', 'false');
        });

        button.classList.add('active');
        button.setAttribute('aria-pressed', 'true');

        // Size da het hang: khong cho mua
        if (variant.stock < 1) {
          selectedId.value = '';
          addButton.disabled = true;

          price.textContent = 'Tạm hết hàng';

          skuText.textContent =
            'SKU: ' + variant.sku + ' · Hết hàng';

          notice.textContent =
            'Biến thể này đã hết hàng. ' +
            'Hãy xem sản phẩm thay thế bên dưới.';

          document.dispatchEvent(
            new CustomEvent(
              'sportshop:variant-unavailable',
              {
                detail: {
                  size: variant.size || '',
                  surface: variant.surface || ''
                }
              }
            )
          );

          return;
        }

        // Bien the con hang
        document.dispatchEvent(
          new Event('sportshop:variant-available')
        );


        // Quan trong: SKU gui len gio hang
        selectedId.value = String(variant.id);
        addButton.disabled = false;

        price.textContent = money(variant.price);

        skuText.textContent =
          'SKU: ' + variant.sku +
          ' · Còn ' + variant.stock;

        notice.textContent =
          'Đã chọn màu ' + name +
          ', ' + button.textContent;

        quantity.max = String(
          Math.min(100, variant.stock)
        );

        quantity.value = '1';
      });

      sizes.appendChild(button);
    });
  }

  // Click nut mau
  colorButtons.forEach(button => {
    button.addEventListener('click', () => {
      chooseColor(button.dataset.color);
    });
  });

  // Click anh thu nho
  thumbButtons.forEach(button => {
    button.addEventListener('click', () => {
      chooseColor(button.dataset.color);
    });
  });

  // Kiem tra lai truoc khi gui gio hang
  form.addEventListener('submit', event => {
    const picked = variants.find(
      v => String(v.id) === selectedId.value
    );

    const count = Number(quantity.value);

    if (
      !picked ||
      !Number.isInteger(count) ||
      count < 1 ||
      count > Math.min(100, picked.stock)
    ) {
      event.preventDefault();
      notice.textContent =
        'Hãy chọn màu, size và số lượng còn hàng.';
    }
  });

  // Mac dinh chon mau dau tien con hang
  const firstWithStock = colorButtons.find(button =>
    variants.some(v =>
      v.color === button.dataset.color && v.stock > 0
    )
  );

  const first = firstWithStock || colorButtons[0];

  if (first) {
    chooseColor(first.dataset.color);
  }
});
