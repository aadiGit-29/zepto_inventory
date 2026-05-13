/* ============================================================
   Zepto IMS — JavaScript
   ============================================================ */

// ─── Sidebar Toggle ───────────────────────────────────────
function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  if (window.innerWidth <= 900) {
    sidebar.classList.toggle('open');
  } else {
    document.body.classList.toggle('sidebar-collapsed');
  }
}

// Close sidebar when clicking outside on mobile
document.addEventListener('click', function (e) {
  if (window.innerWidth > 900) return;
  const sidebar = document.getElementById('sidebar');
  const toggle  = document.getElementById('sidebarToggle');
  if (sidebar && !sidebar.contains(e.target) && toggle && !toggle.contains(e.target)) {
    sidebar.classList.remove('open');
  }
});

// ─── Modals ───────────────────────────────────────────────
function openModal(id) {
  const el = document.getElementById(id);
  if (el) {
    el.style.display = 'flex';
    requestAnimationFrame(() => el.classList.add('open'));
    // Focus first input
    setTimeout(() => {
      const input = el.querySelector('input:not([type="hidden"]), select, textarea');
      if (input) input.focus();
    }, 120);
  }
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) {
    el.classList.remove('open');
    setTimeout(() => { el.style.display = 'none'; }, 150);
  }
}

function closeOnBackdrop(event, id) {
  if (event.target === document.getElementById(id)) closeModal(id);
}

// ESC key closes any open modal
document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') {
    document.querySelectorAll('.modal-overlay.open').forEach(el => {
      closeModal(el.id);
    });
  }
});

// ─── Password Toggle ──────────────────────────────────────
function togglePw(inputId, btn) {
  const input = document.getElementById(inputId);
  const icon  = btn.querySelector('i');
  if (!input) return;
  if (input.type === 'password') {
    input.type = 'text';
    icon.classList.replace('fa-eye', 'fa-eye-slash');
  } else {
    input.type = 'password';
    icon.classList.replace('fa-eye-slash', 'fa-eye');
  }
}

// ─── Auto-dismiss Flash Messages ─────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  setTimeout(() => {
    document.querySelectorAll('.flash').forEach(el => {
      el.style.transition = 'opacity 0.4s ease';
      el.style.opacity    = '0';
      setTimeout(() => el.remove(), 400);
    });
  }, 5000);
});

// ─── Confirm Buttons ─────────────────────────────────────
// Already handled inline via onsubmit="return confirm(...)"

// ─── Active Nav Highlight (already done server-side via Jinja) ───

// ─── Table Row Click to Open Link ────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('tr[data-href]').forEach(row => {
    row.style.cursor = 'pointer';
    row.addEventListener('click', () => { window.location = row.dataset.href; });
  });
});

// ─── Number Input — prevent negative via scroll ──────────
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('input[type="number"]').forEach(inp => {
    inp.addEventListener('wheel', e => e.preventDefault(), { passive: false });
  });
});

// ─── Enumerate helper used in Jinja (reports.html) ───────
// Jinja2 supports `loop.index0` natively. The enumerate() call in template
// may not work in all Jinja envs; we skip client-side polyfill here.
