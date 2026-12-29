document.addEventListener('DOMContentLoaded', () => {
  const searchInput = document.querySelector('#kasir-product-search');
  const productCards = Array.from(document.querySelectorAll('[data-product-card]'));
  const catalogGroups = Array.from(document.querySelectorAll('[data-catalog-group]'));
  const categoryLinks = Array.from(document.querySelectorAll('[data-category-link]'));
  const productCount = document.querySelector('#kasir-product-count');
  const noResults = document.querySelector('#kasir-no-results');

  if (searchInput && productCount) {
    const filterProducts = () => {
      const query = searchInput.value.trim().toLocaleLowerCase();
      let visibleCount = 0;

      productCards.forEach((card) => {
        const matchesSearch = card.dataset.search.toLocaleLowerCase().includes(query);
        card.classList.toggle('d-none', !matchesSearch);
        if (matchesSearch) visibleCount++;
      });

      catalogGroups.forEach((group) => {
        const groupHasResults = group.querySelector('[data-product-card]:not(.d-none)') !== null;
        group.hidden = Boolean(query) && !groupHasResults;
      });

      categoryLinks.forEach((link) => {
        const group = document.getElementById(link.hash.slice(1));
        link.hidden = Boolean(query) && (!group || group.hidden);
      });

      productCount.textContent = query
        ? `${visibleCount} produk cocok`
        : `${visibleCount} produk tersedia`;
      if (noResults) noResults.classList.toggle('d-none', visibleCount > 0);
    };

    searchInput.addEventListener('input', filterProducts);
    filterProducts();
  }

  const paymentMethod = document.querySelector('#payment-method');
  const cashField = document.querySelector('#cash-field');
  const cashInput = document.querySelector('#cash-paid');
  const totalElement = document.querySelector('#cart-total');
  const changeAmount = document.querySelector('#change-amount');
  const cashPresets = document.querySelectorAll('[data-cash-preset]');

  if (paymentMethod && cashField && cashInput && totalElement && changeAmount) {
    const total = Number(totalElement.dataset.total);
    const formatRupiah = (value) => `Rp ${new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 }).format(value)}`;

    const updatePaymentFields = () => {
      const isCash = paymentMethod.value === 'Tunai';
      cashField.hidden = !isCash;
      cashInput.required = isCash;
      cashInput.min = total;
      const paid = Number(cashInput.value) || 0;
      changeAmount.textContent = formatRupiah(Math.max(0, paid - total));
      cashPresets.forEach((preset) => {
        const presetValue = preset.dataset.cashPreset === 'exact'
          ? total
          : Number(preset.dataset.cashPreset);
        preset.disabled = presetValue < total;
      });
    };

    paymentMethod.addEventListener('change', updatePaymentFields);
    cashInput.addEventListener('input', updatePaymentFields);
    cashPresets.forEach((preset) => {
      preset.addEventListener('click', () => {
        cashInput.value = preset.dataset.cashPreset === 'exact'
          ? total
          : preset.dataset.cashPreset;
        cashInput.dispatchEvent(new Event('input', { bubbles: true }));
        cashInput.focus();
      });
    });
    updatePaymentFields();
  }

  const mobileNav = document.querySelector('#admin-sidebar');
  const mobileNavToggle = document.querySelector('[data-mobile-nav-toggle]');
  const mobileNavClose = document.querySelector('[data-mobile-nav-close]');
  const mobileNavBackdrop = document.querySelector('[data-mobile-nav-backdrop]');

  if (mobileNav && mobileNavToggle && mobileNavClose && mobileNavBackdrop) {
    const closeMobileNav = () => {
      mobileNav.classList.remove('is-open');
      mobileNavToggle.setAttribute('aria-expanded', 'false');
      mobileNavToggle.setAttribute('aria-label', 'Buka menu');
      mobileNavBackdrop.hidden = true;
      document.body.classList.remove('mobile-nav-open');
      mobileNavToggle.focus({ preventScroll: true });
    };

    mobileNavToggle.addEventListener('click', () => {
      mobileNav.classList.add('is-open');
      mobileNavToggle.setAttribute('aria-expanded', 'true');
      mobileNavToggle.setAttribute('aria-label', 'Tutup menu');
      mobileNavBackdrop.hidden = false;
      document.body.classList.add('mobile-nav-open');
      mobileNav.querySelector('.sidebar-link.active, .sidebar-link')?.focus({ preventScroll: true });
    });

    mobileNavClose.addEventListener('click', closeMobileNav);
    mobileNavBackdrop.addEventListener('click', closeMobileNav);
    mobileNav.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', closeMobileNav);
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && mobileNav.classList.contains('is-open')) {
        closeMobileNav();
      }
    });
  }
});
