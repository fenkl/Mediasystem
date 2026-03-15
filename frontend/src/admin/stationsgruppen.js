import { showModal, checkForLoginRedirect, toggleLoading, showSicherModal, showZuordnungProfilgruppeModal, SessionAbgelaufen } from './common.js';
import { ICONS } from '../lib/assets.js';

/*
Stationsgruppen pflegen START
*/

export var selectedStationName;
export var selectedStationsgruppenName;

// Funktion, um Sticky-Headers zu erstellen
export function makeTableHeadersSticky() {
    const tables = document.querySelectorAll('.stations-table');
    tables.forEach(table => {
        const thead = table.querySelector('thead');
        if (thead) {
            thead.style.position = 'sticky';
            thead.style.top = '0';
            thead.style.zIndex = '1';
            thead.style.backgroundColor = '#FFF'; // Hintergrundfarbe für bessere Lesbarkeit
        }
    });
}

export function loadStationsgruppen(withSpinner = true) {
    if (withSpinner) toggleLoading(true);
    const eyeImgUrl = ICONS.eye; // Holt die URL des Augen-Bildes
    $.ajax({
        url: "/api/admin/getStationsgruppen",
        type: "GET",
        success: function(data, textStatus, xhr) {
            if (checkForLoginRedirect(data, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            const tableBody = document.querySelector(".stationsgruppentable tbody");
            var h2_stationsgruppen = document.getElementById("h2_stationsgruppen");
            var h2_stationen = document.getElementById("h2_stationen");
            //var speichernButton = document.getElementById("saveZuordnungStationsgruppen");
            var editGruppenrechteButton = document.getElementById("editGruppenrechteButton_stationsgruppen");
            var btnaddStationsgruppe = document.getElementById("btnaddStationsgruppe");
            var btnDelStationsgruppe = document.getElementById("btnDelStationsgruppe");
            tableBody.innerHTML = ""; // zuerst den Inhalt leeren
            if (data.success === false) {
                //speichernButton.style.visibility = "hidden";
                editGruppenrechteButton.style.visibility = "hidden";
                h2_stationsgruppen.innerHTML = data.error;
                h2_stationen.innerHTML = "";
                btnaddStationsgruppe.style.visibility = "hidden";
                return;
            }
            h2_stationsgruppen.innerHTML = "Stationsgruppen";
            h2_stationen.innerHTML = "Stationen";
            editGruppenrechteButton.style.visibility = "visibible";
            btnaddStationsgruppe.style.visibility = "visible";
            btnDelStationsgruppe.style.visibility = "visible";
            //speichernButton.style.visibility = "visiblefload";
            if (data.booAdmin) {
                //btnaddStationsgruppe.style.visibility = "visible";
                //btnDelStationsgruppe.style.visibility = "visible";
                //btnaddStationsgruppe.removeAttribute("disabled");
                //btnDelStationsgruppe.removeAttribute("disabled");
            } else {
                //btnaddStationsgruppe.style.visibility = "hidden";
                //btnDelStationsgruppe.style.visibility = "hidden";
                //btnaddStationsgruppe.setAttribute("disabled", "");
                //btnDelStationsgruppe.setAttribute("disabled", "");
            }
            data.message.forEach(gruppe => {
                //const row = `<tr>
                //                <td class="col-md-11">${gruppe.tagname}</td>
                //                <td class="col-md-1">
                //                    <img src="${eyeImgUrl}" class="eye-icon" data-stationsgruppen-name="${gruppe.tagname}">
                //                </td>
                //             </tr>`;
                const row = `<tr>
                                <td>
                                    <div class="col-md-11 stationsgruppenzelle">${gruppe.tagname}</div>
                                    <div class="col-md-1">
                                        <img src="${eyeImgUrl}" class="eye-icon" data-stationsgruppen-name="${gruppe.tagname}" >
                                    </div>
                                </td>
                             </tr>`;
                tableBody.innerHTML += row;
            });
            document.querySelectorAll(".stationsgruppentable .eye-icon").forEach(item => {
                item.removeEventListener("click", handleEyeIconClick);
                item.addEventListener("click", handleEyeIconClick);
            });

            document.querySelectorAll(".stationsgruppenzelle").forEach(item => {
                item.removeEventListener("click", handleStationsgruppenTableClickEvent);
                item.addEventListener("click", handleStationsgruppenTableClickEvent);
            });

            if (typeof selectedStationsgruppenName !== "undefined") {
                highlightSelectedStationsgruppe();
            }
            updateZuordnungsmodusHint();
        },
        error: function(xhr, status, error) {
            showModal(xhr.responseJSON ? "Fehler: " + xhr.responseJSON.error : "Es ist ein Fehler aufgetreten" + error, 6000)
            console.error("Fehler beim Laden der Stationsgruppen: ", error, xhr.responseJSON.error);
            alert("Fehler beim Laden der Stationsgruppen: " + xhr.responseJSON.error);
        },
        // complete wird IMMER ausgeführt (Erfolg oder Fehler)
        complete: function() {
            if (withSpinner) toggleLoading(false);
        }
    });
}

export function loadStations(withSpinner = true) {
    if (withSpinner) toggleLoading(true);
    const stationsgruppenContent = document.getElementById("stationsgruppenLink-content");
    var btnaddStation = document.getElementById("btnaddStation");
    var btnDelStation = document.getElementById("btnDelStation");
    const stationsListDiv = document.getElementById("stations-list");
    stationsListDiv.innerHTML = '<table class="table"><tbody></tbody></table>';
    const tableBody = stationsListDiv.querySelector("tbody");
    const eyeImgUrl = ICONS.eye; // Holt die URL des Augen-Bildes

    // Alle Stationen laden und zugeordnete Stationen markieren
    $.ajax({
        url: "/api/admin/getStations",
        type: "GET",
        success: function(stationsData, textStatus, xhr) {
            if (checkForLoginRedirect(stationsData, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (stationsData.success === false) {
                tableBody.innerHTML = stationsData.error;
                return;
            }
            btnaddStation.style.visibility = "visible";

            stationsData.message.forEach(station => {
                const row = `<tr>
                                <td>
                                    <div class="stationsgruppenZuStationenTable">
                                        <div class="col-md-1">
                                            <p> </p>
                                        </div>
                                        <div class="col-md-10 stationszelle" data-station-name="${station.name}" data-station-ip="${station.ip || ''}">
                                            ${station.name}
                                        </div>
                                        <div class="col-md-1">
                                            <img src="${eyeImgUrl}" class="eye-icon" data-station-name="${station.name}">
                                        </div>
                                    </div>
                                </td>
                             </tr>`;
                tableBody.innerHTML += row;
            });
            stationsgruppenContent.querySelectorAll(".eye-icon").forEach(item => {
                item.removeEventListener("click", handleEyeIconClick);
                item.addEventListener("click", handleEyeIconClick);
            });

            const checkboxes = document.querySelectorAll(".checkBoxstationsgruppenZuStationenTable");
            checkboxes.forEach(checkbox => {
                checkbox.removeEventListener('change', handleStationsgruppenZuStationenCheckboxChange);
            });
            checkboxes.forEach(checkbox => {
                checkbox.addEventListener('change', handleStationsgruppenZuStationenCheckboxChange);
            });

            stationsListDiv.querySelectorAll(".stationszelle").forEach(item => {
                item.addEventListener("click", handleStationsTableClickEvent);
            });

            if (typeof selectedStationName !== "undefined") {
                highlightSelectedStation();
            }

            // Trigger search filter if text exists
            const searchInput = document.getElementById("stationsSearch");
            if (searchInput && searchInput.value) {
                searchInput.dispatchEvent(new Event('input', { bubbles: true }));
            }

            updateZuordnungsmodusHint();

        },
        error: function(xhr, status, error) {
            console.error("Fehler beim Laden der Stationen:", xhr.responseJSON);
            showModal("Fehler beim Abrufen der Stationen" + xhr.responseJSON.error);
        },
        // complete wird IMMER ausgeführt (Erfolg oder Fehler)
        complete: function() {
            if (withSpinner) toggleLoading(false);
        }

    });
}

function highlightSelectedStation() {
    const rows = document.querySelectorAll('#stations-list table tbody tr');
    rows.forEach(row => {
        const nameDiv = row.querySelector('.stationszelle') || row.querySelector('.col-md-10');
        const name = nameDiv ? nameDiv.textContent.trim() : row.textContent.trim();
        if (name === selectedStationName) row.classList.add('selected-station');
        else row.classList.remove('selected-station');
    });
}

function highlightSelectedStationsgruppe() {
    const stationsgruppenRows = document.querySelectorAll(".stationsgruppentable tbody tr");
    stationsgruppenRows.forEach(row => {
        if (row.textContent.trim() === selectedStationsgruppenName) {
            row.classList.add("selected-stationgruppe");
        } else {
            row.classList.remove("selected-stationgruppe");
        }
    });
}


export function getStationsgruppenzuClientsZuordnung() {
    const stationsgruppenContent = document.getElementById("stationsgruppenLink-content");
    const eyeImgUrl = ICONS.eye;

    // UI Reset
    const stationsListDiv = document.getElementById("stations-list");
    stationsListDiv.innerHTML = '<table class="table"><tbody></tbody></table>';
    const tableBody = stationsListDiv.querySelector("tbody");

    // 1. Loading Spinner AN
    toggleLoading(true);
    const requestZuordnung = $.ajax({
        url: "/api/admin/getStationsgruppenzuClientsZuordnung/" + encodeURIComponent(selectedStationsgruppenName),
        type: "GET"
    });

    const requestStations = $.ajax({
        url: "/api/admin/getStations",
        type: "GET"
    });

    Promise.all([requestZuordnung, requestStations])
        .then(([zuordnungData, stationsData]) => {

            // 2. Login Check (nur Content-Prüfung, da Status 200 hier ankommt)
            // Wir übergeben 'null' als xhr, da Promise.all uns hier das XHR-Objekt verschluckt.
            // Das ist okay, weil echte 401/403 Fehler im .catch landen.
            if (checkForLoginRedirect(zuordnungData, null) || checkForLoginRedirect(stationsData, null)) {
                return;
            }

            // API Logik-Fehler prüfen (success: false)
            if (zuordnungData.success === false) {
                tableBody.innerHTML = `<tr><td>${zuordnungData.error}</td></tr>`;
                return;
            }
            if (stationsData.success === false) {
                tableBody.innerHTML = `<tr><td>${stationsData.error}</td></tr>`;
                return;
            }

            // Daten verarbeiten (Mapping & Sorting)
            let processedStations = stationsData.message.map(station => {
                return {
                    ...station,
                    isChecked: zuordnungData.message.includes(station.name)
                };
            });

            // Sortieren: Checked zuerst, dann Name
            processedStations.sort((a, b) => {
                if (a.isChecked !== b.isChecked) {
                    return a.isChecked ? -1 : 1;
                }
                return a.name.localeCompare(b.name);
            });

            // HTML generieren
            let htmlRows = "";
            processedStations.forEach(station => {
                const isChecked = station.isChecked;
                htmlRows += `<tr>
                                <td>
                                    <div class="stationsgruppenZuStationenTable">
                                        <div class="col-md-1">
                                            <input type="checkbox" ${isChecked ? "checked" : ""} class="checkBoxstationsgruppenZuStationenTable" data-station-name="${station.name}"/>
                                        </div>
                                        <div class="col-md-10 stationszelle" data-station-name="${station.name}" data-station-ip="${station.ip || ''}">
                                            ${station.name}
                                        </div>
                                        <div class="col-md-1">
                                            <img src="${eyeImgUrl}" class="eye-icon" data-station-name="${station.name}">
                                        </div>
                                    </div>
                                </td>
                             </tr>`;
            });
            tableBody.innerHTML = htmlRows;

            // Event Listener neu setzen
            stationsgruppenContent.querySelectorAll(".eye-icon").forEach(item => {
                // removeEventListener ist hier wichtig, falls Elemente mehrfach geladen werden,
                // aber da wir tableBody.innerHTML überschreiben, werden die alten Elemente eh zerstört.
                // Es schadet aber nicht.
                item.addEventListener("click", handleEyeIconClick);
            });

            const checkboxes = document.querySelectorAll(".checkBoxstationsgruppenZuStationenTable");
            checkboxes.forEach(checkbox => {
                checkbox.addEventListener('change', handleStationsgruppenZuStationenCheckboxChange);
            });

            stationsListDiv.querySelectorAll(".stationszelle").forEach(item => {
                item.removeEventListener("click", handleStationsTableClickEvent);
                item.addEventListener("click", handleStationsTableClickEvent);
            })

            // Filter anwenden, falls Text im Suchfeld steht
            const searchInput = document.getElementById("stationsSearch");
            if (searchInput && searchInput.value) {
                searchInput.dispatchEvent(new Event('input', { bubbles: true }));
            }



        })
        .catch((jqXHR) => {
            // 6. Fehlerbehandlung
            // Wenn jQuery einen Fehler wirft (401, 403, 500), landet das hier.
            // jqXHR ist das Fehlerobjekt -> Wir übergeben es an deine Funktion.
            if (checkForLoginRedirect(null, jqXHR)) {
                return;
            }

            console.error("Fehler bei paralleler Anfrage:", jqXHR);
            const errorMsg = jqXHR.responseJSON ? jqXHR.responseJSON.error : (jqXHR.statusText || "Verbindungsfehler");

            // Nutze deine showModal aus common.js
            showModal("Fehler beim Laden der Daten: " + errorMsg, 6000);
            tableBody.innerHTML = `<tr><td>Fehler beim Laden: ${errorMsg}</td></tr>`;
        })
        .finally(() => {
            // 7. Loading Spinner AUS (passiert immer, egal ob Erfolg oder Fehler)
            toggleLoading(false);
        });
}

export function getStationzuStationsgruppenZuordnung() {
    const stationsgruppenContent = document.getElementById("stationsgruppenLink-content");
    const tableBody = document.querySelector(".stationsgruppentable tbody");
    const eyeImgUrl = ICONS.eye;

    tableBody.innerHTML = `<tr><td>lade...</td></tr>`;
    toggleLoading(true);

    const requestZuordnung = $.ajax({
        url: "/api/admin/getStationzuStationsgruppenZuordnung/" + encodeURIComponent(selectedStationName),
        type: "GET"
    });

    const requestGruppen = $.ajax({
        url: "/api/admin/getStationsgruppen",
        type: "GET"
    });

    Promise.all([requestZuordnung, requestGruppen])
        .then(([zuordnungData, gruppenData]) => {

            if (checkForLoginRedirect(zuordnungData, null) || checkForLoginRedirect(gruppenData, null)) return;

            if (zuordnungData.success === false) {
                tableBody.innerHTML = `<tr><td>${zuordnungData.error}</td></tr>`;
                return;
            }
            if (gruppenData.success === false) {
                tableBody.innerHTML = `<tr><td>${gruppenData.error}</td></tr>`;
                return;
            }

            let processed = gruppenData.message.map(g => ({
                ...g,
                isChecked: zuordnungData.message.includes(g.tagname)
            }));

            processed.sort((a, b) => {
                if (a.isChecked !== b.isChecked) return a.isChecked ? -1 : 1;
                return a.tagname.localeCompare(b.tagname);
            });

            let html = "";
            processed.forEach(g => {
                html += `<tr>
                    <td>
                        <div class="stationsgruppenZuStationenTable">
                            <div class="col-md-1">
                                <input type="checkbox" ${g.isChecked ? "checked" : ""}
                                    class="checkBoxstationZuStationsgruppenTable"
                                    data-stationsgruppen-name="${g.tagname}"/>
                            </div>
                            <div class="col-md-10 stationsgruppenzelle">${g.tagname}</div>
                            <div class="col-md-1">
                                <img src="${eyeImgUrl}" class="eye-icon" data-stationsgruppen-name="${g.tagname}">
                            </div>
                        </div>
                    </td>
                </tr>`;
            });

            tableBody.innerHTML = html;

            // eye-icon (wie gehabt)
            stationsgruppenContent.querySelectorAll(".eye-icon").forEach(item => {
                item.addEventListener("click", handleEyeIconClick);
            });

            // Klick auf Gruppenname soll wieder "Gruppen -> Stationen" erlauben
            document.querySelectorAll(".stationsgruppenzelle").forEach(item => {
                item.addEventListener("click", handleStationsgruppenTableClickEvent);
            });

            // Checkbox speichern
            document.querySelectorAll(".checkBoxstationZuStationsgruppenTable").forEach(cb => {
                cb.addEventListener("change", handleStationZuStationsgruppenCheckboxChange);
            });

            // Suchfilter anwenden, falls was im Feld steht
            const searchInput = document.getElementById("stationsgruppenMainSearch");
            if (searchInput && searchInput.value) {
                searchInput.dispatchEvent(new Event('input', { bubbles: true }));
            }
        })
        .catch((jqXHR) => {
            if (checkForLoginRedirect(null, jqXHR)) return;
            const msg = jqXHR.responseJSON ? jqXHR.responseJSON.error : (jqXHR.statusText || "Verbindungsfehler");
            showModal("Fehler beim Laden der Daten: " + msg, 6000);
            tableBody.innerHTML = `<tr><td>Fehler beim Laden: ${msg}</td></tr>`;
        })
        .finally(() => toggleLoading(false));
}




export function addStationsgruppe() {
    const modal = document.getElementById("addStationsgruppeModal");
    // Das Modal öffnen
    $(modal).modal('show');
}

export function saveNewStationsgruppe() {
    toggleLoading(true);
    const modal = document.getElementById("addStationsgruppeModal");
    const neuestationsgruppe = modal.querySelector("#stationsgruppenname").value;
    if (neuestationsgruppe.length < 4) {
        var eingabefeld = document.getElementById("stationsgruppenname");
        eingabefeld.style.backgroundColor = "red";
        eingabefeld.value = "";
        // Verstecke das modale Popup nach 1 Sekunden
        setTimeout(() => {
            eingabefeld.style.backgroundColor = "white";
        }, 1000);
        return;
    }
    $.ajax({
        url: "/api/admin/addStationsgruppe",
        data: JSON.stringify({ stationsgruppe: neuestationsgruppe }),
        contentType: "application/json;charset=UTF-8",
        type: "POST",
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (response.success === false) {
                alert("Fehler beim Hinzufügen der Stationsgruppe: " + response.error);
                return;
            }
            loadStationsgruppen();
            // Zeige das modale Popup
            showModal(response.message, 1500);
        },
        error: function(error) {
            showModal(error.responseJSON ? "Fehler: " + error.responseJSON.error : "Ein unbekannter Fehler ist aufgetreten", 6000);
            console.error(error, error.responseJSON.error);
        },
        complete: function() {
            toggleLoading(false);
        }
    });
    var eingabefeld = document.getElementById("stationsgruppenname");
    eingabefeld.value = "";
    $(modal).modal('hide');
}


export async function delStationsgruppe() {
    var stationsgruppe;

    stationsgruppe = selectedStationsgruppenName;

    if (typeof stationsgruppe === "undefined") {
        showModal("Keine Stationsgruppe ausgewählt", 1500);
        return;
    }
    var message = "Möchtest du wirklich die Stationsgruppe \"" + stationsgruppe + "\" löschen?";
        const userConfirmed = await showSicherModal(message);
        if (!userConfirmed) {
            return;
        }
    $.ajax({
        url: "/api/admin/deleteStationsgruppe",
        data: JSON.stringify({ stationsgruppe: stationsgruppe }),
        contentType: "application/json;charset=UTF-8",
        type: "DELETE",
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (response.success === false) {
                alert("Fehler beim Löschen der Stationsgruppe: " + response.error);
                return;
            }
            // Zeige das modale Popup
            showModal(response["message"], 2000);
            loadStationsgruppen();
            selectedStationsgruppenName = undefined;
            updateZuordnungsmodusHint();
        },
        error: function(error) {
            showModal(error.responseJSON ? "Fehler: " + error.responseJSON.error : "Ein unbekannter Fehler ist aufgetreten", 6000);
            console.error(error, error.responseJSON.error);
        }

    });
}

export function addStation() {
    const modal = document.getElementById("addStationModal");
    // Das Modal öffnen
    $(modal).modal('show');
}

export function saveNewStation() {
    const modal = document.getElementById("addStationModal");
    const neuestation = modal.querySelector("#stationsname").value.trim();
    const ip = modal.querySelector("#stationsip").value.trim();
    let bemerkung = modal.querySelector("#stations_bemerkung").value.trim();

    // Falls keine Bemerkung angegeben wurde, setze sie auf einen leeren String
    if (!bemerkung) {
        bemerkung = "";
    }

    if (neuestation.length < 4) {
        var eingabefeld = document.getElementById("stationsname");
        eingabefeld.style.backgroundColor = "red";
        eingabefeld.value = "";
        // Verstecke das modale Popup nach 1 Sekunden
        setTimeout(() => {
            eingabefeld.style.backgroundColor = "white";
        }, 1000);
        return;
    }
    $.ajax({
        url: "/api/admin/addStation",
        data: JSON.stringify({
            neuestation: neuestation,
            ip: ip,
            bemerkung: bemerkung
        }),
        contentType: "application/json;charset=UTF-8",
        type: "POST",
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (response.success === false) {
                alert("Fehler beim Hinzufügen der Station: " + response.error);
                return;
            }
            loadStations();
            // Zeige das modale Popup
            showModal(response.message, 1500);
        },
        error: function(error) {
            showModal(error.responseJSON ? "Fehler: " + error.responseJSON.error : "Ein unbekannter Fehler ist aufgetreten", 6000);
            console.error(error, error.responseJSON.error);
            return;
        }
    });
    var eingabefeld = document.getElementById("stationsname");
    eingabefeld.value = "";
    var eingabefeld = document.getElementById("stationsip");
    eingabefeld.value = "";
    var eingabefeld = document.getElementById("stations_bemerkung");
    eingabefeld.value = "";
    $(modal).modal('hide');

}


export async function delStation(stationName) {
    const zuordnungsModal = document.getElementById("modal-zuordnung-profilgruppe");
    if (!stationName) {
        showModal("Keine Station ausgewählt", 1500);
        return;
    }
    $(zuordnungsModal).modal('hide');
    var message = "Möchtest du wirklich die Station \"" + stationName + "\" löschen?";
        const userConfirmed = await showSicherModal(message);
        if (!userConfirmed) {
            $(zuordnungsModal).modal('show');
            return;
        }
    $.ajax({
        url: "/api/admin/deleteStation",
        data: JSON.stringify({ station: stationName }),
        contentType: "application/json;charset=UTF-8",
        type: "DELETE",
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (response.success === false) {
                alert("Fehler beim Löschen der Station: " + response.error);
                return;
            }
            selectedStationName = undefined;
            updateZuordnungsmodusHint();
            // Zeige das modale Popup
            showModal(response["message"], 2000);
            loadStations();
        },
        error: function(error) {
            showModal(error.responseJSON ? "Fehler: " + error.responseJSON.error : "Ein unbekannter Fehler ist aufgetreten", 6000);
            console.error(error, error.responseJSON.error);
        }

    });
}


