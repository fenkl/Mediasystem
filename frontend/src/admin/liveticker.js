import { showModal, showBsModal, hideBsModal, checkForLoginRedirect, showSicherModal, SessionAbgelaufen, toggleLoading } from './common.js';
import { ICONS } from '../lib/assets.js';

// Feste Bildpfade (kein data-Attribut mehr nötig)
const EDIT_IMG = ICONS.edit;
const TRASH_IMG = ICONS.trash;

let selectedRow_liveticker; // aktuell ausgewählte Zeile
let selected_LID;
let fpStart, fpEnd; // Variablen für die Flatpickr Instanzen

// Neue Funktion zur Flatpickr-Initialisierung
function initDatepickers() {
  const config = {
    enableTime: true,
    dateFormat: "Y-m-d\\TH:i", // Das Format für das Backend (verstecktes Feld)
    altInput: true,
    altFormat: "d.m.Y, H:i",   // Das Format für die Anzeige im Frontend
    locale: "de",              // Erzwingt Deutsch
    time_24hr: true            // Erzwingt 24-Stunden Format (kein AM/PM)
  };

  if (!fpStart) fpStart = flatpickr("#startDate", config);
  if (!fpEnd) fpEnd = flatpickr("#endDate", config);
}


export function getLiveticker() {
  toggleLoading(true);
  const livetickerContent = document.getElementById('livetickerContent');
  if (!livetickerContent) return;

  $.ajax({
    url: '/api/admin/getLiveticker',
    type: 'GET',
    contentType: 'application/json',
    success: function (response, textStatus, xhr) {
      if (checkForLoginRedirect(response, xhr)) return;

      if (response.success) {
        let tableHtml = `
          <h2 class="mt-3 text-white">Liveticker Verwaltung</h2>

          <div class="table-wrap table-responsive w-100 pb-0">
            <table id="liveTickerTable" class="table table-bordered mb-0 mt-0">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Text</th>
                  <th>Start</th>
                  <th>Ende</th>
                  <th><img src="${EDIT_IMG}" class="edit-icon-header" alt="Bearbeiten"></th>
                  <th><img src="${TRASH_IMG}" class="trash-icon-header" alt="Löschen"></th>
                </tr>
              </thead>
              <tbody id="liveTickerTableBody">
                ${ (response.message || []).map(l => `
                  <tr data-lid="${l.LID}">
                    <td class="liveticker-name">${l.name}</td>
                    <td class="liveticker-text">${l.text}</td>
                    <td class="liveticker-startzeit">${l.startzeit}</td>
                    <td class="liveticker-endzeit">${l.endzeit}</td>
                    <td><img src="${EDIT_IMG}" class="edit-icon" data-liveticker="${l.LID}" alt="Bearbeiten"></td>
                    <td><img src="${TRASH_IMG}" class="trash-icon" data-liveticker="${l.LID}" alt="Löschen"></td>
                  </tr>`).join('') }
              </tbody>
            </table>
          </div>

          <button type="button" onclick="addLiveticker()" class="btn btn-primary mt-1">
            Liveticker hinzufügen
          </button>
        `;


        livetickerContent.innerHTML = tableHtml;

        // Icon-Handler
        livetickerContent.querySelectorAll('.edit-icon').forEach(item => {
          item.addEventListener('click', handleLivetickerIconClick);
        });
        livetickerContent.querySelectorAll('.trash-icon').forEach(item => {
          item.addEventListener('click', handleLivetickerIconClick);
        });

        // Tabellen-Click (Zeilenauswahl)
        const tbody = document.getElementById('liveTickerTableBody');
        if (tbody) {
          tbody.addEventListener('click', handleLivetickerTableClickEvent); //, { once: true });
        }

        if (typeof selectedRow_liveticker !== 'undefined') {
          highlightSelectedLiveticker();
        }
      } else {
        console.error(response);
        alert('Fehler: ' + response.error);
      }
    },
    error: function (xhr, status, errorThrown) {
        if (xhr.status === 401 || xhr.status === 403) return; // wird bereits umgeleitet
        const msg = xhr.responseJSON?.error || errorThrown || 'Unbekannter Fehler';
        console.error('Fehler beim Laden der Liveticker:', { status: xhr.status, msg, xhr });
        alert('Fehler beim Laden der Liveticker: ' + msg);
    },
    // complete wird IMMER ausgeführt (Erfolg oder Fehler)
    complete: function() {
        toggleLoading(false);
    }
  });
}

