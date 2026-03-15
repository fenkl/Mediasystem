import { showModal, checkForLoginRedirect, showSicherModal, SessionAbgelaufen, toggleLoading } from './common.js';

const trashImgUrl = '/img/trash.png';
const addImgUrl   = '/img/add.png';


// TODO: Fehlerbehandlung und Logging

// Laden von Systembenutzern
export function loadSystemUsers() {
    toggleLoading(true);
    $.ajax({
        url: "/api/admin/getSystemUsers", // Angepasste Route für Systembenutzer
        type: "GET",
        success: function(response) {
            if (response.success) {
                populateUserTable(response.users, "systemUserList");
            } else {
                showModal("Fehler beim Laden der Systembenutzer: " + response.error, 5000);
            }
        },
        error: function(xhr) {
            const errorMsg = xhr.responseJSON?.error || "Ein unbekannter Serverfehler ist aufgetreten";
            showModal("Fehler beim Laden der Systembenutzer: " + errorMsg, 5000);
            console.error("API Fehler:", errorMsg, xhr);
        },
        // complete wird IMMER ausgeführt (Erfolg oder Fehler)
        complete: function() {
            toggleLoading(false);
        }
    });
}

// Laden von Mitarbeitern
export function loadEmployees() {
    toggleLoading(true);
    $.ajax({
        url: "/api/admin/getEmployees", // Angepasste Route für Mitarbeiter
        type: "GET",
        success: function(response) {
            if (response.success) {
                populateUserTable(response.employees, "employeeList", true);
            } else {
                showModal("Fehler beim Laden der Mitarbeiter: " + response.error, 5000);
            }
        },
        error: function(xhr) {
            const errorMsg = xhr.responseJSON?.error || "Ein unbekannter Serverfehler ist aufgetreten";
            showModal("Fehler beim Laden der Mitarbeiter: " + errorMsg, 5000);
            console.error("Fehler: " + errorMsg);
        },
        // complete wird IMMER ausgeführt (Erfolg oder Fehler)
        complete: function() {
            toggleLoading(false);
        }
    });
}

export function clearSearch(inputId, reloadFunction) {
    document.getElementById(inputId).value = ''; // Suchfeld leeren
    reloadFunction(); // Daten neu laden
}

// Generische Funktion zum Füllen von Tabellen
function populateUserTable(users, tableId, isEmployee = false) {
    const userList = document.getElementById(tableId);
    userList.innerHTML = "";
    users.forEach(user => {
        let actionButton = isEmployee ?
            `<button onclick="addSystemUser(${user.MAID}, '${user.vorname}', '${user.nachname}')" class="btn btn-primary"><img src="${addImgUrl}" alt="Add" class="add-icon"></button>` :
            `<button onclick="deleteSystemUser(${user.MAID})" class="btn btn-danger"><img src="${trashImgUrl}" alt="Delete" class="trash-icon"></button>`;

        let roleSelect = isEmployee ? '' :
            `<td>
                <select onchange="changeUserRole(${user.MAID}, this.value)">
                    <option value="0" ${user.role === 'Standard' ? 'selected' : ''}>Standard</option>
                    <option value="1" ${user.role === 'Admin' ? 'selected' : ''}>Admin</option>
                </select>
            </td>`;

        const row = `<tr>
                        <td>${user.MAID}</td>
                        <td>${user.vorname}</td>
                        <td>${user.nachname}</td>
                        ${roleSelect}
                        <td>${actionButton}</td>
                     </tr>`;
        userList.innerHTML += row;
    });
}


export function changeUserRole(maid, role) {
    toggleLoading(true);
    $.ajax({
        url: "/api/admin/changeUserRole",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({ MAID: maid, admin: role }),
        success: function(response) {
            if (response.success) {
                showModal("Rollenänderung erfolgreich.", 1000);
            } else {
                showModal("Fehler bei der Rollenänderung: " + response.error, 5000);
            }
        },
        error: function(xhr) {
            loadSystemUsers();
            console.error(xhr);
            //let errorMsg = "Server-Fehler: ";
            const errorMsg = xhr.responseJSON?.error || "Ein unbekannter Serverfehler ist aufgetreten";
            showModal("Fehler bei Rollenänderung: " + errorMsg, 5000);
            console.error("API Fehler:", errorMsg, xhr);
            showModal(errorMsg, 5000);
        },
        complete: function() {
            toggleLoading(false);
        }
    });
}