function handleStationsgruppenZuStationenCheckboxChange(event) {
    toggleLoading(true);
    const selectedStationsgruppeRow = document.querySelector(".stationsgruppentable tbody tr.selected-stationgruppe");
    if (!selectedStationsgruppeRow) {
        alert("Bitte wähle eine Stationsgruppe aus.");
        return;
    }
    const stationsgruppenName = selectedStationsgruppeRow.textContent.trim();

    // Referenz auf die Checkbox für den Zugriff im Fehlerfall
    var checkboxRef = this;

    var stationName = this.getAttribute("data-station-name");
    var zugeordnet = this.checked;
    // Senden der Daten an den Server
    $.ajax({
        url: "/api/admin/saveStationszuStationsgruppenZuordnung",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({
            stationsgruppenName: stationsgruppenName,
            zugeordneteStationen: stationName,
            zugeordnet: zugeordnet
        }),
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) {
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (response.success === false) {
                // Checkbox im Fehlerfall zurücksetzen
                checkboxRef.checked = !zugeordnet;

                alert(response.error);
                return;
            }
            showModal(response.message, 1000);
        },
        error: function(xhr, status, error) {
            showModal(xhr.responseJSON ? "Fehler: " + xhr.responseJSON.error : "Es ist ein Fehler aufgetreten" + error, 6000)
            console.error("Fehler beim Speichern der Zuordnung:", error, xhr.responseJSON.error);
            alert("Fehler beim Speichern der Zuordnung: " + xhr.responseJSON.error + " Bitte versuche es später erneut.");
            // Checkbox im Fehlerfall zurücksetzen
            checkboxRef.checked = !zugeordnet;
        },
        complete: function() {
            toggleLoading(false);
        }
    });
}