function editLiveticker(selectedElement) {
  const row = selectedElement.closest('tr');
  const lid = row.getAttribute('data-lid');
  const text = row.getElementsByClassName('liveticker-text')[0].textContent;
  const name = row.getElementsByClassName('liveticker-name')[0].textContent;
  const startzeit = row.getElementsByClassName('liveticker-startzeit')[0].textContent;
  const endzeit = row.getElementsByClassName('liveticker-endzeit')[0].textContent;

  document.querySelector('#addLivetickerModal .modal-title').textContent = 'Liveticker bearbeiten';
  const modalEl = document.getElementById('addLivetickerModal');
  modalEl.setAttribute('edit-mode', 'true');
  modalEl.setAttribute('alter-name', name);
  modalEl.setAttribute('lid', lid);

  document.getElementById('livetickerText').value = text;
  document.getElementById('livetickerName').value = name;
  initDatepickers();
  fpStart.setDate(convertDateTimeFormat(startzeit));
  fpEnd.setDate(convertDateTimeFormat(endzeit));
  //document.getElementById('startDate').value = convertDateTimeFormat(startzeit);
  //document.getElementById('endDate').value = convertDateTimeFormat(endzeit);

  // Bootstrap 5 API statt jQuery
  showBsModal('addLivetickerModal');
}

function deleteLiveticker(selectedElement) {
  const lid = selectedElement.closest('tr').getAttribute('data-lid');
  const detailTableContainer = document.getElementById('liveticker_detailContainer');
  const detailTableBody = document.getElementById('liveticker_detailTableBody');
  if (detailTableContainer) detailTableContainer.style.display = 'block';

  $.ajax({
    url: '/api/admin/deleteLiveticker',
    type: 'POST',
    contentType: 'application/json',
    data: JSON.stringify({ LID: lid }),
    success: function (response, textStatus, xhr) {
      if (checkForLoginRedirect(response, xhr)) return;

      if (response.success) {
        getLiveticker();
        // statt unbekanntem detailTable einfach Container leeren/ausblenden
        if (detailTableBody) detailTableBody.innerHTML = '';
        if (detailTableContainer) detailTableContainer.style.display = 'none';
        showModal('Liveticker gelöscht', 1000);
      } else {
        getLiveticker();
        alert('Fehler: ' + response.error);
      }
    },
    error: function (xhr, status, error) {
      console.error('Fehler beim Löschen des Livetickers: ', error);
      alert('Fehler beim Löschen des Livetickers: ' + error);
      getLiveticker();
    }
  });
}

async function handleLivetickerIconClick(event) {
  const selectedElement = event.target;
  if (selectedElement.classList.contains('edit-icon')) {
    editLiveticker(selectedElement);
  } else if (selectedElement.classList.contains('trash-icon')) {
    const row = selectedElement.closest('tr');
    const livetickerName = row.querySelector('.liveticker-name').textContent;
    const message = 'Möchtest du wirklich den Liveticker ' + livetickerName + ' löschen?';
    const userConfirmed = await showSicherModal(message);
    if (userConfirmed) deleteLiveticker(selectedElement);
  }
}

