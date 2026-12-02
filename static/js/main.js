document.addEventListener('DOMContentLoaded', function () {
  const menu = document.querySelector('.menu-toggle');
  const nav = document.getElementById('main-nav');
  if (menu && nav) {
    menu.addEventListener('click', () => {
      const open = nav.classList.toggle('open');
      menu.setAttribute('aria-expanded', String(open));
    });
  }

  const form = document.getElementById('compare-form');
  if (form) {
    const boxes = Array.from(form.querySelectorAll('input[name="product"]'));
    form.addEventListener('change', e => {
      if (!e.target.matches('input[name="product"]')) return;
      const selected = boxes.filter(box => box.checked);
      if (selected.length > 3 || new Set(selected.map(box => box.dataset.category)).size > 1) {
        e.target.checked = false;
        window.alert('Chỉ được chọn tối đa 3 sản phẩm trong cùng một danh mục.');
      }
    });
    form.addEventListener('submit', e => {
      if (boxes.filter(box => box.checked).length < 2) {
        e.preventDefault();
        window.alert('Vui lòng chọn ít nhất 2 sản phẩm để so sánh.');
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