function handleStationZuStationsgruppenCheckboxChange() {
    toggleLoading(true);
    if (!selectedStationName) {
        alert("Bitte wähle eine Station aus.");
        this.checked = !this.checked;
        return;
    }

    const checkboxRef = this;
    const stationsgruppenName = this.getAttribute("data-stationsgruppen-name");
    const zugeordnet = this.checked;

    $.ajax({
        url: "/api/admin/saveStationszuStationsgruppenZuordnung",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({
            stationsgruppenName: stationsgruppenName,
            zugeordneteStationen: selectedStationName,
            zugeordnet: zugeordnet
        }),
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) return;

            if (response.success === false) {
                checkboxRef.checked = !zugeordnet;
                alert(response.error);
                return;
            }
            showModal(response.message, 1000);
        },
        error: function(xhr, status, error) {
            showModal(xhr.responseJSON ? "Fehler: " + xhr.responseJSON.error : "Es ist ein Fehler aufgetreten" + error, 6000);
            checkboxRef.checked = !zugeordnet;
        },
        complete: function() {
            toggleLoading(false);
        }
    });
}




/* Stationsgruppen EventListener */


function handleStationsTableClickEvent(e) {
    const stationName = e.currentTarget.getAttribute("data-station-name") || e.currentTarget.textContent.trim();
    selectedStationName = stationName;

    // Wir wechseln in "Station -> Gruppen" Modus:
    selectedStationsgruppenName = undefined;

    updateZuordnungsmodusHint();

    // Stationenliste wieder "normal" (ohne Checkboxen) laden – ohne Spinner-Konflikt
    loadStations(false);

    // Links: Stationsgruppen als Checkboxen für diese Station laden
    getStationzuStationsgruppenZuordnung();
}

