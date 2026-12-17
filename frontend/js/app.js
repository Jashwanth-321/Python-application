const API = "/api";
const CATEGORY_META = {
  beach: { icon: "🏖️", label: "Beach" },
  city: { icon: "🌆", label: "City" },
  culture: { icon: "🏛️", label: "Culture" },
  mountain: { icon: "🏔️", label: "Mountain" },
  adventure: { icon: "🧗", label: "Adventure" },
  nature: { icon: "🌿", label: "Nature" },
  spiritual: { icon: "🛕", label: "Spiritual" },
};
const EMAIL_KEY = "wanderlust.lastEmail";

const inr = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const $ = (selector) => document.querySelector(selector);
const state = { packages: [], selected: null };

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function formatDate(isoDate) {
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail)) message = body.detail.map((d) => d.msg).join(", ");
    } catch (_) {
      // Non-JSON error body: keep the generic message.
    }
    throw new Error(message);
  }
  return res.json();
}

function toast(message, type = "success") {
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  $("#toast").appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

/* Packages */

async function loadPackages() {
  const params = new URLSearchParams();
  const q = $("#q").value.trim();
  if (q) params.set("q", q);
  if ($("#category").value) params.set("category", $("#category").value);
  if ($("#max-price").value) params.set("max_price", $("#max-price").value);

  try {
    state.packages = await api(`/packages?${params}`);
    renderPackages();
  } catch (err) {
    toast(err.message, "error");
  }
}

function renderPackages() {
  $("#empty-state").hidden = state.packages.length > 0;
  $("#package-grid").innerHTML = state.packages
    .map((p) => {
      const meta = CATEGORY_META[p.category] ?? { icon: "✈️", label: p.category };
      const soldOut = p.seats_left === 0;
      return `
        <article class="card">
          <div class="card-visual cat-${escapeHtml(p.category)}">
            <span aria-hidden="true">${meta.icon}</span>
            <span class="badge">${escapeHtml(meta.label)}</span>
          </div>
          <div class="card-body">
            <h3>${escapeHtml(p.title)}</h3>
            <p class="muted">📍 ${escapeHtml(p.destination)}, ${escapeHtml(p.country)} · ${p.duration_days} days</p>
            <p class="desc">${escapeHtml(p.description)}</p>
            <div class="meta">
              <span>🗓 ${formatDate(p.start_date)}</span>
              <span class="${soldOut ? "sold" : "seats"}">${soldOut ? "Sold out" : `${p.seats_left} seats left`}</span>
            </div>
          </div>
          <div class="card-footer">
            <div>
              <small>from</small>
              <strong>${inr.format(p.price)}</strong>
              <small>per person</small>
            </div>
            <button class="btn primary" data-book="${p.id}" ${soldOut ? "disabled" : ""}>
              ${soldOut ? "Sold out" : "Book now"}
            </button>
          </div>
        </article>`;
    })
    .join("");
}

/* Booking dialog */

function openBooking(packageId) {
  const pkg = state.packages.find((p) => p.id === packageId);
  if (!pkg) return;

  state.selected = pkg;
  $("#package-id").value = pkg.id;
  $("#booking-summary").innerHTML = `
    <strong>${escapeHtml(pkg.title)}</strong>
    📍 ${escapeHtml(pkg.destination)} · 🗓 ${formatDate(pkg.start_date)} · ${pkg.duration_days} days`;

  const travelers = $("#travelers");
  travelers.max = Math.min(20, pkg.seats_left);
  travelers.value = 1;
  updateTotal();
  $("#booking-dialog").showModal();
}

function updateTotal() {
  const travelers = Math.max(1, Number($("#travelers").value) || 1);
  const price = state.selected ? state.selected.price : 0;
  $("#booking-total").textContent = inr.format(price * travelers);
}

async function submitBooking(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = Object.fromEntries(new FormData(form));
  const submitButton = form.querySelector('button[type="submit"]');

  if (!form.reportValidity()) return;

  const payload = {
    package_id: Number(data.package_id),
    customer_name: data.customer_name.trim(),
    customer_email: data.customer_email.trim(),
    phone: data.phone.trim(),
    travelers: Number(data.travelers),
  };

  submitButton.disabled = true;
  try {
    const booking = await api("/bookings", { method: "POST", body: JSON.stringify(payload) });
    $("#booking-dialog").close();
    form.reset();
    localStorage.setItem(EMAIL_KEY, booking.customer_email);
    $("#lookup-email").value = booking.customer_email;
    toast(`Booking confirmed! Reference: ${booking.reference}`);
    await Promise.all([loadPackages(), loadBookings()]);
  } catch (err) {
    toast(err.message, "error");
    await loadPackages();
  } finally {
    submitButton.disabled = false;
  }
}

/* My bookings */

async function loadBookings(event) {
  if (event) event.preventDefault();
  const email = $("#lookup-email").value.trim();
  if (!email) return;

  localStorage.setItem(EMAIL_KEY, email);
  try {
    renderBookings(await api(`/bookings?email=${encodeURIComponent(email)}`));
  } catch (err) {
    toast(err.message, "error");
  }
}

function renderBookings(bookings) {
  const list = $("#bookings-list");
  if (!bookings.length) {
    list.innerHTML = `<p class="muted">No bookings found for this email yet.</p>`;
    return;
  }
  list.innerHTML = bookings
    .map(
      (b) => `
        <div class="booking-row">
          <div>
            <strong>${escapeHtml(b.package_title)}</strong>
            <div class="muted">Ref ${escapeHtml(b.reference)} · ${b.travelers} traveler(s) · ${inr.format(b.total_price)}</div>
          </div>
          <span class="status ${escapeHtml(b.status)}">${escapeHtml(b.status)}</span>
          ${b.status === "confirmed" ? `<button class="btn danger" data-cancel="${escapeHtml(b.reference)}">Cancel booking</button>` : ""}
        </div>`
    )
    .join("");
}

async function cancelBooking(reference) {
  if (!confirm(`Cancel booking ${reference}? Your seats will be released.`)) return;
  try {
    await api(`/bookings/${encodeURIComponent(reference)}/cancel`, { method: "POST" });
    toast(`Booking ${reference} cancelled`);
    await Promise.all([loadPackages(), loadBookings()]);
  } catch (err) {
    toast(err.message, "error");
  }
}

/* Wiring */

function init() {
  $("#search-form").addEventListener("submit", (e) => {
    e.preventDefault();
    loadPackages();
  });
  $("#category").addEventListener("change", loadPackages);
  $("#max-price").addEventListener("change", loadPackages);

  $("#package-grid").addEventListener("click", (e) => {
    const button = e.target.closest("[data-book]");
    if (button) openBooking(Number(button.dataset.book));
  });

  $("#travelers").addEventListener("input", updateTotal);
  $("#booking-form").addEventListener("submit", submitBooking);

  $("#booking-dialog").addEventListener("click", (e) => {
    if (e.target.closest("[data-close]") || e.target === e.currentTarget) e.currentTarget.close();
  });

  $("#lookup-form").addEventListener("submit", loadBookings);
  $("#bookings-list").addEventListener("click", (e) => {
    const button = e.target.closest("[data-cancel]");
    if (button) cancelBooking(button.dataset.cancel);
  });

  const savedEmail = localStorage.getItem(EMAIL_KEY);
  if (savedEmail) {
    $("#lookup-email").value = savedEmail;
    loadBookings();
  }

  loadPackages();
}

document.addEventListener("DOMContentLoaded", init);
