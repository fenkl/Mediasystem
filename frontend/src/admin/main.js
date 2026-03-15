import '../styles/admin/base.css';
import '../styles/admin/liveticker.css';
import '../styles/admin/profilgruppen.css';
import '../styles/admin/stationsgruppen.css';
import '../styles/admin/benutzer.css';
import '../styles/admin/main.css';

// Libs
import { initFooterYear } from '../lib/layout.js';
import { switchContent, PATHS, toggleLoading } from './common.js';

// Module
import { getLiveticker, saveNewLiveticker, addLiveticker } from './liveticker.js';

import {
  fetchProfilesAndDisplay,
  uploadFile,
  addProfilinhalt,
  addProfilgruppe,
  editProfilgruppe,
  startedelProfilgruppe,
  saveProfilinhalt,
  modalSaveEdit,
  SaveNewContent,
  saveNewProfilgruppe,
  saveeditedProfilgruppe
} from './profilgruppen.js';

import {
  loadStationsgruppen,
  addStationsgruppe,
  delStationsgruppe,
  saveNewStationsgruppe,
  loadStations,
  selectedStationsgruppenName,
  saveNewStation,
  addStation,
  delStation,
  makeTableHeadersSticky,
  clearStationsSearch
} from './stationsgruppen.js';

import {
  loadSystemUsers,
  loadEmployees,
  searchEmployees,
  searchSystemUsers,
  addSystemUser,
  deleteSystemUser,
  clearSearch,
  changeUserRole
} from './benutzer.js';

import { editGruppenrechteButton, saveNewGruppenRechte } from './berechtigungen.js';

/* ────────────────────────────────────────────────────────────────
   ENV / Pfade
   ──────────────────────────────────────────────────────────────── */
const IS_DEV = !!import.meta?.env?.DEV;
const LOGIN_URL = IS_DEV ? '/src/admin/login.html' : '/admin/login.html';
const ADMIN_URL = IS_DEV ? '/src/admin/index.html' : '/admin/index.html';

/* ────────────────────────────────────────────────────────────────
   Auth-Guard: wenn nicht eingeloggt → Login (mit next)
   ──────────────────────────────────────────────────────────────── */
(async function requireAuth() {
  const loginWithNext = `${PATHS.login}?next=${encodeURIComponent(PATHS.admin)}`;
  try {
    const res = await fetch('/api/auth/me', { credentials: 'include', cache: 'no-store' });
    if (!res.ok) {
      window.location.replace(loginWithNext);
      return;
    }
  } catch {
    window.location.replace(loginWithNext);
    return;
  }
})();

/* ────────────────────────────────────────────────────────────────
   Globals für HTML-onclicks (bewusst)
   ──────────────────────────────────────────────────────────────── */
Object.assign(window, {
  // Liveticker
  saveNewLiveticker,
  addLiveticker,

  // Profilgruppen
  addProfilinhalt,
  addProfilgruppe,
  saveProfilinhalt,
  editProfilgruppe,
  startedelProfilgruppe,
  modalSaveEdit,
  SaveNewContent,
  saveNewProfilgruppe,
  saveeditedProfilgruppe,

  // Stationsgruppen
  addStationsgruppe,
  delStationsgruppe,
  saveNewStationsgruppe,
  selectedStationsgruppenName,
  saveNewStation,
  addStation,
  delStation,
  makeTableHeadersSticky,
  clearStationsSearch,

  // Benutzer
  addSystemUser,
  deleteSystemUser,
  clearSearch,
  changeUserRole,
  loadSystemUsers,
  loadEmployees,

  // Berechtigungen
  editGruppenrechteButton,
  saveNewGruppenRechte
});

/* ────────────────────────────────────────────────────────────────
   Admin-Elemente sichtbar/unsichtbar je nach Rolle
   ──────────────────────────────────────────────────────────────── */
async function applyAdminVisibility() {
  try {
    const res = await fetch('/api/auth/me', { credentials: 'include', cache: 'no-store' });
    if (!res.ok) throw new Error(String(res.status));
    const data = await res.json();
    const isAdmin = !!data?.user?.admin;

    document.querySelectorAll('[data-admin-only]').forEach(el => {
      if (isAdmin) {
        el.removeAttribute('disabled');
        el.style.display = '';
      } else {
        if (el.tagName === 'BUTTON' || el.tagName === 'INPUT') el.setAttribute('disabled', 'disabled');
        el.style.display = 'none';
      }
    });

    const logoutBtn = document.getElementById('logoutButton');
    if (logoutBtn && data?.user?.username) {
      logoutBtn.textContent = `Abmelden: ${data.user.username}${isAdmin ? ' (Admin)' : ''}`;
    }
  } catch {
    window.location.replace(PATHS.login);
  }
}

/* ────────────────────────────────────────────────────────────────
   Bootstrapping
   ──────────────────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  initFooterYear();

  // Help-Link
  document.getElementById('helpIcon')?.addEventListener('click', () => {
    // window.open('https://github.com/repo/wiki',)
    console.log('Help');
  });

  // Logout
  document.getElementById('logoutButton')?.addEventListener('click', async () => {
    try {
      await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
    } finally {
      window.location.replace(PATHS.login);
    }
  });

  applyAdminVisibility();

  // Initiale Ansicht
  switchContent('livetickerLink');
  getLiveticker();
  // Mini-Helper
  const on = (selector, type, handler, prevent = true) => {
    const el = document.querySelector(selector);
    if (!el) return;
    el.addEventListener(type, ev => {
      if (prevent) ev.preventDefault?.();
      handler(ev, el);
    });
  };
  const onEnter = (selector, fn) => {
    const el = document.querySelector(selector);
    if (!el) return;
    el.addEventListener('keydown', ev => {
      if (ev.key === 'Enter') {
        ev.preventDefault();
        fn();
      }
    });
  };

  // Navbar
  on('#livetickerLink', 'click', () => {
    switchContent('livetickerLink');
    getLiveticker();
  });

  on('#profileLink', 'click', () => {
    switchContent('profileLink');
    const profileContent = document.querySelector('.profile-content');
    if (profileContent) profileContent.innerHTML = '';
    fetchProfilesAndDisplay();
  });

  on('#stationsgruppenLink', 'click', () => {
    switchContent('stationsgruppenLink');
    if (typeof selectedStationsgruppenName === 'undefined') {
      loadStations();
    }
    loadStationsgruppen();
    makeTableHeadersSticky();
  });

  on('#benutzerLink', 'click', () => {
    switchContent('benutzerLink');
    loadSystemUsers();
    loadEmployees();

  });

  // Modals: Enter triggert Primary-Action
  document.querySelectorAll('.modal').forEach(modal => {
    modal.addEventListener('keydown', ev => {
      if (ev.key === 'Enter') {
        ev.preventDefault();
        modal.querySelector('.modal-save-button')?.click();
      }
    });
  });

  // Suchen mit Enter
  onEnter('#searchSystemUserInput', searchSystemUsers);
  onEnter('#searchEmployeeInput', searchEmployees);

  // Upload-Submit abfangen
  document
    .querySelector('#file-upload-container input[type="submit"]')
    ?.addEventListener('click', ev => {
      ev.preventDefault();
      uploadFile();
    });
  // console.log("Alles geladen!");
});