function handleStationsgruppenTableClickEvent(event) {
    if (event.target && (event.target.nodeName == "DIV" || event.target.nodeName == "TD")) {
        selectedStationsgruppenName = event.target.textContent.trim();
        selectedStationName = undefined;
        updateZuordnungsmodusHint();
        // baut links neu + highlight passiert im success()
        loadStationsgruppen(false);
        // Rechte Tabelle: Stationen mit Checkboxen für die gewählte Gruppe
        getStationsgruppenzuClientsZuordnung();
         // Hervorheben des ausgewählten Elements
        //highlightSelectedStationsgruppe(); passiert in loadStationsgruppen
    }
}


function updateZuordnungsmodusHint() {
    const textEl = document.getElementById("zuordnungsmodusText");
    const badgeEl = document.getElementById("zuordnungsmodusBadge");
    if (!textEl || !badgeEl) return;

    if (selectedStationsgruppenName) {
        badgeEl.className = "badge bg-primary";
        textEl.textContent = `Stationsgruppe „${selectedStationsgruppenName}“ → Stationen`;
        return;
    }

    if (selectedStationName) {
        badgeEl.className = "badge bg-info";
        textEl.textContent = `Station „${selectedStationName}“ → Stationsgruppen`;
        return;
    }

    badgeEl.className = "badge bg-secondary";
    textEl.textContent = "Keine Auswahl";
}