function displayLivetickerDetails() {
  toggleLoading(true);
  const detailTableContainer = document.getElementById('liveticker_detailContainer');
  const detailTableBody = document.getElementById('liveticker_detailTableBody');
  const searchStation = document.getElementById('livetickerSearch');
  if (!detailTableContainer || !detailTableBody) return;

  detailTableContainer.style.display = 'block';
  if (searchStation) searchStation.value = '';

  $.ajax({
    url: '/api/admin/getStationsgruppenzuLiveTickerZuordnung/' + encodeURIComponent(selected_LID),
    type: 'GET',
    contentType: 'application/json',
    success: function (response, textStatus, xhr) {
      if (checkForLoginRedirect(response, xhr)) return;

      if (response.success) {
        detailTableBody.innerHTML = '';

        // VORSORTIERUNG (wie in profilgruppen.js) ---
        // Zuerst nach "Zugeordnet" (true zuerst), dann alphabetisch nach Name
        if (response.clientgruppen && response.clientgruppen.length > 0) {
            response.clientgruppen.sort((a, b) => {
                const aChecked = a.zugeordnet ? 1 : 0;
                const bChecked = b.zugeordnet ? 1 : 0;

                if (aChecked !== bChecked) {
                    return bChecked - aChecked; // 1 (checked) vor 0 (unchecked)
                }
                // Fallback: Alphabetisch
                return a.clientgruppenname.localeCompare(b.clientgruppenname);
            });
        }
        // -------------------------------------------------

        if (!response.clientgruppen || response.clientgruppen.length === 0) {
          detailTableBody.innerHTML = `
            <tr>
              <td>Keine Stationsgruppen vorhanden</td>
              <td>:(</td>
            </tr>`;
        } else {
          response.clientgruppen.forEach(function (cg) {
            const disabled = cg.freigegeben ? '' : 'disabled';
            const row = `
              <tr class="${cg.freigegeben ? '' : 'greyed-out'}">
                <td>${cg.clientgruppenname}</td>
                <td>
                  <input type="checkbox"
                         ${cg.zugeordnet ? 'checked' : ''}
                         ${disabled}
                         data-clientgruppe="${cg.CGID}"
                         data-clientgruppe_name="${cg.clientgruppenname}"
                         class="livetickerzuStation-checkbox">
                </td>
              </tr>`;
            detailTableBody.innerHTML += row;
          });
        }

        // Checkbox-Handler neu binden
        detailTableBody.querySelectorAll('.livetickerzuStation-checkbox').forEach(cb => {
          cb.addEventListener('change', handleLivetickerZuStationsCheckboxChange);
        });
      } else {
        showModal('Fehler: ' + response.error, 5000);
      }
    },
    error: function (xhr) {
      console.error('Fehler beim Holen der Stationsgruppenzuordnung des Livetickers: ', xhr);
      showModal('Fehler beim Holen der Stationsgruppenzuordnung des Livetickers: ' + (xhr.responseJSON?.error || 'Unbekannter Fehler'), 5000);
    },
    // complete wird IMMER ausgeführt (Erfolg oder Fehler)
    complete: function() {
        toggleLoading(false);
    }
  });

  // Suche: nur am konkreten Input hängen, nicht global am document
  if (searchStation && !searchStation.dataset.bound) {
    searchStation.addEventListener('input', e => {
      const searchValue = e.target.value.toLowerCase();
      const rows = detailTableBody.querySelectorAll('tr');
      rows.forEach(row => {
        const nameCell = row.querySelector('td:first-child');
        if (!nameCell) return;
        const text = nameCell.textContent.toLowerCase();
        row.style.display = text.includes(searchValue) ? '' : 'none';
      });
    });
    searchStation.dataset.bound = '1';
  }

  // SORTIER-LOGIK (wie in profilgruppen.js) ---
  const sortHeader = document.getElementById('livetickerSortZugeordnet');
  if (sortHeader && !sortHeader.dataset.bound) {
        // Startwert true, damit beim ersten Klick "Unchecked" nach oben sortiert wird (Ascending)
        // (da die Liste initial bereits "Checked First" ist)
        let zugeordnetSortAscending = true;

        sortHeader.addEventListener('click', (e) => {
            const rows = Array.from(detailTableBody.querySelectorAll('tr'));

            rows.sort((a, b) => {
                const aChecked = a.querySelector('input[type="checkbox"]')?.checked ? 1 : 0;
                const bChecked = b.querySelector('input[type="checkbox"]')?.checked ? 1 : 0;

                // Logik für Umschalten
                return zugeordnetSortAscending ? aChecked - bChecked : bChecked - aChecked;
            });

            // Neu anhängen
            rows.forEach(r => detailTableBody.appendChild(r));

            // Pfeil aktualisieren
            // Wenn wir gerade aufsteigend sortiert haben (Unchecked oben), zeigen wir Pfeil hoch
            sortHeader.innerHTML = `Zugeordnet ${zugeordnetSortAscending ? '&#x25B2;' : '&#x25BC;'}`;

            // Richtung umdrehen
            zugeordnetSortAscending = !zugeordnetSortAscending;
        });

        sortHeader.dataset.bound = '1';
    }
}

function handleLivetickerTableClickEvent(event) {
  // Wenn auf Edit/Trash geklickt wurde, hier nichts tun
  if (event.target.closest('.edit-icon, .trash-icon')) return;

  const row = event.target.closest('tr[data-lid]');
  if (!row) return;

  selectedRow_liveticker = row;
  selected_LID = row.dataset.lid;

  displayLivetickerDetails();
  highlightSelectedLiveticker();

}

