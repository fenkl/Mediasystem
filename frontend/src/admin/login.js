import '../styles/admin/base.css';
import '../styles/admin/main.css';
import { initFooterYear } from '../lib/layout.js';
import { PATHS, isDevEnv, sanitizeNext } from './common.js';

const DEFAULT_NEXT = PATHS.admin;

// Debug-Schalter per localStorage steuerbar:
function redirectPaused() {
  return localStorage.getItem('pauseLoginRedirect') === '1';
}

function getNextUrl() {
  const p = new URLSearchParams(window.location.search);
  return sanitizeNext(p.get('next') || DEFAULT_NEXT);
}

// VERBESSERUNG: Behandelt 401 als erwartetes Ergebnis, nicht als Fehler
async function checkAlreadyLoggedIn() {
  try {
    if (redirectPaused()) {
      console.warn('[login] Auto-Redirect PAUSIERT (localStorage.pauseLoginRedirect=1)');
      return;
    }
    const res = await fetch('/api/auth/me', { credentials: 'include', cache: 'no-store' });

    // Fall 1: User ist nicht eingeloggt (Normalfall auf Login-Seite)
    if (res.status === 401) {
      console.debug('[login] Check: Nicht eingeloggt (401). Bleibe hier.');
      return;
    }

    // Fall 2: Eingeloggt -> Redirect
    const ct = res.headers.get('content-type') || '';
    if (res.ok && ct.includes('application/json')) {
      const to = getNextUrl();
      console.debug('[login] Check: Bereits eingeloggt (200), wechsle zu', to);
      window.location.replace(to);
    }
  } catch (e) {
    // Echte Netzwerkfehler (z.B. Server down) werden weiterhin gewarnt
    console.warn('[login] Check Fehler:', e);
  }
}

function showAlert(message, type = 'danger') {
  const box = document.getElementById('alertBox');
  if (!box) return;
  box.className = `alert alert-${type}`;
  box.textContent = message;
  box.classList.remove('d-none');
}

function setLoading(loading) {
  const btn = document.getElementById('loginButton');
  if (!btn) return;
  const text = btn.querySelector('.btn-text');
  const spinner = btn.querySelector('.spinner-border');
  if (loading) {
    btn.setAttribute('disabled', 'disabled');
    spinner?.classList.remove('d-none');
    if (text) text.textContent = 'Bitte warten…';
  } else {
    btn.removeAttribute('disabled');
    spinner?.classList.add('d-none');
    if (text) text.textContent = 'Login';
  }
}

async function doLogin(username, password) {
  const res = await fetch('/api/auth/login', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password })
  });
  console.debug('[login] POST /api/auth/login status=', res.status);

  if (!res.ok) {
    let msg = 'Login fehlgeschlagen.';
    try {
      const data = await res.json();
      msg = data?.message || data?.error || msg;
    } catch {}
    throw new Error(msg);
  }
  return res.json();
}

// VERBESSERUNG: Fängt Submit UND Klick ab, um URL-Parameter sicher zu verhindern
function wireUpForm() {
  const form = document.getElementById('loginForm');
  const btn = document.getElementById('loginButton');

  if (!form) {
    console.error('FATAL: Formular mit ID "loginForm" nicht gefunden! Das JS kann das Submit-Event nicht abfangen.');
    return;
  }

  // Gemeinsame Logik für Submit und Button-Click
  const handleLoginSubmit = async (ev) => {
    // STOPPT das Neuladen der Seite und die URL-Parameter
    ev.preventDefault();
    //console.log('[login] Event abgefangen:', ev.type);

    const username = /** @type {HTMLInputElement} */ (document.getElementById('username'))?.value?.trim();
    const password = /** @type {HTMLInputElement} */ (document.getElementById('password'))?.value ?? '';

    if (!username || !password) {
      showAlert('Bitte Benutzername und Passwort eingeben.', 'warning');
      return;
    }

    setLoading(true);
    try {
      await doLogin(username, password);

      if (redirectPaused()) {
        console.warn('[login] Auto-Redirect PAUSIERT – bleibe auf Login-Seite');
        showAlert('Login ok. Auto-Redirect ist pausiert.', 'success');
        return;
      }

      const to = getNextUrl();
      //console.log('[login] Erfolg! Gehe zu:', to);
      window.location.replace(to);

    } catch (e) {
      console.error('[login] Exception:', e);
      showAlert(e.message || 'Login fehlgeschlagen.', 'danger');
    } finally {
      setLoading(false);
    }
  };

  // 1. Submit Event (Enter-Taste, normaler Flow)
  form.addEventListener('submit', handleLoginSubmit);

  // 2. Click Event (Sicherheitsnetz)
  if (btn) {
    btn.addEventListener('click', handleLoginSubmit);
  }
}

document.addEventListener('DOMContentLoaded', () => {
  initFooterYear();
  wireUpForm();
  checkAlreadyLoggedIn();
});