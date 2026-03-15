import { showModal, checkForLoginRedirect, showSicherModal, SessionAbgelaufen, PATHS, toggleLoading } from './common.js';
import { ICONS } from '../lib/assets.js';
/*
Profilgruppen Start
*/
export var selectedRow_profilgruppe;
var selectedRow_profilplan; // Verweis auf die aktuell ausgewählte Zeile in der Profilplantabelle speichern
var selectedProfilgruppeName; // Namen der ausgewählten Profilgruppe speichern

let zugeordnetSortAscending = true;

document.addEventListener('input', function (e) {
    if (e.target.id === 'stationsgruppenSearch') {
        const searchValue = e.target.value.toLowerCase();
        const rows = document.querySelectorAll('#profilgruppen_zu_stationsgruppentable tbody tr');

        rows.forEach(row => {
            const gruppennameCell = row.querySelector('td:first-child');
            if (!gruppennameCell) return;

            const text = gruppennameCell.textContent.toLowerCase();
            row.style.display = text.includes(searchValue) ? '' : 'none';
        });
    }
});

document.addEventListener("click", function (e) {
    if (e.target.id === "sortZugeordnet") {
        const table = document.querySelector("#profilgruppen_zu_stationsgruppentable tbody");
        if (!table) return; // Sicherstellen, dass die Tabelle existiert

        const rows = Array.from(table.querySelectorAll("tr"));

        // Sortiere Zeilen basierend auf Checkbox-Zustand
        rows.sort((a, b) => {
            const aChecked = a.querySelector('input[type="checkbox"]')?.checked ? 1 : 0;
            const bChecked = b.querySelector('input[type="checkbox"]')?.checked ? 1 : 0;
            return zugeordnetSortAscending ? aChecked - bChecked : bChecked - aChecked;
        });

        // Entferne alle Zeilen und füge sie neu sortiert hinzu
        rows.forEach(row => table.appendChild(row));

        // Pfeil im Header aktualisieren
        e.target.innerHTML = `Zugeordnet ${zugeordnetSortAscending ? '&#x25B2;' : '&#x25BC;'}`;

        // Richtung umdrehen fürs nächste Mal
        zugeordnetSortAscending = !zugeordnetSortAscending;
    }
});


