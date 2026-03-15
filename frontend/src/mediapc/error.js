import { PATHS } from '../admin/common.js'

const p = new URLSearchParams(location.search);
const msg = p.get('fehlermeldung') || '';
document.getElementById('fehlermeldung').textContent = msg;

let verbleibendeSekunden = msg ? 30 : 10;
let showMediaRetryTime = verbleibendeSekunden;

aktualisiereCountdown(verbleibendeSekunden);
let timer = setInterval(aktualisiereTimer, 1000);

function aktualisiereCountdown(sekunden) {
  document.getElementById('countdown').innerText = sekunden;
}
function aktualisiereTimer() {
  verbleibendeSekunden--;
  if (verbleibendeSekunden >= 0) {
    aktualisiereCountdown(verbleibendeSekunden);
  } else {
    clearInterval(timer);
    showMediaContent();
  }
}

async function showMediaContent() {
  try {
    const r = await fetch('/api/mediapc/health', { method: 'HEAD', cache: 'no-store' });
    if (r.ok || r.status === 204) {
      location.href = PATHS.mediapc;
      return;
    }
  } catch {}

  document.getElementById('fehlermeldung').textContent = 'Verbindungsfehler';
  if (showMediaRetryTime <= 300) showMediaRetryTime += showMediaRetryTime * 0.1;
  verbleibendeSekunden = Math.round(showMediaRetryTime);
  aktualisiereCountdown(verbleibendeSekunden);
  timer = setInterval(aktualisiereTimer, 1000);
}