function handleEyeIconClick() {
    var stationName = this.getAttribute("data-station-name");
    var stationsgruppenName = this.getAttribute("data-stationsgruppen-name");

    if (!stationName && !stationsgruppenName) {
        alert("Bitte wähle eine Station oder eine Stationsgruppe aus.");
        return;
    }
    if (stationName) {
        $.ajax({
            url: "/api/admin/getStationenzuProfilgruppen/" + encodeURIComponent(stationName),
            type: "GET",
            success: function(data, textStatus, xhr) {
                if (checkForLoginRedirect(data, xhr)) {
                    //alert("erneuter login erforderlich");
                    return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
                }

                if (data.success === false) {
                    showModal("Fehler beim Abrufen der Stationendetails: " + data.error, 5000);
                    return;
                }
                var title = "Profile für die Station \"" + stationName + " (" + data.client_ip + ")\"";
                console
                if (data.admin == true) {
                    showZuordnungProfilgruppeModal(title, data.message, true, stationName);
                } else {
                    showZuordnungProfilgruppeModal(title, data.message);
                }


            },
            error: function(xhr, status, error) {
                console.error("Fehler beim Abrufen der Stationendetails: ", error, xhr.responseJSON.error);
                alert("Fehler beim Abrufen der Stationendetails: " + xhr.responseJSON.error);
            }
        });
    } else if (stationsgruppenName){
        $.ajax({
            url: "/api/admin/getStationsgruppenzuProfilgruppen/" + encodeURIComponent(stationsgruppenName),
            type: "GET",
            success: function(data, textStatus, xhr) {
                if (checkForLoginRedirect(data, xhr)) {
                    //alert("erneuter login erforderlich");
                    return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
                }

                if (data.success === false) {
                    showModal("Fehler beim Abrufen der Stationsgruppendetails: " + data.error, 5000);
                    return;
                }
                var title = "Profilgruppen für die Stationsgruppe \"" + stationsgruppenName + "\"";
                showZuordnungProfilgruppeModal(title, data.message);

            },
            error: function(xhr, status, error) {
                console.error("Fehler beim Abrufen der Stationsgruppendetails: ", error, xhr.responseJSON.error);
                alert("Fehler beim Abrufen der Stationsgruppendetails: " + xhr.responseJSON.error);
            }
        });
    }
}


