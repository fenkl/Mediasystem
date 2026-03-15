import { showModal, checkForLoginRedirect, showSicherModal, SessionAbgelaufen, switchContent } from './common.js';
import { selectedRow_profilgruppe } from './profilgruppen.js';
import { selectedStationsgruppenName } from './stationsgruppen.js';

/**
 * Ermittelt Modus, Checkbox-Klassenname und Gruppenname.
 * - Versucht bei Profil zuerst selectedRow_profilgruppe.textContent.trim()
 * - Fällt bei Fehler/Leerwert auf selectedStationsgruppenName zurück und wechselt dann automatisch in Modus "stationsgruppe"
 * - Wirft verständliche Errors, die oben abgefangen werden
 */
function resolveGruppenKontext() {
    const isProfileSelected = document.getElementById("profileLink")?.classList.contains("active");
    const isStationsgruppenSelected = document.getElementById("stationsgruppenLink")?.classList.contains("active");

    let modus = null;
    let berechtigungsCheckboxClassName = null;
    let gruppenName = null;

    if (isProfileSelected) {
        modus = "profilgruppe";
        berechtigungsCheckboxClassName = "profilgruppen-berechtigung-checkbox";

        // Primärquelle: ausgewählte Profilgruppe
        gruppenName = selectedRow_profilgruppe?.textContent?.trim?.();

        // Fallback: wenn das wegklatscht oder leer ist, probiere Stationsgruppe
        if (!gruppenName) {
            const fallback = selectedStationsgruppenName?.trim?.() ?? selectedStationsgruppenName;
            if (fallback) {
                modus = "stationsgruppe";
                berechtigungsCheckboxClassName = "stationsgruppen-berechtigung-checkbox";
                gruppenName = fallback;
                // UI anpassen, damit der User nicht verwirrt ist
                switchContent("stationsgruppenLink");
            }
        }
    } else if (isStationsgruppenSelected) {
        modus = "stationsgruppe";
        berechtigungsCheckboxClassName = "stationsgruppen-berechtigung-checkbox";
        gruppenName = selectedStationsgruppenName?.trim?.() ?? selectedStationsgruppenName;
    }

    if (!modus) throw new Error("KEINE_AUSWAHL");          // Weder Profile noch Stationsgruppen aktiv
    if (!gruppenName) throw new Error("GRUPPENNAME_FEHLT"); // Nichts ausgewählt

    return { modus, berechtigungsCheckboxClassName, gruppenName };
}