function highlightSelectedLiveticker() {
  const alllivetickerRows = document.querySelectorAll('#liveTickerTableBody tr');
  alllivetickerRows.forEach(row => {
    row.classList.remove('selected-liveticker');
    if (row === selectedRow_liveticker) {
      row.classList.add('selected-liveticker');
    } else if (row.getAttribute('data-lid') === selected_LID) {
      row.classList.add('selected-liveticker');
    }
  });
}

function handleLivetickerZuStationsCheckboxChange(event) {
  toggleLoading(true);
  const CGID = this.getAttribute('data-clientgruppe');
  const clientgruppe_name = this.getAttribute('data-clientgruppe_name');
  const zugeordnet = this.checked;

  const data = { cgid: CGID, LID: selected_LID, zugeordnet: zugeordnet };

  $.ajax({
    url: '/api/admin/saveStationsgruppenzuLiveTickerZuordnung',
    type: 'POST',
    contentType: 'application/json',
    data: JSON.stringify(data),
    success: function (response, textStatus, xhr) {
      if (checkForLoginRedirect(response, xhr)) return;

      displayLivetickerDetails();
      if (response.success) {
        showModal(response.message, 3000);
      } else {
        showModal('Fehler: ' + response.error, 3000);
      }
    },
    error: function (xhr) {
      displayLivetickerDetails();
      console.error('Fehler beim Speichern des Livetickers: ', xhr);
      showModal('Fehler beim Speichern des Livetickers: ' + (xhr.responseJSON?.error || 'Unbekannter Fehler'), 5000);
    },
    complete: function() {
        toggleLoading(false);
    }
  });
}

function convertDateTimeFormat(dateTimeStr) {
  // Erwartet: "dd.mm.yyyy, hh:mm:ss"
  if (!dateTimeStr) return '';
  const parts = dateTimeStr.split(', ');
  if (parts.length < 2) return '';
  const date = parts[0].split('.');
  const time = parts[1].slice(0, 5); // "hh:mm"
  if (date.length !== 3) return '';
  return `${date[2]}-${date[1]}-${date[0]}T${time}`;
}

export function addLiveticker() {
  const modalEl = document.getElementById('addLivetickerModal');

  document.getElementById('livetickerName').value = '';
  document.getElementById('livetickerText').value = '';

  // --- Datum Logik Start ---
  const now = new Date();
  const year = now.getFullYear();
  // Monat ist 0-basiert, daher +1. padStart sorgt für führende Null (z.B. 05 statt 5)
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');

  const todayDate = `${year}-${month}-${day}`;

  // Setze Start auf heute 00:00 und Ende auf heute 23:59
  initDatepickers();
  fpStart.setDate(`${todayDate}T00:00`);
  fpEnd.setDate(`${todayDate}T23:59`);

  //document.getElementById('startDate').value = `${todayDate}T00:00`;
  //document.getElementById('endDate').value = `${todayDate}T23:59`;
  // --- Datum Logik Ende ---

  document.querySelector('#addLivetickerModal .modal-title').textContent = 'Neuen Liveticker hinzufügen';
  modalEl.setAttribute('edit-mode', 'false');
  modalEl.setAttribute('alter-name', '');
  modalEl.setAttribute('lid', '');

  showBsModal('addLivetickerModal');
}

export function saveNewLiveticker() {
  toggleLoading(true);
  const modalEl = document.getElementById('addLivetickerModal');
  const data = {
    name: document.getElementById('livetickerName').value,
    text: document.getElementById('livetickerText').value,
    zeit_ab: document.getElementById('startDate').value,
    zeit_bis: document.getElementById('endDate').value,
    edit_mode: modalEl.getAttribute('edit-mode') === "true",
    alter_name: modalEl.getAttribute('alter-name'),
    lid: modalEl.getAttribute('lid')
  };

  $.ajax({
    url: '/api/admin/addLiveticker',
    type: 'POST',
    contentType: 'application/json',
    data: JSON.stringify(data),
    success: function (response, textStatus, xhr) {
      if (checkForLoginRedirect(response, xhr)) return;

      getLiveticker();
      if (response.success) {
        hideBsModal('addLivetickerModal');
        showModal('Liveticker gespeichert.', 1500);
      } else {
        alert('Fehler: ' + response.error);
      }
    },
    error: function (xhr, status, error) {
      getLiveticker();
      console.error('Fehler beim Speichern des Livetickers: ', error);
      alert('Fehler beim Speichern des Livetickers: ' + error);
    },
    complete: function() {
        toggleLoading(false);
    }
  });
}