export function clearStationsSearch(inputId) {
    const inputField = document.getElementById(inputId);
    if (inputField) {
        // 1. Wert leeren
        inputField.value = '';

        // 2. Das 'input'-Event manuell auslösen, damit die Filter-Logik läuft
        // und alle Zeilen wieder eingeblendet werden
        inputField.dispatchEvent(new Event('input', { bubbles: true }));
    }
}

/* Suchfunktion für Stationsgruppen
*/
document.addEventListener('input', function (e) {
    // Prüfen, ob das Event vom neuen Suchfeld kommt
    if (e.target.id === 'stationsgruppenMainSearch') {
        const searchValue = e.target.value.toLowerCase();
        // Alle Zeilen der Stationsgruppentabelle holen
        const rows = document.querySelectorAll('.stationsgruppentable tbody tr');

        rows.forEach(row => {
            // Den Namen der Gruppe aus dem Div holen
            const gruppennameDiv = row.querySelector('.stationsgruppenzelle');
            if (!gruppennameDiv) return;

            const text = gruppennameDiv.textContent.toLowerCase();

            // Zeile anzeigen oder ausblenden
            row.style.display = text.includes(searchValue) ? '' : 'none';
        });
    }
});


/* Suchfunktion für Stationen (rechte Seite)
*/
// Helfer
function isIpSearchEnabled() {
    const t = document.getElementById("stationsSearchIpToggle");
    return !!(t && t.checked);
}

/* Suchfunktion für Stationen (rechte Seite) */
document.addEventListener('input', function (e) {
    if (e.target.id === 'stationsSearch') {
        const searchValue = e.target.value.toLowerCase();
        const rows = document.querySelectorAll('#stations-list table tbody tr');
        const ipMode = isIpSearchEnabled();

        rows.forEach(row => {
            const nameDiv = row.querySelector('.stationszelle') || row.querySelector('.col-md-10');

            let text = "";
            if (ipMode) {
                text = (nameDiv?.getAttribute("data-station-ip") || "").toLowerCase();
            } else {
                text = (nameDiv ? nameDiv.textContent : row.textContent).toLowerCase();
            }

            row.style.display = text.includes(searchValue) ? '' : 'none';
        });
    }
});

/*
Stationsgruppen pflegen ENDE
*/