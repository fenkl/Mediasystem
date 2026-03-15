import { delStation } from './stationsgruppen.js';

let modalTimeoutId = null;

export function isDevEnv() {
  const hasViteDev =
    (typeof import.meta !== 'undefined') &&
    !!import.meta?.env?.DEV;

  return Boolean(
    hasViteDev ||
    location.port === '5173' ||
    location.pathname.startsWith('/src/')
  );
}
export const PATHS = {
  admin: isDevEnv() ? '/src/admin/index.html' : '/admin/index.html',
  login: isDevEnv() ? '/src/admin/login.html' : '/admin/login.html',
  mediapc_error: isDevEnv() ? '/src/mediapc/error.html' : '/mediapc/error',
  mediapc_urlproxy_error: isDevEnv() ? '/src/mediapc/urlproxy_error.html' : '/mediapc/urlproxy_error',
  mediapc: isDevEnv() ? '/src/mediapc/index.html' : '/mediapc/index.html',
};

// optional: mappe „falsche“ next-URLs zwischen Dev/Prod um
function mapToEnv(path) {
  if (isDevEnv() && path.startsWith('/admin/')) return path.replace(/^\/admin\//, '/src/admin/');
  if (!isDevEnv() && path.startsWith('/src/admin/')) return path.replace(/^\/src\/admin\//, '/admin/');
  return path;
}

// nur gleiche Origin erlauben, sonst Fallback
export function sanitizeNext(next) {
  try {
    const u = new URL(next, location.origin);
    if (u.origin !== location.origin) throw new Error('cross-origin');
    return mapToEnv(u.pathname + u.search + u.hash);
  } catch {
    return PATHS.admin;
  }
}

// zentraler Redirect
export function redirectToLogin() {
  const next = encodeURIComponent(location.pathname + location.search);
  window.location.replace(`${PATHS.login}?next=${next}`);
}

/*
// Klein, aber wichtig: Bootstrap-5 Modal Helper (ohne jQuery)
function showBsModal(el) {
  const inst = window.bootstrap?.Modal.getOrCreateInstance(el);
  inst?.show();
}
function hideBsModal(el) {
  const inst = window.bootstrap?.Modal.getOrCreateInstance(el);
  inst?.hide();
}
*/

// Modal-Helper bevorzugt BS5, fallback jQuery nur wenn BS5 fehlt
function resolveEl(elOrId) {
  return typeof elOrId === 'string' ? document.getElementById(elOrId) : elOrId;
}

// Modal-Helper: bevorzugt BS5, Fallback jQuery
export function showBsModal(elOrId) {
  const el = resolveEl(elOrId);
  if (!el) {
    console.error('[showBsModal] Element nicht gefunden:', elOrId);
    return;
  }
  if (window.bootstrap?.Modal) {
    window.bootstrap.Modal.getOrCreateInstance(el).show();
    return;
  }
  if (window.$?.fn?.modal) {
    $(el).modal('show');
    return;
  }
  console.error('[showBsModal] Keine Modal-API vorhanden');
}

export function hideBsModal(elOrId) {
  const el = resolveEl(elOrId);
  if (!el) return;
  if (window.bootstrap?.Modal) {
    window.bootstrap.Modal.getOrCreateInstance(el).hide();
    return;
  }
  if (window.$?.fn?.modal) {
    $(el).modal('hide');
    return;
  }
}



/* ---------------- UI-Helfer ---------------- */

export function showModal(message, duration) {
  const modal = document.getElementById('result-modal-popup');
  if (!modal) return;

  if (modalTimeoutId !== null) {
    clearTimeout(modalTimeoutId);
    modal.style.display = 'none';
    setTimeout(() => showAndHideModal(modal, message, duration), 100);
  } else {
    showAndHideModal(modal, message, duration);
  }
}

export function showAndHideModal(modal, message, duration) {
  modal.style.display = 'block';
  modal.textContent = message;
  modalTimeoutId = setTimeout(() => {
    modal.style.display = 'none';
    modalTimeoutId = null;
  }, duration);
}

export function showSicherModal(message) {
  return new Promise(resolve => {
    const el = document.getElementById('modal-sicher');
    const body = document.getElementById('modal-sicher-body');
    const yes = document.getElementById('modal-sicher-ja');
    const no  = document.getElementById('modal-sicher-nein');
    body.textContent = message;

    const modal = window.bootstrap.Modal.getOrCreateInstance(el);

    const cleanup = (result) => {
      yes.removeEventListener('click', yesH);
      no.removeEventListener('click', noH);
      // Fokus jetzt schon aus dem Button nehmen
      document.activeElement?.blur();
      modal.hide();
      resolve(result);
    };
    const yesH = () => cleanup(true);
    const noH  = () => cleanup(false);

    yes.addEventListener('click', yesH);
    no.addEventListener('click',  noH);

    modal.show();
  });
}

export function showZuordnungProfilgruppeModal(title, profilgruppen, boodelButton = false, stationName = '') {
  const el = document.getElementById('modal-zuordnung-profilgruppe');
  const titleEl = el.querySelector('.modal-title');
  const body = document.getElementById('modal-zuordnung-client-body');

  titleEl.textContent = title;

  if (boodelButton) {
    let btn = document.getElementById('delStationButton');
    if (btn) btn.remove();
    btn = document.createElement('img');
    btn.id = 'delStationButton';
    btn.src = '/img/trash.png';
    btn.className = 'trash-icon-title';
    btn.alt = 'Löschen';
    btn.style.cursor = 'pointer';
    btn.addEventListener('click', () => {
      // Fokus vorher raus
      btn.blur();
      window.delStation?.(stationName);
    });
    titleEl.appendChild(btn);
  } else {
    const btn = document.getElementById('delStationButton');
    if (btn) btn.remove();
  }

  body.innerHTML = (profilgruppen?.length
    ? `<ul>${profilgruppen.map(p => `<li>${p}</li>`).join('')}</ul>`
    : '<p>Keine Profilgruppen zugeordnet</p>');

  window.bootstrap.Modal.getOrCreateInstance(el).show();
}


export function switchContent(newActiveElementId) {
  document.querySelectorAll('.content-area').forEach(area => { area.style.display = 'none'; });

  if (newActiveElementId === 'profileLink') {
    const btn = document.querySelector('.addProfilgruppeButton');
    if (btn) btn.style.visibility = 'visible';
  }

  const activeContent = document.querySelector(`#${newActiveElementId}-content`);
  if (activeContent) activeContent.style.display = 'block';

  const oldActive = document.querySelector('.nav-link.active');
  oldActive && oldActive.classList.remove('active');
  const newActive = document.getElementById(newActiveElementId);
  newActive && newActive.classList.add('active');
}

/* ---------------- Auth/Session ---------------- */

// 401/403 → zurück zur Login-Seite mit ?next=...
export function checkForLoginRedirect(data, xhr) {
  try {
    const onLoginPage =
      location.pathname.includes('/login.html') ||
      document.getElementById('loginForm') !== null;
    if (onLoginPage) return false;

    const status = xhr?.status ?? 0;
    if (status === 401 || status === 403) {
      redirectToLogin();
      return true;
    }

    const ct = (xhr?.getResponseHeader ? (xhr.getResponseHeader('Content-Type') || '') : '').toLowerCase();
    const isHtml = ct.includes('text/html');
    const body =
      typeof data === 'string' ? data :
      (xhr?.responseText && typeof xhr.responseText === 'string' ? xhr.responseText : '');

    if (isHtml && (/<form[^>]+id=["']loginForm["']/i.test(body) || /<h2[^>]*>\s*Login/i.test(body))) {
      redirectToLogin();
      return true;
    }
  } catch {
    redirectToLogin();
    return true;
  }
  return false;
}

// Für Stellen, wo aktiv geprüft wird, ob Session noch da ist
export async function SessionAbgelaufen() {
  try {
    const res = await fetch('/api/auth/me', { credentials: 'include' });
    return !res.ok;
  } catch {
    return true;
  }
}

export function toggleLoading(show) {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.style.display = show ? 'flex' : 'none';
    }
}


// eine globale Fallback-Funktion, die sofort umleitet
window.SessionAbgelaufen = function () {
  showModal('Session abgelaufen. Bitte neu einloggen.', 1500);
  redirectToLogin();
};