export function fetchProfilesAndDisplay() {
    toggleLoading(true);
    $.ajax({
        url: "/api/admin/getProfiles",
        type: "GET",
        success: function(data, textStatus, xhr) {
            if (checkForLoginRedirect(data, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (data.success === false) {
                alert(data.error);
                return;
            }
            const profileContent = document.querySelector(".profile-content");
            profileContent.style.visibility = "visible";
            document.querySelector(".profilauswahl").style.display = "block";

            //Click Listener für leeren Bereich ---
            const contentColumn = document.getElementById("profile-content-column");
            if (contentColumn) {
                contentColumn.removeEventListener("click", handleEmptyAreaClick);
                contentColumn.addEventListener("click", handleEmptyAreaClick);
            }
            // ----------------------------------------------

            const profileList = document.querySelector(".profile-list");
            profileList.innerHTML = "";
            data.profiles.forEach(profile => {
                const profileItem = document.createElement("div");
                profileItem.classList.add("profile-item");
                profileItem.textContent = profile;
                profileItem.removeEventListener("click", handleProfileItemClick);
                profileItem.addEventListener("click", handleProfileItemClick);
                profileList.appendChild(profileItem);
            });
            if (typeof selectedRow_profilgruppe !== "undefined") {
                highlightSelectedProfilgruppe();
            }
        },
        error: function(xhr, status, error) {
            console.error("Fehler beim Laden der Profile:", error);
            showModal("Fehler beim Laden der Profile: " + xhr.responseJSON.error, 5000);
        },
        // complete wird IMMER ausgeführt (Erfolg oder Fehler)
        complete: function() {
            toggleLoading(false);
        }
    });
}

function handleEmptyAreaClick(event) {
    // Nur feuern, wenn noch keine Profilgruppe ausgewählt wurde
    if (!selectedProfilgruppeName) {
        // Prüfen, ob direkt auf den Hintergrund geklickt wurde (nicht auf Buttons/Listen, falls vorhanden)
        // profile-content ist das Div im HTML, profile-content-column der Wrapper
        if (event.target.id === "profile-content-column" || event.target.classList.contains("profile-content")) {
            showModal("Bitte wähle zuerst eine Profilgruppe aus der Liste links aus.", 3000);
        }
    }
}

function handleProfileItemClick(event){
    if(event.target.classList.contains('profile-item')) {
        const row = event.target.closest('div');
        selectedRow_profilgruppe = row;
        const profileName = event.target.textContent;
        selectedProfilgruppeName = profileName;
        displayProfileContent(profileName);
        highlightSelectedProfilgruppe();
        /*
        document.querySelectorAll('.profile-item').forEach(function(innerItem) {
            innerItem.classList.remove('selected-profile');

        });
        event.target.classList.add('selected-profile');*/
    }
}

function highlightSelectedProfilgruppe() {
    const allProfilgruppenRows = document.querySelectorAll(".profile-item");
    allProfilgruppenRows.forEach(row => {
        //row.classList.remove("selected-profile");
        if (row.textContent === selectedProfilgruppeName) {
            selectedRow_profilgruppe = row;
            row.classList.add("selected-profile");
            displayProfileContent(selectedProfilgruppeName);
        } else {
            row.classList.remove("selected-profile");
        }
    });
}

function displayProfileContent(profilgruppe) {
    toggleLoading(true);
    const editImgUrl  = ICONS.edit;
    const trashImgUrl = ICONS.trash;
    const permissionsImgUrl = ICONS.permissions;
    //const saveImgUrl = document.body.getAttribute("data-save-img"); // Speichern-Bild
    //console.log("100VH zu PX: " + window.innerHeight + "px");
    $.ajax({
        url: "/api/admin/getProfileDetails/" + encodeURIComponent(profilgruppe),
        type: "GET",
        success: function(data, textStatus, xhr) {
            if (checkForLoginRedirect(data, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            const profileContent = document.querySelector(".profile-content");
            if (data.success === false) {
                alert(data.error);
                return;
            }
            var contentHtml = `
                <div class="header-container mt-2">
                    <div class="h2-img-wrapper">
                        <h2 id="h2_profilgruppe">${profilgruppe}</h2>
                        <button class="btn btn-primary" id="btneditProfilgruppe" onclick="editProfilgruppe()" style="background-image: url('${editImgUrl}');"></button>
                        <button class="btn btn-danger" id="btndelProfilgruppe" onclick="startedelProfilgruppe()" style="background-image: url('${trashImgUrl}');"></button>
                    </div>
                    <button class="btn btn-primary" id="editGruppenrechteButton_profil" onclick="editGruppenrechteButton()" style="background-image: url('${permissionsImgUrl}');"></button>
                </div>
                <div class="table-responsive profile-plan-table-wrapper">
                    <table class="profile-plan-table table">
                        <thead>
                            <tr>
                                <th></th>
                                <th>Dateityp</th>
                                <th>Pfad / Url</th>
                                <th>Dauer (in Sekunden)</th>
                                <th>Scrollen</th>
                                <th>Aktiv</th>
                                <th></th>
                                <th><img src="${trashImgUrl}" class="trash-icon-header" title="Löschen"></th>
                            </tr>
                        </thead>
                        <tbody>
            `;
            data.details.forEach(detail => {
                const isUrl = detail.dateityp === "url";
                const scrollChecked = (detail.auto_scroll === "Ja" || detail.auto_scroll === 1 || detail.auto_scroll === true);
                const aktivChecked  = (detail.aktiv === 1 || detail.aktiv === true || detail.aktiv === "1");
                const downloadIcon = (!isUrl) ? `<img src="/img/download.png" class="download-icon download-icon-table" title="Download">` : ``;
                const trashIcon = `<img src="${trashImgUrl}" class="trash-icon trash-icon-table" title="Löschen">`;
                const greyedOutClass = isUrl ? "" : " greyed-out";

                contentHtml += `
                    <tr data-dateityp="${detail.dateityp}">
                        <td class="drag-handle" title="Ziehen zum Sortieren">☰</td>
                        <td class="cell-dateityp">${detail.dateityp}</td>
                        <td class="cell-pfad">
                            <input type="text"
                                   class="form-control form-control-sm pfad-input${greyedOutClass}"
                                   value="${String(detail.pfad).replaceAll('"','&quot;')}"
                                   ${isUrl ? '' : 'readonly'}>
                        </td>
                        <td>
                            <input type="number" min="1"
                                   class="form-control form-control-sm dauer-input"
                                   value="${detail.dauer_sekunden}">
                        </td>
                        <td class="text-center">
                            <input type="checkbox"
                                   class="form-check-input scroll-input"
                                   ${scrollChecked ? 'checked' : ''}
                                   ${isUrl ? '' : 'disabled'}>
                        </td>
                        <td class="text-center">
                            <input type="checkbox"
                                   class="form-check-input aktiv-input"
                                   ${aktivChecked ? 'checked' : ''}>
                        </td>
                        <td class="text-center">${downloadIcon}</td>
                        <td class="text-center">${trashIcon}</td>
                    </tr>
                `;
            });

            contentHtml += `</tbody></table></div>`;

            var buttonGroupHtml = `

                <div class="row mt-1">
                    <div class="buttonGroupFunktionen btn-group" role="group" aria-label="ButtonFunktionen">
                        <button type="button" onclick="addProfilinhalt()" class="addButton btn btn-secondary btn-block">Element hinzufügen</button>
                        <button type="button" onclick="saveProfilinhalt()" class="saveButton btn btn-success btn-block">Speichern</button>
                    </div>
                </div>
            `;
            var separatorHtml = '<div class="custom-separator"></div>';
            // --- HIER WIRD VORSORTIERT ---
            // Wir sortieren das Array 'data.clientgruppen' bevor wir die Tabelle bauen.
            // 1. Kriterium: zugeordnet (true kommt vor false)
            // 2. Kriterium: Name (alphabetisch)
            if (data.clientgruppen && data.clientgruppen.length > 0) {
                data.clientgruppen.sort((a, b) => {
                    // Checkbox status compare: true (1) before false (0)
                    const aChecked = a.zugeordnet ? 1 : 0;
                    const bChecked = b.zugeordnet ? 1 : 0;

                    if (aChecked !== bChecked) {
                        return bChecked - aChecked; // Absteigend sortieren, damit checked (1) oben ist
                    }

                    // Fallback: Alphabetisch nach Namen sortieren
                    return a.clientgruppenname.localeCompare(b.clientgruppenname);
                });
            }
            // -----------------------------
            var clientHtml = `
            <h3>Stationsgruppen-Zuordnungen</h3>
            <input type="text" id="stationsgruppenSearch" class="form-control mb-2" placeholder="Stationsgruppe suchen...">
            <table id="profilgruppen_zu_stationsgruppentable">
                <thead>
                    <tr>
                        <th>Stationsgruppenname</th>
                        <th id="sortZugeordnet" style="cursor: pointer;">Zugeordnet &#x25B2;</th>
                    </tr>
                </thead>
                <tbody>`;

            // Prüfen, ob das Array clientgruppen leer ist
            if (data.clientgruppen.length === 0) {
                // Wenn leer, Nachricht hinzufügen
                clientHtml += `
                    <tr>
                        <td>Keine Stationsgruppen vorhanden</td>
                        <td>:(</td>
                    </tr>
                `;
            } else {
                data.clientgruppen.forEach(clientgruppe => {
                    const disabled = clientgruppe.freigegeben ? '' : 'disabled';
                    clientHtml += `
                        <tr class="${clientgruppe.freigegeben ? '' : 'greyed-out'}">
                            <td>${clientgruppe.clientgruppenname}</td>
                            <td><input type="checkbox" ${clientgruppe.zugeordnet ? "checked" : ""} ${disabled}
                                   data-clientgruppe="${clientgruppe.CGID}"
                                   data-clientgruppe_name="${clientgruppe.clientgruppenname}"
                                   class="clientgruppe-checkbox">
                            </td>
                        </tr>
                    `;
                });
            }
            clientHtml += `</tbody></table>`;

            profileContent.innerHTML = contentHtml + buttonGroupHtml + separatorHtml + clientHtml;


            profileContent.querySelectorAll(".clientgruppe-checkbox").forEach(item => {
                item.removeEventListener("change", handleClientGruppenCheckBoxClick);
                item.addEventListener("change", handleClientGruppenCheckBoxClick);
            });

            profileContent.querySelectorAll(".download-icon-table").forEach(icon => {
              icon.removeEventListener("click", handleDownloadClick);
              icon.addEventListener("click", handleDownloadClick);
            });

            profileContent.querySelectorAll(".trash-icon-table").forEach(icon => {
              icon.removeEventListener("click", handleTrashClick);
              icon.addEventListener("click", handleTrashClick);
            });


            document.querySelector(".buttonGroupFunktionen").style.visibility = "visible";

            new Sortable(document.querySelector(".profile-plan-table tbody"), {
                animation: 150,
                handle: '.drag-handle',
                filter: 'input,button,select,label',
                preventOnFilter: false,
                chosenClass: 'sortable-chosen',
                ghostClass: 'sortable-ghost'
            });

            /*new Sortable(document.querySelector(".profile-plan-table tbody"), {

            }
                animation: 150,
                chosenClass: 'sortable-chosen',
                ghostClass: 'sortable-ghost'
            });*/
        },
        error: function(xhr, status, error) {
            console.error("Fehler beim Laden der Profildetails:", error, xhr.responseJSON.error);
            showModal("Fehler beim Laden der Profildetails: " + xhr.responseJSON.error, 5000);
        },
        // complete wird IMMER ausgeführt (Erfolg oder Fehler)
        complete: function() {
            toggleLoading(false);
        }
    });
}


function handleClientGruppenCheckBoxClick(event) {
    var CGID = this.getAttribute("data-clientgruppe");
    var tagname = this.getAttribute("data-clientgruppe_name");
    var zugeordnet = this.checked;
    var h2Element = document.getElementById("h2_profilgruppe");
    var profilgruppe = h2Element ? h2Element.textContent : null;
    if (!profilgruppe) {
        console.error("Der h2-Tag wurde nicht gefunden oder hat keinen Inhalt.");
        return;
    }
    saveProfilgruppenzuClientgruppenZuordnung(CGID, zugeordnet, profilgruppe, tagname);

}

async function handleTrashClick(e){
  const row = e.target.closest("tr");
  const pfad = row.querySelector(".pfad-input")?.value?.trim() || "";
  const ok = await showSicherModal(`Möchtest du wirklich das Element "${pfad}" löschen?`);
  if (!ok) return;
  row.remove();
  saveProfilinhalt();
}

async function handleProfilIconClick(event) {
    // Async für Else Teil, hier muss auf Modal-Antwort gewartet werden
    if (event.target && event.target.classList.contains('edit-icon')) {
        const profile = event.target.getAttribute('data-profile');
        const row = event.target.closest('tr');
        selectedRow_profilplan = row;
        const dateityp = row.querySelector('td:nth-child(1)').textContent;
        const pfad = row.querySelector('td:nth-child(2)').textContent;
        const dauer_sekunden = row.querySelector('td:nth-child(3)').textContent;
        const scrollStatus = row.querySelector('td:nth-child(4)').textContent;
        openProfilElementEditModal(profile, dateityp, pfad, dauer_sekunden, scrollStatus);
    } else if (event.target && event.target.classList.contains('trash-icon')) {
        const row = event.target.closest('tr');
        const pfad = row.querySelector('td:nth-child(2)').textContent;
        var message = "Möchtest du wirklich das Element \"" + pfad + "\" löschen?";
        const userConfirmed = await showSicherModal(message);
        if (userConfirmed) {
            row.remove();
            saveProfilinhalt();
        }
    }
}


function saveProfilgruppenzuClientgruppenZuordnung(CGID, zugeordnet, profilgruppe, tagname) {
    toggleLoading(true);
    $.ajax({
        url: "/api/admin/saveProfilgruppenzuClientgruppenZuordnung",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({
            CGID: CGID,
            zugeordnet: zugeordnet,
            profilgruppe: profilgruppe,
            tagname: tagname
        }),
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (response.success === false) {
                displayProfileContent(profilgruppe);
                alert(response.error);
                return;
            }
            displayProfileContent(profilgruppe);
            showModal(response["message"], 1500); // Erfolgsmeldung für 1,5 Sekunde anzeigen
        },
        error: function(xhr, status, error) {
            displayProfileContent(profilgruppe);
            console.error("Fehler beim Update:", error, xhr.responseJSON.error);
            showModal("Ein Fehler ist aufgetreten: " + xhr.responseJSON.error, 5000); // Fehlermeldung für 5 Sekunden anzeigen
        },
        complete: function() {
            toggleLoading(false);
        }
    });
}


function openProfilElementEditModal(profile, dateityp, pfad, dauer_sekunden, scrollStatus) {
    const modal = document.getElementById("editModal");
    const pfadInput = modal.querySelector("#spalte_pfad");
    // Daten in die Modal-Felder schieben
    modal.querySelector("#spalte_dateityp").value = dateityp;
    pfadInput.value = pfad;
    modal.querySelector("#spalte_dauer").value = dauer_sekunden;
    const isScroll = (scrollStatus === "Ja" || scrollStatus === "1" || scrollStatus === "true");
    modal.querySelector("#spalte_url_scroll").checked = isScroll;

    if (dateityp === "url") {
        pfadInput.removeAttribute("readonly");
        pfadInput.classList.remove("greyed-out");
    } else {
        pfadInput.setAttribute("readonly", "readonly");
        pfadInput.classList.add("greyed-out");
        console.log("dateipfad auf greyed-out und readonly gesetzt");
    }

    modal.querySelectorAll(".download-icon").forEach(item => {
        if (dateityp === "url") {
            item.style.display = "none";
        } else {
            item.style.display = "block";
        }
    });



    // Das Modal öffnen
    $(modal).modal('show');
}
/*
function downloadProfilelement() {
    var modal = document.getElementById("editModal");
    var pfad = modal.querySelector("#spalte_pfad").value;

    var h2Element = document.getElementById("h2_profilgruppe");
    var profilgruppe = h2Element ? h2Element.textContent : null;
    if (!profilgruppe) {
        console.error("Der h2-Tag wurde nicht gefunden oder hat keinen Inhalt.");
        return;
    }
    toggleLoading(true);

    $.ajax({
        url: "/api/admin/getPgid?profilgruppenname=" + encodeURIComponent(profilgruppe),
        type: "GET",
        contentType: "application/json",
        success: function(data, textStatus, xhr) {
            if (checkForLoginRedirect(data, xhr)) {
                //alert("erneuter login erforderlich");
                toggleLoading(false);
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (data.success === false) {
                toggleLoading(false);
                alert(data.error);
                return;
            }
            var pgid = data.message;
            var htmlUrl = "/api/mediapc/uploads?filename=" + encodeURIComponent(pfad) + "&pgid=" + encodeURIComponent(pgid) + "&download=True";

            fetch(htmlUrl)
                .then(response => response.blob())
                .then(blob => {
                    var downloadUrl = window.URL.createObjectURL(blob);
                    var a = document.createElement('a');
                    a.href = downloadUrl;
                    var downloadFilename = pfad;
                    if (blob.type === 'application/zip') {
                        downloadFilename += '.zip';
                    }
                    a.download = downloadFilename;
                    document.body.appendChild(a);
                    a.click();
                    window.URL.revokeObjectURL(downloadUrl);
                    a.remove();
                })
                .catch(e => {
                    console.error(e);
                    alert("Fehler beim Herunterladen der Datei.");
                })
                .finally(() => {
                    // Ladekringel IMMER ausblenden, egal ob Erfolg oder Fehler
                    toggleLoading(false);
                });
        },
        error: function(xhr, status, error) {
            toggleLoading(false); // Kringel weg bei AJAX Fehler
            console.error("Fehler beim Download:", error, xhr, xhr.responseJSON.error, xhr.responseText);
            showModal("Fehler beim Speichern Download: " + xhr.responseJSON.error, 7000);
        }
    });
}
*/

function downloadProfilelementByPfad(pfad) {
  const h2Element = document.getElementById("h2_profilgruppe");
  const profilgruppe = h2Element ? h2Element.textContent : null;
  if (!profilgruppe) return;

  toggleLoading(true);

  $.ajax({
    url: "/api/admin/getPgid?profilgruppenname=" + encodeURIComponent(profilgruppe),
    type: "GET",
    success: function(data, textStatus, xhr) {
      if (checkForLoginRedirect(data, xhr)) return;
      if (data.success === false) { alert(data.error); return; }

      const pgid = data.message;
      const htmlUrl = "/api/mediapc/uploads?filename=" + encodeURIComponent(pfad) +
                      "&pgid=" + encodeURIComponent(pgid) + "&download=True";

      fetch(htmlUrl)
        .then(r => r.blob())
        .then(blob => {
          const downloadUrl = window.URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = downloadUrl;
          a.download = blob.type === "application/zip" ? (pfad + ".zip") : pfad;
          document.body.appendChild(a);
          a.click();
          window.URL.revokeObjectURL(downloadUrl);
          a.remove();
        })
        .catch(() => alert("Fehler beim Herunterladen der Datei."))
        .finally(() => toggleLoading(false));
    },
    error: function(xhr) {
      toggleLoading(false);
      showModal("Fehler beim Download: " + (xhr.responseJSON?.error || "unbekannt"), 7000);
    }
  });
}


function handleDownloadClick(e){
  const row = e.target.closest("tr");
  const pfad = row.querySelector(".pfad-input")?.value?.trim();
  if (!pfad) return;
  downloadProfilelementByPfad(pfad);
}



export function modalSaveEdit() {
    const modal = document.getElementById("editModal");

    const dateityp = modal.querySelector("#spalte_dateityp").value;
    const pfad = modal.querySelector("#spalte_pfad").value;
    const dauer_sekunden = modal.querySelector("#spalte_dauer").value;
    const urlScrollCheck = modal.querySelector('#spalte_url_scroll').checked;
    var urlScrollText = "Nein";
    if (urlScrollCheck) {
        urlScrollText = "Ja";
    };

    // Tabelle aktualisieren:
    const table = document.querySelector(".profile-content tbody");
    const rows = table.querySelectorAll("tr");

    if (selectedRow_profilplan) {
        //selectedRow_profilplan.querySelector('td:nth-child(1)').textContent = dateityp;
        //selectedRow_profilplan.querySelector('td:nth-child(2)').textContent = pfad;
        selectedRow_profilplan.querySelector('td:nth-child(3)').textContent = dauer_sekunden;
        selectedRow_profilplan.querySelector('td:nth-child(4)').textContent = urlScrollText;
    } else {
        console.error('Keine Zeile zum Aktualisieren ausgewählt!');
    }

    // Aufräumen
    modal.querySelector("#spalte_dateityp").value = "";
    modal.querySelector("#spalte_pfad").value = "";
    modal.querySelector("#spalte_dauer").value = "";
    modal.querySelector("#spalte_url_scroll").checked = false;


    // Das Modal schließen
    $(modal).modal('hide');
    saveProfilinhalt();
}



export function saveProfilinhalt(already_pushed = false) {
    toggleLoading(true);
    const table = document.querySelector(".profile-plan-table tbody");
    const rows = table.querySelectorAll("tr");

    var h2Element = document.getElementById("h2_profilgruppe");
    var profilgruppe = h2Element ? h2Element.textContent : null;
    if (!profilgruppe) {
        console.error("Der h2-Tag wurde nicht gefunden oder hat keinen Inhalt.");
        return;
    }

    var dataToSend = [];
    if (rows.length === 0) {
        // Objekt leeren Werten hinzu, wenn keine Zeilen vorhanden sind
        dataToSend.push({
            profilgruppe: profilgruppe,
            dateityp: "",
            url: "",
            dauer_sekunden: 0,
            scrollen: false
        });
    } else {
        // Verwenden der vorhandenen Zeilen, um das Array zu befüllen
        /*dataToSend = Array.from(rows).map(row => {
            var columns = row.querySelectorAll("td");
            var dateityp = columns[0] ? columns[0].textContent : "";
            var url = columns[1] ? columns[1].textContent : "";
            var dauer_sekunden = columns[2] ? parseInt(columns[2].textContent, 10) : 0;
            var scrollen = columns[3] ? (columns[3].textContent.trim() === "Ja" ? 1 : 0) : 0;
            return {
                profilgruppe: profilgruppe,
                dateityp: dateityp,
                url: url,
                dauer_sekunden: dauer_sekunden,
                scrollen: scrollen
            };
        });*/
        dataToSend = Array.from(rows).map(row => {
            const dateityp = row.getAttribute("data-dateityp") || row.querySelector(".cell-dateityp")?.textContent?.trim() || "";
            const url = row.querySelector(".pfad-input")?.value?.trim() || "";
            const dauer_sekunden = parseInt(row.querySelector(".dauer-input")?.value, 10) || 0;
            const scrollen = row.querySelector(".scroll-input")?.checked ? 1 : 0;
            const aktiv = row.querySelector(".aktiv-input")?.checked ? 1 : 0;
            return { profilgruppe, dateityp, url, dauer_sekunden, scrollen, aktiv };
        });


    }
    /* TODO: kacke...wenn fehlerhafte Daten beim Hochladen übertragen werden, erkennt das erst diese Route und ist nicht mehr
    TODO weiter: // in der Lage die richtige Datei sowohl lokal als auch im S3 zu löschen
    */
    var use_url = "/api/admin/saveProfileDetails";
    if (already_pushed === true) {
        use_url += "?already_pushed=true";
    }

    $.ajax({
        url: use_url,
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify(dataToSend),
        success: function(data, textStatus, xhr) {
            if (checkForLoginRedirect(data, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (data.success === false) {
                alert(data.error);
                displayProfileContent(profilgruppe);
                return;
            }
            displayProfileContent(profilgruppe);
            showModal("Änderungen gespeichert!", 2000);
        },
        error: function(xhr, status, error) {
            console.error("Fehler beim Speichern der Profilinhalte:", error, xhr, xhr.responseJSON.error, xhr.responseText);
            showModal("Fehler beim Speichern der Profilinhalte: " + xhr.responseJSON.error, 7000);
            displayProfileContent(profilgruppe);
        },
        complete: function() {
            toggleLoading(false);
        }
    });
}

// Funktion zum Umschalten zwischen Einzeldatei- und Ordner-Upload
function OrdnerHochladen(isFolderAllowed) {
    const fileInput = document.getElementById("file");
    const fileLabel = document.querySelector('label[for="file"]');
    const submitButton = document.getElementById("btnDateihochladen"); // Wählt den Submit-Button aus

    if (isFolderAllowed) {
        // Wenn von Datei zu Ordnerupload gewechselt wird, dann evtl. vorhandene Datei aus dem Uploadfeld entfernen
        if (fileInput.getAttribute("directory") === null) {
            fileInput.value = "";
        }

        fileInput.setAttribute("multiple", "");
        fileInput.setAttribute("webkitdirectory", "");
        fileInput.setAttribute("directory", ""); // Für nicht-webkit Browser

        fileLabel.textContent = "Ordner auswählen"; // Setze den Text des Labels
        submitButton.value = "Ordner hochladen"; // Ändere den Wert des Buttons
    } else {
        // Wenn von Ordnerupload zu Datei gewechselt wird, dann evtl. vorhandene Dateien aus dem Uploadfeld entfernen
        if (fileInput.getAttribute("directory") !== null) {
            fileInput.value = "";
        }
        fileInput.removeAttribute("multiple");
        fileInput.removeAttribute("webkitdirectory");
        fileInput.removeAttribute("directory");
        fileLabel.textContent = "Datei auswählen"; // Setze den Text des Labels zurück
        submitButton.value = "Datei hochladen"; // Ändere den Wert des Buttons zurück
    }
}

function handleDateitypChange() {
    const selectedType = this.value;
    const fileUploadContainer = document.getElementById("file-upload-container");
    const pfadInput = document.getElementById("url_label");
    const pfadLabel = document.querySelector('label[for="url_label"]'); // Referenz auf das Label für 'pfad'
    const scrollCheck = document.getElementById("url_scroll_switch");
    const addNewContentButton = document.getElementById("saveNewContent");
    const dauerInput = document.getElementById("dauer");

    if (selectedType === "bild" || selectedType === "html" || selectedType === "pdf") {
        fileUploadContainer.style.display = "block";
        pfadInput.style.display = "none";
        pfadLabel.style.display = "none";
        scrollCheck.style.display = "none";
        addNewContentButton.style.display = "none";

        // Anpassen der Dauer-Eingabe
        dauerInput.setAttribute('placeholder', ''); // Platzhalter entfernen
        dauerInput.removeAttribute('readonly'); // Readonly entfernen
        dauerInput.setAttribute('type', 'number'); // Typ auf Zahl ändern
        dauerInput.value = 1;
        if (selectedType === "html") {
            OrdnerHochladen(true);
        } else {
            OrdnerHochladen(false);
            if (selectedType === "pdf") {
                const fileLabel = document.querySelector('label[for="file"]');
                fileLabel.textContent = "PDF-Datei auswählen"; // Zeige erlaubte Formate an
                // TODO: Hinweis, dass Datei in Ordner mit Bildern umgewandelt wird
            }
        }


    } else if (selectedType === "video") {
        OrdnerHochladen(false);
        fileUploadContainer.style.display = "block";
        pfadInput.style.display = "none";
        pfadLabel.style.display = "none";
        scrollCheck.style.display = "none";
        addNewContentButton.style.display = "none";

        // Anpassen der Dauer-Eingabe
        dauerInput.value = '';
        dauerInput.setAttribute('type', 'text'); // Typ auf Text ändern
        dauerInput.setAttribute('placeholder', 'automatisch'); // Platzhalter setzen
        dauerInput.setAttribute('readonly', true); // Readonly setzen

    } else if (selectedType === "url") {
        OrdnerHochladen(false);
        dauerInput.setAttribute('placeholder', ''); // Platzhalter entfernen
        dauerInput.removeAttribute('readonly'); // Readonly entfernen
        dauerInput.setAttribute('type', 'number'); // Typ auf Zahl ändern
        dauerInput.value = 1;

        fileUploadContainer.style.display = "none";
        pfadInput.style.display = "block";
        pfadLabel.style.display = "block";
        scrollCheck.style.display = "block";
        addNewContentButton.style.display = "block";
    }
}


export function addProfilinhalt() {
    const modal = document.getElementById("addModal");
    const dateitypSelect = document.getElementById("dateityp");
    const dauer_sekunden = document.getElementById("dauer");
    const url = document.getElementById("url_label");
    const urlScrollCheck = document.getElementById("url_scroll_switch");
    const file = document.getElementById("file");

    //const ordnerName = document.getElementById("ordnerName");
    const fileUploadContainer = document.getElementById("file-upload-container");
    const pfadInput = document.getElementById("url_label");
    const pfadLabel = document.querySelector('label[for="url_label"]'); // Referenz auf das Label für 'pfad'
    const addNewContentButton = document.getElementById("saveNewContent");

    dauer_sekunden.setAttribute('placeholder', ''); // Platzhalter entfernen
    dauer_sekunden.removeAttribute('readonly'); // Readonly entfernen
    dauer_sekunden.setAttribute('type', 'number'); // Typ auf Zahl ändern

    // Das Modal öffnen
    $(modal).modal('show');
    dateitypSelect.value = "";
    dauer_sekunden.value = 1;
    url.value = "";
    file.value = "";

    fileUploadContainer.style.display = "none";
    fileUploadContainer.style.display = "none";
    //radioButtons.style.display = "none";
    pfadInput.style.display = "block";
    pfadLabel.style.display = "block";
    addNewContentButton.style.display = "block";
    OrdnerHochladen(false);

    // Entferne alten Event-Listener, falls vorhanden
    dateitypSelect.removeEventListener("change", handleDateitypChange);

    // Füge den Event-Listener hinzu
    dateitypSelect.addEventListener("change", handleDateitypChange);
}

export function SaveNewContent() {
  const modal = document.getElementById("addModal");
  const dateityp = modal.querySelector("#dateityp").value;

  const scrollEl = document.getElementById("url_scroll_switch") || modal.querySelector("#spalte_url_scroll");
  const urlScrollCheck = scrollEl ? scrollEl.checked : false;

  const pfadEl = modal.querySelector("#url_label");
  const pfad = (pfadEl?.value || "").trim();

  const dauerEl = modal.querySelector("#dauer");
  const dauer_sekunden = parseInt(dauerEl?.value, 10) || 1;

  if (!dateityp || dateityp === "leer") {
    alert("Bitte wähle den Dateityp aus.");
    return;
  }
  if (!pfad) {
    alert(dateityp === "url" ? "Bitte trage eine Url ein." : "Bitte klicke auf Datei bzw. Ordner hochladen.");
    return;
  }
  if (dauer_sekunden < 1) {
    alert("Bitte wähle eine Anzeigedauer (mind. 1 Sekunde).");
    return;
  }

  const isUrl = dateityp === "url";
  const scrollChecked = isUrl && urlScrollCheck;
  const aktivChecked = true;

  const tbody = document.querySelector(".profile-plan-table tbody");
  if (!tbody) {
    console.error("profile-plan-table tbody nicht gefunden");
    return;
  }

  const trashImgUrl = ICONS.trash;
  const downloadIcon = (!isUrl)
    ? `<img src="/img/download.png" class="download-icon download-icon-table" title="Download">`
    : ``;

  const greyedOutClass = isUrl ? "" : " greyed-out";
  const row = document.createElement("tr");
  row.setAttribute("data-dateityp", dateityp);

  row.innerHTML = `
    <td class="drag-handle" title="Ziehen zum Sortieren">☰</td>
    <td class="cell-dateityp">${dateityp}</td>
    <td class="cell-pfad">
      <input type="text"
             class="form-control form-control-sm pfad-input${greyedOutClass}"
             value="${String(pfad).replaceAll('"','&quot;')}"
             ${isUrl ? "" : "readonly"}>
    </td>
    <td>
      <input type="number" min="1"
             class="form-control form-control-sm dauer-input"
             value="${dauer_sekunden}">
    </td>
    <td class="text-center">
      <input type="checkbox"
             class="form-check-input scroll-input"
             ${scrollChecked ? "checked" : ""}
             ${isUrl ? "" : "disabled"}>
    </td>
    <td class="text-center">
      <input type="checkbox"
             class="form-check-input aktiv-input"
             ${aktivChecked ? "checked" : ""}>
    </td>
    <td class="text-center">${downloadIcon}</td>
    <td class="text-center">
      <img src="${trashImgUrl}" class="trash-icon trash-icon-table" title="Löschen">
    </td>
  `;

  tbody.appendChild(row);

  // Listener direkt an die neu erstellte Zeile hängen
  row.querySelector(".download-icon-table")?.addEventListener("click", handleDownloadClick);
  row.querySelector(".trash-icon-table")?.addEventListener("click", handleTrashClick);

  $(modal).modal("hide");
  saveProfilinhalt();
}

export async function startedelProfilgruppe() {
    // Async, damit auf showSicherModal gewartet werden kann
    var h2Element = document.getElementById("h2_profilgruppe");
    var profilgruppe;
    if (h2Element && h2Element.textContent) {
        profilgruppe = h2Element.textContent;
    } else {
        console.error("Der h2-Tag wurde nicht gefunden oder hat keinen Inhalt.");
        alert("Fehler beim Löschen der Profilgruppe");
        return
    }

    var message = "Bist du sicher, dass du die Profilgruppe \"" + profilgruppe + "\" löschen willst?";

    const userConfirmed = await showSicherModal(message);
    if (userConfirmed) {
        delProfilgruppe(profilgruppe);
    }

}

function delProfilgruppe(profilgruppe) {
    toggleLoading(true);
    $.ajax({
        url: "/api/admin/deleteProfilgruppe",
        // Als sauberes Dict schicken, encodeURIComponent bei JSON nicht nötig
        data: JSON.stringify({ profilgruppe: profilgruppe}),
        contentType: "application/json;charset=UTF-8",
        type: "DELETE",
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (response.success === false) {
                alert("Fehler beim Löschen der Profilgruppe: " + response.error);
                return;
            }
            // Zeige das modale Popup
            showModal(response["message"], 1000);
            const profileContent = document.querySelector(".profile-content");
            profileContent.innerHTML = ``;
            fetchProfilesAndDisplay();
        },
        error: function(error) {
            console.error(error, error.responseJSON.error);
            showModal(error.responseJSON ? "Fehler: " + error.responseJSON.error : "Ein unbekannter Fehler ist aufgetreten", 6000);
        },
        complete: function() {
            toggleLoading(false);
        }
    });
}

export function editProfilgruppe() {
    var h2Element = document.getElementById("h2_profilgruppe");
    var profilgruppe;
    if (h2Element && h2Element.textContent) {
        profilgruppe = h2Element.textContent;
    } else {
        console.error("Der h2-Tag wurde nicht gefunden oder hat keinen Inhalt.");
        alert("Fehler beim Holen des Profilgruppennamens");
        return
    }
    const modal = document.getElementById("editProfilgruppeModal");
    modal.querySelector(".modal-title").textContent = "Profilgruppe \"" + profilgruppe + "\" bearbeiten";
    $(modal).modal('show');
    modal.querySelector("#neuerprofilgruppenname").value = profilgruppe;
}

export function saveeditedProfilgruppe() {
    toggleLoading(true);
    var h2Element = document.getElementById("h2_profilgruppe");
    var alterprofilgruppename;
    if (h2Element && h2Element.textContent) {
        alterprofilgruppename = h2Element.textContent;
    } else {
        console.error("Der h2-Tag wurde nicht gefunden oder hat keinen Inhalt.");
        alert("Fehler beim Holen des Profilgruppennamens");
        return
    }

    const modal = document.getElementById("editProfilgruppeModal");
    const neuerprofilgruppenname = modal.querySelector("#neuerprofilgruppenname").value;
    if (neuerprofilgruppenname.length < 4) {
        var eingabefeld = document.getElementById("neuerprofilgruppenname");
        eingabefeld.style.backgroundColor = "red";
        eingabefeld.value = alterprofilgruppename;
        // Verstecke das modale Popup nach 1 Sekunden
        setTimeout(() => {
            eingabefeld.style.backgroundColor = "white";
        }, 1000);
        return;
    }
    $.ajax({
        url: "/api/admin/editProfilgruppenName",

        data: JSON.stringify({
        alterName: alterprofilgruppename,
        neuerName: neuerprofilgruppenname,
        profilgruppe: alterprofilgruppename  // Damit Decorator weiß um welche gruppe es sich handelt
        }),
        contentType: "application/json;charset=UTF-8",
        type: "POST",
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (response.success === false) {
                alert("Fehler beim Bearbeiten der Profilgruppe: " + response.error);
                return;
            }
            fetchProfilesAndDisplay();
            selectedProfilgruppeName = neuerprofilgruppenname;
            displayProfileContent(neuerprofilgruppenname);
            highlightSelectedProfilgruppe();
            // Zeige das modale Popup
            showModal(response.message, 2500);
        },
        error: function(error) {
            console.error(error, error.responseJSON.error);
            showModal(error.responseJSON ? "Fehler: " + error.responseJSON.error : "Ein unbekannter Fehler ist aufgetreten", 6000);
        },
        complete: function() {
            toggleLoading(false);
        }
    });
    var eingabefeld = document.getElementById("neuerprofilgruppenname");
    eingabefeld.value = "";
    $(modal).modal('hide');

}

export function addProfilgruppe() {
    const modal = document.getElementById("addProfilgruppeModal");
    // Das Modal öffnen
    $(modal).modal('show');
}

export function saveNewProfilgruppe() {
    toggleLoading(true);
    const modal = document.getElementById("addProfilgruppeModal");
    const neueprofilgruppe = modal.querySelector("#profilgruppenname").value;
    if (neueprofilgruppe.length < 4) {
        var eingabefeld = document.getElementById("profilgruppenname");
        eingabefeld.style.backgroundColor = "red";
        eingabefeld.value = "";
        // Verstecke das modale Popup nach 1 Sekunden
        setTimeout(() => {
            eingabefeld.style.backgroundColor = "white";
        }, 1000);
        return;
    }
    $.ajax({
        url: "/api/admin/addProfilgruppe",
        // Als sauberes Dict schicken, encodeURIComponent bei JSON nicht nötig
        data: JSON.stringify({ profilgruppe: neueprofilgruppe }),
        contentType: "application/json;charset=UTF-8",
        type: "POST",
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }
            if (response.success === false) {
                alert("Fehler beim Hinzufügen der Profilgruppe: " + response.error);
                return;
            }
            fetchProfilesAndDisplay();
            selectedProfilgruppeName = neueprofilgruppe;
            displayProfileContent(neueprofilgruppe);
            highlightSelectedProfilgruppe();
            // Zeige das modale Popup
            showModal(response.message, 1500);
        },
        error: function(error) {
            console.error(error, error.responseJSON.error);
            showModal(error.responseJSON ? "Fehler: " + error.responseJSON.error : "Ein unbekannter Fehler ist aufgetreten", 6000);
        },
        complete: function() {
            toggleLoading(false);
        }
    });
    var eingabefeld = document.getElementById("profilgruppenname");
    eingabefeld.value = "";
    $(modal).modal('hide');
}


export async function uploadFile() {
    const editImgUrl  = ICONS.edit;
    const trashImgUrl = ICONS.trash;
    const fuchsImgUrl = ICONS.fuchs;

    var fuchsGifText = document.getElementById("fuchsGifText");
    var fileInput = document.getElementById("file");
    var progressBar = $("#uploadProgressBar");
    var dateityp = document.getElementById("dateityp").value;

    var h2Element = document.getElementById("h2_profilgruppe");
    var profilgruppe = h2Element ? h2Element.textContent : null;
    if (!profilgruppe) {
        alert("Profilgruppenelement wurde nicht gefunden oder hat keinen Inhalt.");
        return;
    }
    if (dateityp.length === 0 || dateityp === "leer") {
        alert("Bitte wähle einen Dateitypen aus.");
        return;
    }

    if (document.getElementById("dauer").value.length === 0 && dateityp != "video") {
        alert("Bitte wähle die Anzeigedauer aus.");
        return;
    }

    // Pre-Flight Validierung, um "Push-Problematik" von vornherein abzufangen!
    if (dateityp !== "video" && dateityp !== "url") {
        const dauerWert = parseInt(document.getElementById("dauer").value, 10);
        if (isNaN(dauerWert) || dauerWert < 1) {
            alert("Die Anzeigedauer muss eine positive Zahl von mindestens 1 Sekunde sein.");
            return;
        }
    }

    // Anpassung für das Hochladen von Ordnern, wenn der Dateityp 'html' ist
    if (dateityp === "html") {
        // sicherstellen, dass das Input-Element für den Ordner-Upload konfiguriert ist
        fileInput.setAttribute("webkitdirectory", "");
        fileInput.setAttribute("directory", ""); // Für nicht-webkit Browser
        fileInput.setAttribute("multiple", "");
    } else {
        // Entferne die Attribute, wenn keine HTML-Datei hochgeladen wird
        fileInput.removeAttribute("webkitdirectory");
        fileInput.removeAttribute("directory");
        fileInput.removeAttribute("multiple");
    }

    if (fileInput.files.length === 0) {
        alert(dateityp === "html" ? 'Bitte wähle einen Ordner aus.' : 'Bitte wähle eine Datei aus.');
        return; // Stoppt die Funktion, wenn keine Datei ausgewählt wurde
    }

    var formData = new FormData();
    // Wenn 'html' Dateityp ausgewählt ist, füge alle Dateien des Ordners zum FormData hinzu
    if (dateityp === "html") {
        for (let i = 0; i < fileInput.files.length; i++) {
            formData.append("files[]", fileInput.files[i]);
        }
        var relativePath = fileInput.files[0].webkitRelativePath; // z.B. " Startseite_files/spendenerfassung.png"
        var ordnerName = relativePath.split('/')[0]; // " Startseite_files"
        formData.append("ordnerName", ordnerName);
        fuchsGifText.textContent = "Der Ordner wird hochgeladen und geprüft...";
    } else {
        var file = fileInput.files[0];
        formData.append("file", file);
        fuchsGifText.textContent = "Die Datei wird hochgeladen und geprüft...";
    }
    formData.append("profilgruppe", profilgruppe);
    formData.append("dateityp", dateityp);
    $('#uploadModal').modal('show'); // Zeigt das Modal an, bevor der Upload beginnt

    progressBar.css("width", "0%").attr("aria-valuenow", 0).text("0%");


    // Prüfen, ob die Session abgelaufen ist
    var sessionExpired = await SessionAbgelaufen();
    if (sessionExpired) {
        $('#uploadModal').modal('hide');
        window.location.href = `${PATHS.login}?next=${encodeURIComponent(PATHS.admin)}`;
        console.error("Session abgelaufen.");
        return; // Beendet die Ausführung der Funktion, falls die Session abgelaufen ist
    }

    // Der AJAX-Teil für den Datei-Upload
    $.ajax({
        url: '/api/admin/push',
        type: 'POST',
        data: formData,
        processData: false, // Wichtig: verhindert, dass jQuery FormData objekt in String umwandelt
        contentType: false, // Wichtig: Setzt keinen Content-Type-Header, so dass der Browser mit Boundary String umgehen kann
        /* ProgressBar hat nie so richtig funktioniert
        xhr: function() {
            var myXhr = $.ajaxSettings.xhr();
            if (myXhr.upload) {
                myXhr.upload.addEventListener('progress', function(e) {
                    if (e.lengthComputable) {
                        var percentComplete = (e.loaded / e.total) * 100;
                        progressBar.css('width', percentComplete + '%').attr('aria-valuenow', percentComplete).text(percentComplete.toFixed(0) + '%');
                        console.log(percentComplete);
                        var fuchsGifContainer = document.getElementById('fuchsGifContainer');
                        if (fuchsGifContainer) {
                            fuchsGifContainer.innerHTML = '<img src="' + fuchsImgUrl + '" class="fuchs-gif">';
                        }
                    }
                }, false); //kein Capturing-Phase (Standard)
            }
            console.log("hier");
            return myXhr;
        },
        */
        xhr: function() {
            var myXhr = $.ajaxSettings.xhr();
            if (myXhr.upload) {
                myXhr.upload.addEventListener('progress', function(e) {
                    if (e.lengthComputable) {
                        var percentComplete = Math.round((e.loaded / e.total) * 100);
                        progressBar.css('width', percentComplete + '%').attr('aria-valuenow', percentComplete).text(percentComplete + '%');
                        // Anzeige des Fuchs-GIFs während des Uploads
                        var fuchsGifContainer = document.getElementById('fuchsGifContainer');
                        if (fuchsGifContainer) {
                            fuchsGifContainer.innerHTML = '<img src="' + fuchsImgUrl + '" class="fuchs-gif">';
                        }
                        // Hinweis nach 100% (Backend verarbeitet ggf. noch)
                        if (percentComplete >= 100 && fuchsGifText) {
                          fuchsGifText.textContent = "Upload abgeschlossen – Verarbeitung läuft...";
                        }
                    }
                }, false);
            }
            return myXhr;
        },
        success: function(response, textStatus, xhr) {
            progressBar.css("width", "0%").attr("aria-valuenow", 0).text("0%");
            // Logik zur Überprüfung der Session oder Weiterleitung
            if (checkForLoginRedirect(response, xhr)) {
                //alert("erneuter login erforderlich");
                return; // Stoppe die weitere Verarbeitung, da eine Umleitung stattgefunden hat
            }

            if (response.success === false) {
                $("#uploadModal").modal("hide");
                // Leere das Feld für die ausgewählten Dateien, besser doch nicht
                //fileInput.value = "";
                showModal("Fehler beim Upload: " + response.error, 7000);
                alert(response.error);
                return;
            }

            //alert("Upload abgeschlossen!");
            // Füge die neuen Daten in die Tabelle ein
            const tbody = document.querySelector(".profile-plan-table tbody");
            const row = document.createElement("tr");
            row.setAttribute("data-dateityp", dateityp);

            const dauer = (dateityp === "video")
              ? (parseInt(response.videolaenge, 10) || 1)
              : (parseInt(document.getElementById("dauer").value, 10) || 1);

            row.innerHTML = `
              <td class="drag-handle" title="Ziehen zum Sortieren">☰</td>
              <td class="cell-dateityp">${dateityp}</td>
              <td class="cell-pfad">
                <input type="text" class="form-control form-control-sm pfad-input greyed-out"
                       value="${String(response.newFilePath).replaceAll('"','&quot;')}" readonly>
              </td>
              <td><input type="number" min="1" class="form-control form-control-sm dauer-input" value="${dauer}"></td>
              <td class="text-center"><input type="checkbox" class="form-check-input scroll-input" disabled></td>
              <td class="text-center"><input type="checkbox" class="form-check-input aktiv-input" checked></td>
              <td class="text-center"><img src="/img/download.png" class="download-icon download-icon-table" title="Download"></td>
              <td class="text-center"><img src="${trashImgUrl}" class="trash-icon trash-icon-table" title="Löschen"></td>
            `;

            tbody.appendChild(row);
            row.querySelector(".download-icon-table")?.addEventListener("click", handleDownloadClick);
            row.querySelector(".trash-icon-table")?.addEventListener("click", handleTrashClick);

            $("#uploadModal").modal("hide");
            $("#addModal").modal("hide");

            saveProfilinhalt(true);

        },
        error: function(jqXHR, textStatus, errorThrown) {
            progressBar.css("width", "0%").attr("aria-valuenow", 0).text("0%");
            $("#uploadModal").modal("hide");
            console.error("Fehler beim Upload: ", textStatus, errorThrown);
            // Leere das Feld für die ausgewählten Dateien, besser doch nicht
            //fileInput.value = "";
            const msg = jqXHR.responseJSON?.error || jqXHR.responseText || errorThrown || "Unbekannter Fehler";
            showModal("Fehler beim Upload: " + msg, 7000);
            alert("Fehler beim Upload: " + msg);

        }
    });

}



/*
Profilgruppen Ende
*/
