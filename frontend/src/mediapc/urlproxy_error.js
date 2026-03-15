const qs = new URLSearchParams(location.search);
const title = qs.get("title");
const detail = qs.get("detail");
const url = qs.get("url");
const status = qs.get("status");
const duration = Number(qs.get("d") || 0);

if (title) document.getElementById("title").textContent = title;
if (detail) document.getElementById("detail").textContent = detail;
if (status) document.getElementById("status").textContent = `Status: ${status}`;
if (url) {
  const el = document.getElementById("url");
  el.style.display = "block";
  el.textContent = url;
}
if (duration > 0) {
  document.getElementById("bar").style.display = "block";
  document.getElementById("hint").textContent = `Anzeige läuft automatisch weiter (${duration}s).`;
  const bar = document.getElementById("pbar");
  const start = performance.now();
  function tick(now){
    const t = Math.min(1, (now - start) / (duration * 1000));
    bar.style.transform = `scaleX(${1 - t})`;
    if (t < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

// optional: Logo aus Parent übernehmen (same-origin via Proxy-Doc)
try {
  const src = window.parent?.document?.body?.dataset?.mediasystem_logoImg;
  if (src) document.getElementById('mlogo').src = src;
} catch(e) {}
