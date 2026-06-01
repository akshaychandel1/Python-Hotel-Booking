'use strict';

const API = 'http://localhost:8000/api';
const PAGE_SIZE = 20;

/* ═══════════════════════════════════════════════════════════
   AUTH
═══════════════════════════════════════════════════════════ */
const auth = {
  get token()   { return localStorage.getItem('hh_access'); },
  get refresh() { return localStorage.getItem('hh_refresh'); },
  get user()    { return JSON.parse(localStorage.getItem('hh_user') || 'null'); },

  save(access, refresh, user) {
    localStorage.setItem('hh_access',  access);
    localStorage.setItem('hh_refresh', refresh);
    localStorage.setItem('hh_user',    JSON.stringify(user));
  },
  clear() {
    ['hh_access','hh_refresh','hh_user'].forEach(k => localStorage.removeItem(k));
  },
  get headers() {
    const h = { 'Content-Type': 'application/json' };
    if (this.token) h['Authorization'] = `Bearer ${this.token}`;
    return h;
  },
  get isLoggedIn() { return !!this.token; },
};

/* ═══════════════════════════════════════════════════════════
   API HELPER — auto-refresh on 401
═══════════════════════════════════════════════════════════ */
async function req(url, opts = {}) {
  let resp = await fetch(url, { headers: auth.headers, ...opts });

  if (resp.status === 401 && auth.refresh) {
    const rr = await fetch(`${API}/auth/token/refresh/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: auth.refresh }),
    });
    if (rr.ok) {
      const { access } = await rr.json();
      auth.save(access, auth.refresh, auth.user);
      resp = await fetch(url, { headers: auth.headers, ...opts });
    } else {
      auth.clear(); updateNav();
    }
  }
  return resp;
}

/* ═══════════════════════════════════════════════════════════
   STATE
═══════════════════════════════════════════════════════════ */
const state = {
  rooms:      [],
  categories: [],
  amenities:  [],
  totalCount: 0,
  currentPage: 1,
  currentRoom: null,

  search: { checkIn: '', checkOut: '', guests: '' },
  filters: {
    categoryId: '',
    maxPrice:   null,
    capacity:   1,
    amenities:  [],
    ordering:   'room_number',
  },
};

/* Gradient palette for room thumbnails — cycles by room id */
const GRADIENTS = [
  ['#726E75','#948B89','#B6A39E'],
  ['#5c5960','#726E75','#948B89'],
  ['#948B89','#B6A39E','#D0D1AC'],
  ['#4a474d','#726E75','#B6A39E'],
  ['#726E75','#B6A39E','#DDE0BD'],
];

function gradient(id) {
  const [a,b,c] = GRADIENTS[id % GRADIENTS.length];
  return `linear-gradient(135deg, ${a} 0%, ${b} 55%, ${c} 100%)`;
}

/* ═══════════════════════════════════════════════════════════
   BOOT
═══════════════════════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', async () => {
  setDateDefaults();
  updateNav();
  await Promise.all([loadCategories(), loadAmenities()]);
  await loadRooms();
});

function setDateDefaults() {
  const today    = new Date();
  const tomorrow = new Date(today);
  tomorrow.setDate(today.getDate() + 1);
  document.getElementById('search-checkin').min  = fmt(today);
  document.getElementById('search-checkout').min = fmt(tomorrow);
}

function fmt(d) { return d.toISOString().split('T')[0]; }

/* ═══════════════════════════════════════════════════════════
   NAV
═══════════════════════════════════════════════════════════ */
function updateNav() {
  const guest = document.getElementById('nav-guest');
  const user  = document.getElementById('nav-user');
  const greet = document.getElementById('user-greeting');

  if (auth.isLoggedIn && auth.user) {
    guest.classList.add('hidden');
    user.classList.remove('hidden');
    const name = auth.user.first_name || auth.user.username;
    greet.textContent = `Hello, ${name}`;
  } else {
    guest.classList.remove('hidden');
    user.classList.add('hidden');
  }
}

/* ═══════════════════════════════════════════════════════════
   DATA LOADING
═══════════════════════════════════════════════════════════ */
async function loadCategories() {
  try {
    const data = await fetch(`${API}/categories/`).then(r => r.json());
    state.categories = data.results ?? data;

    const sel = document.getElementById('filter-category');
    state.categories.forEach(c => {
      const o = document.createElement('option');
      o.value = c.id; o.textContent = c.name;
      sel.appendChild(o);
    });

    document.getElementById('stat-categories').textContent = state.categories.length;
  } catch(e) { console.warn('categories:', e); }
}

async function loadAmenities() {
  try {
    const data = await fetch(`${API}/amenities/`).then(r => r.json());
    state.amenities = data.results ?? data;

    const wrap = document.getElementById('amenity-filters');
    state.amenities.forEach(a => {
      wrap.insertAdjacentHTML('beforeend', `
        <label class="amenity-check">
          <input type="checkbox" id="am-${a.id}" value="${a.id}"
                 onchange="toggleAmenity(${a.id})" />
          ${a.name}
        </label>`);
    });

    document.getElementById('stat-amenities').textContent = state.amenities.length;
  } catch(e) { console.warn('amenities:', e); }
}

async function loadRooms(page = 1) {
  const grid = document.getElementById('rooms-grid');
  grid.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Finding rooms…</p></div>`;

  try {
    const qs = buildQS(page);
    const data = await fetch(`${API}/rooms/?${qs}`).then(r => r.json());

    state.rooms      = data.results;
    state.totalCount = data.count;
    state.currentPage = page;

    renderRooms(data.results);
    renderPagination(data.count, page);

    const countEl = document.getElementById('rooms-count');
    countEl.textContent = `${data.count} room${data.count !== 1 ? 's' : ''} found`;
    document.getElementById('stat-rooms').textContent = data.count;
  } catch(e) {
    grid.innerHTML = `
      <div class="empty-state">
        <div class="empty-state-icon">⚠️</div>
        <p>Could not reach the server.<br/>Make sure Django is running on <strong>localhost:8000</strong>.</p>
      </div>`;
    console.error(e);
  }
}

function buildQS(page = 1) {
  const p = new URLSearchParams();

  if (state.search.checkIn)  p.set('check_in',  state.search.checkIn);
  if (state.search.checkOut) p.set('check_out', state.search.checkOut);

  const capacity = Math.max(state.filters.capacity, parseInt(state.search.guests) || 1);
  if (capacity > 1) p.set('min_capacity', capacity);

  if (state.filters.maxPrice)    p.set('max_price', state.filters.maxPrice);
  if (state.filters.categoryId)  p.set('category',  state.filters.categoryId);
  state.filters.amenities.forEach(id => p.append('amenities', id));
  if (state.filters.ordering)    p.set('ordering',  state.filters.ordering);

  p.set('page', page);
  return p.toString();
}

/* ═══════════════════════════════════════════════════════════
   RENDER ROOMS
═══════════════════════════════════════════════════════════ */
function renderRooms(rooms) {
  const grid = document.getElementById('rooms-grid');

  if (!rooms.length) {
    grid.innerHTML = `
      <div class="empty-state">
        <div class="empty-state-icon">🔍</div>
        <p>No rooms match your criteria.<br/>Try adjusting the filters.</p>
      </div>`;
    return;
  }

  grid.innerHTML = rooms.map(roomCard).join('');
}

function roomCard(r) {
  const tags = r.amenities.slice(0, 3)
    .map(a => `<span class="amenity-tag">${a.name}</span>`).join('');
  const more = r.amenities.length > 3
    ? `<span class="amenity-tag">+${r.amenities.length - 3}</span>` : '';

  const grad  = gradient(r.id);
  const price = parseFloat(r.price_per_night).toFixed(0);
  const avail = r.status === 'available';

  return `
  <div class="room-card" onclick="openRoomModal(${r.id})">
    <div class="room-thumb">
      <div class="room-thumb-bg" style="background:${grad}"></div>
      <div class="room-thumb-watermark">${r.room_number}</div>

      <div class="room-thumb-top">
        <span class="category-badge">${r.category.name}</span>
        <span class="status-indicator">
          <span class="status-dot ${r.status}"></span>
          <span class="status-text">${r.status}</span>
        </span>
      </div>

      <div class="room-thumb-bottom">
        <span class="room-floor-tag">Floor ${r.floor}</span>
      </div>
    </div>

    <div class="room-body">
      <div class="room-number-label">Room ${r.room_number}</div>
      <div class="room-meta-text">${r.category.name} &nbsp;·&nbsp; up to ${r.capacity} guests</div>

      <div class="amenities-row">
        ${tags || ''}${more}
        ${!r.amenities.length ? '<span style="color:var(--c4);font-size:0.72rem">No amenities listed</span>' : ''}
      </div>

      <div class="room-footer">
        <div class="price-block">
          <div class="price-value">₹${price}</div>
          <div class="price-unit">per night</div>
        </div>
        <div class="capacity-tag">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
          ${r.capacity}
        </div>
        <button class="btn-book ${avail ? '' : 'unavailable'}"
                onclick="event.stopPropagation(); openRoomModal(${r.id})">
          ${avail ? 'Book Now' : r.status === 'occupied' ? 'Occupied' : 'Unavailable'}
        </button>
      </div>
    </div>
  </div>`;
}

/* ═══════════════════════════════════════════════════════════
   PAGINATION
═══════════════════════════════════════════════════════════ */
function renderPagination(total, current) {
  const pages = Math.ceil(total / PAGE_SIZE);
  const wrap  = document.getElementById('pagination');
  if (pages <= 1) { wrap.innerHTML = ''; return; }

  let html = '';
  if (current > 1)
    html += `<button class="page-btn" onclick="loadRooms(${current-1})">← Prev</button>`;
  for (let p = 1; p <= pages; p++)
    html += `<button class="page-btn ${p===current?'active':''}" onclick="loadRooms(${p})">${p}</button>`;
  if (current < pages)
    html += `<button class="page-btn" onclick="loadRooms(${current+1})">Next →</button>`;

  wrap.innerHTML = html;
}

/* ═══════════════════════════════════════════════════════════
   SEARCH & FILTERS
═══════════════════════════════════════════════════════════ */
function handleSearch() {
  state.search = {
    checkIn:  document.getElementById('search-checkin').value,
    checkOut: document.getElementById('search-checkout').value,
    guests:   document.getElementById('search-guests').value,
  };
  loadRooms(1);
  document.getElementById('rooms-section').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* also search on Enter key in any search-card input */
document.querySelectorAll('.search-card input').forEach(input => {
  input.addEventListener('keydown', e => { if (e.key === 'Enter') handleSearch(); });
});

function applyFilters() {
  state.filters.categoryId = document.getElementById('filter-category').value;
  state.filters.ordering   = document.getElementById('sort-select').value;
  loadRooms(1);
}

function updatePriceLabel(val) {
  const v = parseInt(val);
  state.filters.maxPrice = v >= 1000 ? null : v;
  document.getElementById('price-label').textContent = v >= 1000 ? 'Any' : `₹${v}`;
}

function changeCapacity(delta) {
  const next = Math.max(1, state.filters.capacity + delta);
  state.filters.capacity = next;
  document.getElementById('capacity-value').textContent = next;
  applyFilters();
}

function toggleAmenity(id) {
  const idx = state.filters.amenities.indexOf(id);
  if (idx === -1) state.filters.amenities.push(id);
  else state.filters.amenities.splice(idx, 1);
  applyFilters();
}

function clearFilters() {
  state.search  = { checkIn: '', checkOut: '', guests: '' };
  state.filters = { categoryId: '', maxPrice: null, capacity: 1, amenities: [], ordering: 'room_number' };

  document.getElementById('search-checkin').value   = '';
  document.getElementById('search-checkout').value  = '';
  document.getElementById('search-guests').value    = '';
  document.getElementById('filter-category').value  = '';
  document.getElementById('filter-max-price').value = 1000;
  document.getElementById('price-label').textContent = 'Any';
  document.getElementById('capacity-value').textContent = '1';
  document.getElementById('sort-select').value = 'room_number';
  document.querySelectorAll('#amenity-filters input[type="checkbox"]')
    .forEach(cb => { cb.checked = false; });

  loadRooms(1);
}

/* ═══════════════════════════════════════════════════════════
   ROOM MODAL
═══════════════════════════════════════════════════════════ */
function openRoomModal(id) {
  const room = state.rooms.find(r => r.id === id);
  if (!room) return;
  state.currentRoom = room;

  const grad  = gradient(room.id);
  const price = parseFloat(room.price_per_night).toFixed(0);
  const avail = room.status === 'available';
  const today = fmt(new Date());

  const amenities = room.amenities.length
    ? room.amenities.map(a => `<span class="amenity-chip">${a.name}</span>`).join('')
    : '<span style="color:var(--c4);font-size:0.85rem">No amenities listed</span>';

  let bookingSection = '';

  if (!avail) {
    bookingSection = `
      <div class="not-available-note">
        This room is currently <strong>${room.status}</strong> and cannot be booked.
      </div>`;
  } else if (!auth.isLoggedIn) {
    bookingSection = `
      <div class="login-prompt">
        <p>Sign in to reserve this room.</p>
        <button class="btn-login-prompt"
                onclick="closeModal('room-overlay'); openAuth('login')">
          Sign In to Book
        </button>
      </div>`;
  } else {
    const ci = state.search.checkIn  || '';
    const co = state.search.checkOut || '';
    bookingSection = `
      <div class="booking-form-card">
        <h3>Reserve This Room</h3>
        <div class="booking-dates-row">
          <div class="form-group">
            <label>Check-in</label>
            <input type="date" id="book-ci" value="${ci}" min="${today}"
                   oninput="calcTotal()" />
          </div>
          <div class="form-group">
            <label>Check-out</label>
            <input type="date" id="book-co" value="${co}" min="${today}"
                   oninput="calcTotal()" />
          </div>
        </div>
        <div class="form-group">
          <label>Guests</label>
          <input type="number" id="book-guests" min="1" max="${room.capacity}" value="1" />
        </div>
        <div class="cost-preview">
          <span class="cost-preview-label">Estimated Total</span>
          <span class="cost-preview-value" id="cost-preview">—</span>
        </div>
        <div class="form-error hidden" id="book-error"></div>
        <button class="btn-modal-submit" onclick="submitBooking(${room.id})">
          Confirm Reservation
        </button>
      </div>`;
  }

  document.getElementById('room-modal-content').innerHTML = `
    <div class="room-modal-hero" style="background:${grad}">
      <div class="room-modal-wm">${room.room_number}</div>
      <span class="category-badge">${room.category.name}</span>
    </div>
    <div class="room-modal-body">
      <h2 class="room-modal-title">Room ${room.room_number}</h2>
      <p class="room-modal-meta">${room.category.name} &nbsp;·&nbsp; Floor ${room.floor}</p>

      <div class="detail-grid">
        <div class="detail-tile">
          <div class="detail-tile-value">₹${price}</div>
          <div class="detail-tile-label">Per Night</div>
        </div>
        <div class="detail-tile">
          <div class="detail-tile-value">${room.capacity}</div>
          <div class="detail-tile-label">Max Guests</div>
        </div>
        <div class="detail-tile">
          <div class="detail-tile-value">${room.floor}</div>
          <div class="detail-tile-label">Floor</div>
        </div>
      </div>

      ${room.description ? `<p style="font-size:0.875rem;color:var(--c4);margin-bottom:1.25rem">${room.description}</p>` : ''}

      <div class="amenity-list">${amenities}</div>
      ${bookingSection}
    </div>`;

  openModal('room-overlay');

  /* pre-fill total if dates came from search */
  if (auth.isLoggedIn && avail && state.search.checkIn && state.search.checkOut) calcTotal();
}

function calcTotal() {
  const ci = document.getElementById('book-ci')?.value;
  const co = document.getElementById('book-co')?.value;
  const el = document.getElementById('cost-preview');
  if (!el || !state.currentRoom) return;

  if (ci && co && ci < co) {
    const nights = Math.round((new Date(co) - new Date(ci)) / 86400000);
    const total  = nights * parseFloat(state.currentRoom.price_per_night);
    el.textContent = `₹${total.toFixed(2)} · ${nights} night${nights > 1 ? 's' : ''}`;
  } else {
    el.textContent = '—';
  }
}

async function submitBooking(roomId) {
  const ci     = document.getElementById('book-ci').value;
  const co     = document.getElementById('book-co').value;
  const guests = document.getElementById('book-guests').value;
  const errEl  = document.getElementById('book-error');
  errEl.classList.add('hidden');

  if (!ci || !co) {
    showError(errEl, 'Please select both check-in and check-out dates.'); return;
  }
  if (ci >= co) {
    showError(errEl, 'Check-out must be after check-in.'); return;
  }

  const btn = document.querySelector('#room-modal-content .btn-modal-submit');
  if (btn) { btn.disabled = true; btn.textContent = 'Booking…'; }

  try {
    const resp = await req(`${API}/bookings/`, {
      method: 'POST',
      body: JSON.stringify({ room: roomId, check_in: ci, check_out: co,
                              guests_count: parseInt(guests) }),
    });
    const data = await resp.json();

    if (resp.ok) {
      closeModal('room-overlay');
      toast(`Booking confirmed! Total: ₹${data.total_cost}`, 'success');
      loadRooms(state.currentPage);
    } else {
      const msg = data.non_field_errors?.[0]
               || data.room?.[0]
               || data.check_in?.[0]
               || data.check_out?.[0]
               || 'Booking failed. Please try again.';
      showError(errEl, msg);
      if (btn) { btn.disabled = false; btn.textContent = 'Confirm Reservation'; }
    }
  } catch(e) {
    showError(errEl, 'Network error. Is the server running?');
    if (btn) { btn.disabled = false; btn.textContent = 'Confirm Reservation'; }
  }
}

/* ═══════════════════════════════════════════════════════════
   MY BOOKINGS
═══════════════════════════════════════════════════════════ */
async function openMyBookings() {
  if (!auth.isLoggedIn) { openAuth('login'); return; }

  const list = document.getElementById('bookings-list');
  const sub  = document.getElementById('bookings-subtitle');
  list.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Loading…</p></div>`;
  sub.textContent = '';
  openModal('bookings-overlay');

  try {
    const resp = await req(`${API}/bookings/`);
    const data = await resp.json();
    const items = data.results ?? [];

    sub.textContent = `${items.length} booking${items.length !== 1 ? 's' : ''}`;

    if (!items.length) {
      list.innerHTML = `
        <div style="text-align:center;padding:3rem 1rem;color:var(--c4)">
          <div style="font-size:2.5rem;margin-bottom:0.75rem;opacity:0.4">🛏️</div>
          <p>No bookings yet.</p>
        </div>`;
      return;
    }

    list.innerHTML = items.map(bookingCard).join('');
  } catch(e) {
    list.innerHTML = `<div style="text-align:center;padding:2rem;color:var(--c4)">Failed to load bookings.</div>`;
  }
}

function bookingCard(b) {
  const nights = Math.round((new Date(b.check_out) - new Date(b.check_in)) / 86400000);
  const ci = new Date(b.check_in).toLocaleDateString('en-GB',
    { day:'numeric', month:'short', year:'numeric' });
  const co = new Date(b.check_out).toLocaleDateString('en-GB',
    { day:'numeric', month:'short', year:'numeric' });
  const canCancel = b.status !== 'cancelled';

  return `
  <div class="booking-card" id="bk-${b.id}">
    <div class="booking-accent ${b.status}"></div>
    <div>
      <div class="booking-info-room">Room ${b.room_detail?.room_number ?? b.room}</div>
      <div class="booking-info-dates">${ci} → ${co} · ${nights} night${nights>1?'s':''}</div>
      <div class="booking-info-cost">₹${b.total_cost}</div>
    </div>
    <div class="booking-actions">
      <span class="status-pill ${b.status}">${b.status}</span>
      ${canCancel ? `<button class="btn-cancel" onclick="cancelBooking(${b.id})">Cancel</button>` : ''}
    </div>
  </div>`;
}

async function cancelBooking(id) {
  if (!confirm('Cancel this booking?')) return;
  try {
    const resp = await req(`${API}/bookings/${id}/cancel/`, { method: 'POST' });
    if (resp.ok) {
      toast('Booking cancelled.', 'success');
      openMyBookings();
    } else {
      toast('Could not cancel booking.', 'error');
    }
  } catch { toast('Network error.', 'error'); }
}

/* ═══════════════════════════════════════════════════════════
   AUTH FLOWS
═══════════════════════════════════════════════════════════ */
function openAuth(tab = 'login') {
  switchAuthTab(tab);
  openModal('auth-overlay');
}

function switchAuthTab(tab) {
  const isLogin = tab === 'login';
  document.getElementById('login-form').classList.toggle('hidden', !isLogin);
  document.getElementById('signup-form').classList.toggle('hidden', isLogin);
  document.getElementById('tab-login').classList.toggle('active', isLogin);
  document.getElementById('tab-signup').classList.toggle('active', !isLogin);
}

async function handleLogin(e) {
  e.preventDefault();
  const un  = document.getElementById('login-username').value;
  const pw  = document.getElementById('login-password').value;
  const err = document.getElementById('login-error');
  const btn = document.getElementById('login-btn');
  err.classList.add('hidden');
  btn.disabled = true; btn.textContent = 'Signing in…';

  try {
    const r = await fetch(`${API}/auth/login/`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: un, password: pw }),
    });
    const d = await r.json();

    if (r.ok) {
      const me = await fetch(`${API}/auth/me/`,
        { headers: { Authorization: `Bearer ${d.access}` } });
      const user = me.ok ? await me.json() : { username: un };
      auth.save(d.access, d.refresh, user);
      updateNav();
      closeModal('auth-overlay');
      toast(`Welcome back, ${user.first_name || user.username}! 👋`, 'success');
    } else {
      showError(err, d.detail || 'Invalid username or password.');
    }
  } catch { showError(err, 'Network error. Is the server running?'); }
  finally { btn.disabled = false; btn.textContent = 'Sign In'; }
}

async function handleSignup(e) {
  e.preventDefault();
  const fields = {
    username:   document.getElementById('signup-username').value,
    email:      document.getElementById('signup-email').value,
    password:   document.getElementById('signup-password').value,
    first_name: document.getElementById('signup-firstname').value,
    last_name:  document.getElementById('signup-lastname').value,
  };
  const err = document.getElementById('signup-error');
  const btn = document.getElementById('signup-btn');
  err.classList.add('hidden');
  btn.disabled = true; btn.textContent = 'Creating account…';

  try {
    const r = await fetch(`${API}/auth/signup/`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(fields),
    });
    const d = await r.json();

    if (r.ok) {
      toast('Account created! Signing you in…');
      await autoLogin(fields.username, fields.password);
    } else {
      const msg = d.username?.[0] || d.password?.[0] || d.email?.[0] || 'Sign up failed.';
      showError(err, msg);
    }
  } catch { showError(err, 'Network error.'); }
  finally { btn.disabled = false; btn.textContent = 'Create Account'; }
}

async function autoLogin(username, password) {
  const r = await fetch(`${API}/auth/login/`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  });
  if (!r.ok) return;
  const d  = await r.json();
  const me = await fetch(`${API}/auth/me/`,
    { headers: { Authorization: `Bearer ${d.access}` } });
  const user = me.ok ? await me.json() : { username };
  auth.save(d.access, d.refresh, user);
  updateNav();
  closeModal('auth-overlay');
  toast(`Welcome, ${user.first_name || user.username}! 🎉`, 'success');
}

function logout() {
  auth.clear();
  updateNav();
  toast('You\'ve been signed out.');
}

/* ═══════════════════════════════════════════════════════════
   MODAL HELPERS
═══════════════════════════════════════════════════════════ */
function openModal(id) {
  document.getElementById(id).classList.remove('hidden');
  document.body.style.overflow = 'hidden';
}
function closeModal(id) {
  document.getElementById(id).classList.add('hidden');
  document.body.style.overflow = '';
}

document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  ['auth-overlay','room-overlay','bookings-overlay'].forEach(id => {
    const el = document.getElementById(id);
    if (!el.classList.contains('hidden')) closeModal(id);
  });
});

/* ═══════════════════════════════════════════════════════════
   TOAST
═══════════════════════════════════════════════════════════ */
let toastTimer;
function toast(msg, type = '') {
  const el  = document.getElementById('toast');
  const ico = document.getElementById('toast-icon');
  const txt = document.getElementById('toast-message');
  const icons = { success: '✓', error: '✕', '': '·' };

  el.className = `toast${type ? ' ' + type : ''}`;
  ico.textContent = icons[type] ?? '·';
  txt.textContent = msg;
  el.classList.remove('hidden');

  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add('hidden'), 3500);
}

/* ═══════════════════════════════════════════════════════════
   UTILITIES
═══════════════════════════════════════════════════════════ */
function showError(el, msg) {
  el.textContent = msg;
  el.classList.remove('hidden');
}