export function editGruppenrechteButton() {
    let ctx;
    try {
        ctx = resolveGruppenKontext();
    } catch (err) {
        console.error("editGruppenrechteButton: Kontextfehler", err);
        if (err.message === "KEINE_AUSWAHL") {
            alert("Interner Fehler: Weder ‚Profile‘ noch ‚Stationsgruppen‘ sind aktiv.");
        } else if (err.message === "GRUPPENNAME_FEHLT") {
            showModal("Keine Profil- oder Stationsgruppe ausgewählt", 1800);
        } else {
            alert("Unerwarteter Fehler beim Ermitteln des Gruppennamens.");
        }
        return;
    }

    const { modus, berechtigungsCheckboxClassName, gruppenName } = ctx;

    const modal = document.getElementById("editGruppenRechteModal");
    const modalTitle = document.getElementById("editGruppenRechteModalTitle");
    const modalInhaberAnzeige = document.getElementById("editGruppenRechteModalInhaberAnzeige");

    if (modus === "profilgruppe") {
        modalTitle.innerHTML = "Profilgruppenrechte bearbeiten";
    } else {
        modalTitle.innerHTML = "Stationsgruppenrechte bearbeiten";
        modalInhaberAnzeige.innerHTML = "";
    }

    $(modal).modal('show');
    $.ajax({
        url: "/api/admin/getGruppenBerechtigungen/" + encodeURIComponent(gruppenName) + "?modus=" + encodeURIComponent(modus),
        type: "GET",
        success: function(data, textStatus, xhr) {
            if (checkForLoginRedirect(data, xhr)) return;

            if (data.success) {
                if (modus === "profilgruppe") {
                    modalInhaberAnzeige.innerHTML = `Profilgruppeninhaber: ${data.nutzerdaten[0].inhaberVorname} ${data.nutzerdaten[0].inhaberNachname}`;
                } else {
                    modalInhaberAnzeige.innerHTML = `Stationsgruppeninhaber: ${data.nutzerdaten[0].inhaberVorname} ${data.nutzerdaten[0].inhaberNachname}`;
                }

                const tableBody = document.querySelector("#berechtigungsTabelle tbody");
                tableBody.innerHTML = "";

                data.nutzerdaten.forEach(nutzer => {
                    const checkStatus = nutzer.freigegeben ? "checked" : "";
                    const row = `
                        <tr>
                            <td>${nutzer.Vorname} ${nutzer.Nachname} (${nutzer.MAID})</td>
                            <td><input type="checkbox" ${checkStatus} class="${berechtigungsCheckboxClassName}" data-maid="${nutzer.MAID}"/></td>
                        </tr>
                    `;
                    tableBody.innerHTML += row;
                });
            } else {
                alert("Fehler beim Abrufen der Berechtigungen: " + (data.error || "Unbekannter Fehler"));
            }
        },
        error: function(xhr, status, error) {
            const serverError = xhr?.responseJSON?.error || xhr?.statusText || error || "Unbekannter Fehler";
            console.error("Fehler beim Abrufen der Berechtigungen:", serverError);
            alert("Fehler beim Abrufen der Berechtigungen: " + serverError);
        }
    });
}

export function saveNewGruppenRechte() {
    let ctx;
    try {
        ctx = resolveGruppenKontext();
    } catch (err) {
        console.error("saveNewGruppenRechte: Kontextfehler", err);
        if (err.message === "KEINE_AUSWAHL") {
            alert("Interner Fehler: Weder ‚Profile‘ noch ‚Stationsgruppen‘ sind aktiv.");
        } else if (err.message === "GRUPPENNAME_FEHLT") {
            showModal("Keine Profil- oder Stationsgruppe ausgewählt", 1800);
        } else {
            alert("Unerwarteter Fehler beim Ermitteln des Gruppennamens.");
        }
        return;
    }

    const { modus, gruppenName } = ctx;

    const checkboxSelector = modus === "profilgruppe"
        ? ".profilgruppen-berechtigung-checkbox"
        : ".stationsgruppen-berechtigung-checkbox";

    const berechtigungen = [];
    document.querySelectorAll(checkboxSelector).forEach(checkbox => {
        berechtigungen.push({
            MAID: checkbox.dataset.maid,
            istFreigegeben: checkbox.checked
        });
    });

    const payloadKey = modus === "profilgruppe" ? "profilgruppe" : "stationsgruppe";
    const data = {
        [payloadKey]: gruppenName,
        nutzerdaten: berechtigungen
    };

    $.ajax({
        url: "/api/admin/updateGruppenBerechtigungen",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify(data),
        success: function(response, textStatus, xhr) {
            if (checkForLoginRedirect(response, xhr)) return;

            if (response.success) {
                showModal(response.message || "Berechtigungen gespeichert.", 1500);
                $('#editGruppenRechteModal').modal('hide');
            } else {
                alert("Fehler beim Aktualisieren der Berechtigungen: " + (response.error || "Unbekannter Fehler"));
            }
        },
        error: function(xhr, status, error) {
            const serverError = xhr?.responseJSON?.error || xhr?.statusText || error || "Unbekannter Fehler";
            console.error("Fehler beim Senden der Berechtigungen:", serverError);
            alert("Fehler beim Senden der Berechtigungen: " + serverError);
        }
    });
}