export function addSystemUser(maid, vorname, nachname) {
    // Setze den Namen und MAID im Modal
    document.getElementById('modalUserName').textContent = `${vorname} ${nachname}`;
    document.getElementById('modalUserMAID').textContent = `${maid}`;

    // Zeige das Modal
    $('#adminConfirmModal').modal('show');

    // Bestätigen mit "Ja" für Admin-Rechte
    $('#confirmAdminButton').off('click').on('click', function() {
        $('#adminConfirmModal').modal('hide');
        processAddSystemUser(maid, true);  // Verarbeite das Hinzufügen mit Admin-Rechten
    });

    // Verhalten für "Nein"
    $('#noAdmin').off('click').on('click', function() {
        $('#adminConfirmModal').modal('hide');
        processAddSystemUser(maid, false);  // Verarbeite das Hinzufügen ohne Admin-Rechte
    });

    // Verhalten für "Abbrechen"
    $('#cancelButton, .close').off('click').on('click', function() {
        $('#adminConfirmModal').modal('hide');
        showModal("Aktion abgebrochen.", 1000);
    });

    // Verhalten für das Schließen des Modals ohne Aktion
    $('#adminConfirmModal').on('hidden.bs.modal', function (e) {
        if (!$(e.target).hasClass('modal')) {
            $('#adminConfirmModal').modal('hide');
            showModal("Aktion abgebrochen.", 1000);
        }
    });
}

function processAddSystemUser(maid, isAdmin) {
    toggleLoading(true);
    $.ajax({
        url: "/api/admin/addSystemUser",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({ MAID: maid, admin: isAdmin ? 1 : 0 }),
        success: function(response) {
            if (response.success) {
                showModal(`Benutzer ${isAdmin ? 'mit' : 'ohne'} Admin-Rechte erfolgreich hinzugefügt.`, 2000);
                loadSystemUsers();
            } else {
                showModal("Fehler beim Hinzufügen des Benutzers: " + response.error, 5000);
            }
        },
        error: function(xhr) {
            const errorMsg = xhr.responseJSON?.error || "Ein unbekannter Serverfehler ist aufgetreten";
            showModal("Fehler beim Hinzufügen des Benutzers: " + errorMsg, 5000);
            console.error("API Fehler:", errorMsg, xhr);
        },
        complete: function() {
            toggleLoading(false);
        }
    });
}

export async function deleteSystemUser(maid) {
    var message = "Möchtest du wirklich den Benutzer mit der MAID " + maid + " löschen?";
        const userConfirmed = await showSicherModal(message);
        if (!userConfirmed) {
            return;
        }
    //if (!confirm(`Bist du sicher, dass du den Benutzer mit der MAID ${maid} löschen möchtest?`)) {
      //  return;
    //}
    toggleLoading(true);
    $.ajax({
        url: `/api/admin/deleteSystemUser/${maid}`,
        type: "DELETE",
        success: function(response) {
            if (response.success) {
                showModal("Benutzer mit MAID " + maid + " gelöscht.", 1000);
                loadSystemUsers();  // Aktualisieren der Benutzerliste
            } else {
                showModal("Fehler beim Löschen des Benutzers: " + response.error, 5000);
            }
        },
        error: function(xhr) {
            const errorMsg = xhr.responseJSON?.error || "Ein unbekannter Serverfehler ist aufgetreten";
            showModal("Fehler beim Löschen des Benutzers: " + errorMsg, 5000);
            console.error("API Fehler:", errorMsg, xhr);
        },
        complete: function() {
            toggleLoading(false);
        }
    });
}

export function searchSystemUsers() {
    const query = document.getElementById("searchSystemUserInput").value;
    $.ajax({
        url: "/api/admin/searchSystemUsers",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({ query: query }),
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) return;
            if (response.success) {
                populateUserTable(response.users, "systemUserList");
            } else {
                showModal("Fehler bei der Suche: " + response.error, 5000);
            }
        },
        error: function(xhr) {
            const errorMsg = xhr.responseJSON?.error || "Ein unbekannter Serverfehler ist aufgetreten";
            showModal("Fehler bei der Suche: " + errorMsg, 5000);
            console.error("API Fehler:", errorMsg, xhr);
        }
    });
}

export function searchEmployees() {
    const query = document.getElementById("searchEmployeeInput").value;
    $.ajax({
        url: "/api/admin/searchEmployees",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({ query: query }),
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) return;
            if (response.success) {
                populateUserTable(response.employees, "employeeList", true);
            } else {
                showModal("Fehler bei der Suche: " + response.error, 5000);
            }
        },
        error: function(xhr) {
            const errorMsg = xhr.responseJSON?.error || "Ein unbekannter Serverfehler ist aufgetreten";
            showModal("Fehler bei der Suche: " + errorMsg, 5000);
            console.error("API Fehler:", errorMsg, xhr);
        }
    });
}

