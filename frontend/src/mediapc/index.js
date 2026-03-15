import '../styles/mediapc/index.css';
import { PATHS } from '../admin/common.js'


let handleErrorRetryTime = 10000; // Start: 10s, Backoff bis 60s
const logoUrl = document.body.dataset.mediasystem_logoImg || '/img/mediasystem_logo.png';
let isTransitioning = false;
let isVideoTransitioning = false;
let pdfTimer = null;

document.addEventListener('DOMContentLoaded', () => {
  /* -----------------------------------------------------------
     Helpers
  ----------------------------------------------------------- */
  function toErrorPage(fehlermeldung) {
    const msg = typeof fehlermeldung === 'string' && fehlermeldung.includes('<html>')
      ? 'Verbindungsfehler'
      : String(fehlermeldung || 'Unbekannter Fehler');
    location.href = `${PATHS.mediapc_error}?fehlermeldung=${encodeURIComponent(msg)}`;
  }

  function showConnectionModalOnce() {
    const el = document.getElementById('connectionerrorModal');
    if (el) el.style.display = 'flex';
  }

  function backoffAndRetry(fehlermeldung) {
    const el = document.getElementById('connectionerrorModal');
    if (el) el.style.display = 'flex';
    handleErrorRetryTime = Math.min(handleErrorRetryTime * 1.5, 60000);
    setTimeout(() => {
      if (el) el.style.display = 'none';
      handleErrorResponse(fehlermeldung);
    }, handleErrorRetryTime);
  }

  function handleErrorResponse(fehlermeldung) {
    const antiCache = Date.now();
    fetch(`/api/mediapc/health?_=${antiCache}`, { method: 'HEAD', cache: 'no-store' })
      .then(r => {
        if (r.ok || r.status === 204) toErrorPage(fehlermeldung);
        else backoffAndRetry(fehlermeldung);
      })
      .catch(() => backoffAndRetry(fehlermeldung));
  }

  /* -----------------------------------------------------------
     First request
  ----------------------------------------------------------- */
  (function firstRequest() {
    // Nicht ausführen, wenn wir bereits auf der Fehlerseite sind!
    if (window.location.pathname.includes('/error') || window.location.search.includes('fehlermeldung')) {
        console.log("Stoppe Ausführung auf Fehlerseite.");
        return;
    }

    const screenWidth = Math.round(window.screen.width * window.devicePixelRatio);
    const screenHeight = Math.round(window.screen.height * window.devicePixelRatio);

    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/mediapc/playlist/next', true);
    xhr.setRequestHeader('Content-Type', 'application/json');
    xhr.onreadystatechange = function () {
      if (xhr.readyState !== 4) return;

      if (xhr.status === 200) {
        const res = JSON.parse(xhr.responseText);
        checknextElement(
          res.type,
          res.url,
          res.duration,
          res.auto_scroll,
          res.current_url_index,
          res.pgid,
          res.seitenanzahl,
          res.liveticker,
          res.int_aktuellerStand,
          //res.url_scroll_length gibts nicht mehr
        );
      } else {
        handleErrorResponse(xhr.responseText || 'unknown_error');
      }
    };
    xhr.send(JSON.stringify({
      width: screenWidth,
      height: screenHeight,
      current_url_index: 0
    }));
  })();

  /* -----------------------------------------------------------
     Core flow
  ----------------------------------------------------------- */
  function checknextElement(type, url, duration, auto_scroll, current_url_index, pgid, seitenAnzahl, strLiveticker, int_aktuellerStand, scrollLength) {
    updateLiveticker(strLiveticker);

    const t = (type || '').toLowerCase();
    if (t === 'html') {
      showHtml(url, duration, current_url_index, pgid, strLiveticker, int_aktuellerStand);
    } else if (t === 'bild') {
      showPicture(url, duration, current_url_index, pgid, strLiveticker);
    } else if (t === 'video') {
      showVideo(url, duration, current_url_index, pgid, strLiveticker);
    } else if (t === 'url') {
      showUrl(url, duration, auto_scroll, current_url_index, strLiveticker, scrollLength);
    } else if (t === 'pdf') {
      showPDF(url, duration, current_url_index, pgid, seitenAnzahl, strLiveticker);
    }
  }

  function requestNextContent(current_url_index) {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/mediapc/playlist/next', true);
    xhr.setRequestHeader('Content-Type', 'application/json');
    xhr.onreadystatechange = function () {
      if (xhr.readyState !== 4) return;

      if (xhr.status === 200) {
        const res = JSON.parse(xhr.responseText);

        // Bei neuem Durchlauf einmalig reload (Dev-Quality-of-life)
        if (res.current_url_index === 1) {
          window.location.reload();
          return;
        }

        checknextElement(
          res.type,
          res.url,
          res.duration,
          res.auto_scroll,
          res.current_url_index,
          res.pgid,
          res.seitenanzahl,
          res.liveticker,
          res.int_aktuellerStand,
          //res.url_scroll_length gibts nicht mehr
        );
      } else {
        handleErrorResponse(xhr.responseText || 'unknown_error');
      }
    };
    xhr.send(JSON.stringify({
      width: window.innerWidth,
      height: window.innerHeight,
      current_url_index
    }));
  }

  /* -----------------------------------------------------------
     Display helpers
  ----------------------------------------------------------- */
  function hideAllContainers() {
    document.getElementById('image-container').style.display = 'none';
    document.getElementById('video-container').style.display = 'none';
    document.getElementById('iframe-container').style.display = 'none';
  }

  let isTransitioning = false;
  let isVideoTransitioning = false;

  function clearAllDisplays() {
    // Bilder
    document.getElementById('image1').style.opacity = '0';
    document.getElementById('image2').style.opacity = '0';

    // Videos
    document.getElementById('video1').style.opacity = '0';
    document.getElementById('video2').style.opacity = '0';
    document.getElementById('video1').pause();
    document.getElementById('video2').pause();

    // iFrames
    document.querySelectorAll('#iframe-container iframe').forEach(iframe => iframe.remove());
    if (pdfTimer) {
      clearTimeout(pdfTimer);
      pdfTimer = null;
  }

    isTransitioning = false;
    isVideoTransitioning = false;
  }

  /* -----------------------------------------------------------
     Render types
  ----------------------------------------------------------- */
  // PDF = eigentlich Bilderserie
  function showPDF(url, duration, current_url_index, pgid, seitenAnzahl, strLiveticker) {
    clearAllDisplays();
    hideAllContainers();
    const container = document.getElementById('iframe-container');
    container.style.display = 'block';

    // SICHERHEIT: String in Zahl umwandeln und Fallback setzen
    seitenAnzahl = parseInt(seitenAnzahl, 10);
    if (!seitenAnzahl || isNaN(seitenAnzahl) || seitenAnzahl < 1) {
        console.error("Ungültige Seitenanzahl für PDF received:", seitenAnzahl);
        seitenAnzahl = 1; // Fallback, damit keine Division durch Null passiert
    }

    function showNextImage(currentSeite) {
      const durationPerPage = duration / seitenAnzahl;
      const currentBildUrl = `${url}/page-${currentSeite}.png`;
      const isLast = currentSeite >= seitenAnzahl;

      showPicture(currentBildUrl, durationPerPage, current_url_index, pgid, strLiveticker, isLast);

      if (!isLast) {
        pdfTimer = setTimeout(() => showNextImage(currentSeite + 1), durationPerPage * 1000);
      }
    }

    showNextImage(1);
  }

  async function scrollContainerWithBreak(duration) {
    const container = document.getElementById('iframe-container');
    const delay = ms => new Promise(r => setTimeout(r, ms));
    let lastY = -1;

    while (true) {
      const currentY = container.scrollTop;
      const nextY = Math.min(currentY + window.innerHeight, container.scrollHeight);
      await delay(duration * 1000);
      container.scrollTo({ top: nextY, behavior: 'smooth' });

      await delay(1000);
      await delay(duration * 1000);

      if (container.scrollTop === lastY || container.scrollTop + container.clientHeight >= container.scrollHeight) break;
      lastY = container.scrollTop;
    }
  }

/*
  async function showUrl(url, duration, auto_scroll, current_url_index, strLiveticker, scrollLength) {
    clearAllDisplays();
    hideAllContainers();

    const container = document.getElementById('iframe-container');
    container.innerHTML = '';
    container.style.display = 'block';

    const iframe = document.createElement('iframe');
    iframe.src = url;
    iframe.id = 'myFrame';
    iframe.style.top = '0';
    iframe.style.left = '0';
    iframe.style.width = '100%';
    iframe.style.border = 'none';
    iframe.style.height = `${scrollLength || 0}px`;

    container.appendChild(iframe);

    iframe.onload = async () => {
      const startTime = Date.now();

      if (auto_scroll) {
        await scrollContainerWithBreak(duration);
      }

      const elapsed = (Date.now() - startTime) / 1000;
      const remaining = duration - elapsed;
      if (remaining > 0) await new Promise(r => setTimeout(r, remaining * 1000));

      iframe.remove();
      requestNextContent(current_url_index);
    };
  }*/

  /* -----------------------------------------------------------
     Render types
  ----------------------------------------------------------- */
   /*
  // EINSTELLUNG: Hier die Geschwindigkeit anpassen (Pixel pro Sekunde)
  // 50-70 ist meist angenehm zum Lesen.
  const SCROLL_SPEED_PPS = 60;

  async function showUrl(url, duration, auto_scroll, current_url_index, strLiveticker, scrollLength) {
    clearAllDisplays();
    hideAllContainers();

    const container = document.getElementById('iframe-container');
    container.innerHTML = '';
    container.style.display = 'block';

    // WICHTIG: Container muss Überhang abschneiden
    container.style.overflow = 'hidden';
    container.style.position = 'relative';

    const iframe = document.createElement('iframe');
    iframe.src = url;
    iframe.id = 'myFrame';

    // CSS Reset
    iframe.style.position = 'absolute';
    iframe.style.top = '0';
    iframe.style.left = '0';
    iframe.style.width = '100%';
    iframe.style.border = 'none';

    // BERECHNUNG: Statische Distanz basierend auf Dauer und fixer Geschwindigkeit
    let calculatedDistance = 0;

    if (auto_scroll) {
        // Distanz = Sekunden * PixelProSekunde
        calculatedDistance = duration * SCROLL_SPEED_PPS;

        // Das Iframe muss so hoch sein wie die Scrollstrecke + die Bildschirmhöhe,
        // damit am Ende kein weißer Rand entsteht, bevor die Zeit um ist.
        iframe.style.height = `${calculatedDistance + window.innerHeight}px`;

        iframe.style.overflow = 'hidden';
        iframe.scrolling = "no";
    } else {
        iframe.style.height = '100%';
    }

    container.appendChild(iframe);

    // Flag, um doppelte Aufrufe zu verhindern
    let hasFinished = false;

    const finish = () => {
        if (hasFinished) return;
        hasFinished = true;
        iframe.remove();
        requestNextContent(current_url_index);
    };

    iframe.onload = async () => {
        if (hasFinished) return;
        const durationMs = duration * 1000;

        if (auto_scroll && calculatedDistance > 0) {
            // Wir nutzen die berechnete Distanz statt der Backend-Variable
            await smoothScrollIframe(iframe, calculatedDistance, durationMs);
        } else {
            await new Promise(r => window.setTimeout(r, durationMs));
        }
        finish();
    };

    // Fallback Timer (+2 Sek Puffer)
    window.setTimeout(finish, (duration * 1000) + 2000);
  }

  /**
   * Scrollt das Iframe basierend auf der berechneten Distanz

  function smoothScrollIframe(iframe, distance, durationMs) {
    return new Promise((resolve) => {
        const fps = 60;
        const totalFrames = (durationMs / 1000) * fps;

        // Da distance nun auf (Dauer * Speed) basiert,
        // ist pixelsPerFrame hier konstant (entspricht SCROLL_SPEED_PPS / 60).
        const pixelsPerFrame = distance / totalFrames;

        let currentFrame = 0;
        let currentY = 0;

        const scrollInterval = setInterval(() => {
            if (currentFrame >= totalFrames) {
                clearInterval(scrollInterval);
                resolve();
                return;
            }

            // Wir verschieben das Iframe-Element nach oben
            currentY -= pixelsPerFrame;
            iframe.style.transform = `translateY(${currentY}px)`;

            currentFrame++;
        }, 1000 / fps);
    });
  }
*/

    async function showUrl(url, duration, auto_scroll, current_url_index) {
      clearAllDisplays();
      hideAllContainers();

      const container = document.getElementById('iframe-container');
      container.innerHTML = '';
      container.style.display = 'block';
      container.style.overflow = 'hidden';
      container.style.position = 'relative';

      const iframe = document.createElement('iframe');

      /*if (auto_scroll) {
        iframe.src = /api/mediapc/urlproxy?mode=page&d=${encodeURIComponent(duration)}&url=${encodeURIComponent(url)}`;
      }
      else {
        iframe.src = url;
      }*/

      // zunächst immer proxien!
      iframe.src = `/api/mediapc/urlproxy?mode=page&d=${encodeURIComponent(duration)}&url=${encodeURIComponent(url)}`;

      iframe.style.position = 'absolute';
      iframe.style.top = '0';
      iframe.style.left = '0';
      iframe.style.width = '100%';
      iframe.style.height = '100%';
      iframe.style.border = 'none';
      iframe.scrolling = "no";

      container.appendChild(iframe);

      let hasFinished = false;
      const finish = () => {
        if (hasFinished) return;
        hasFinished = true;
        iframe.remove();
        requestNextContent(current_url_index);
      };

      iframe.onload = async () => {
        try {
          if (auto_scroll) {
            await smoothScrollInsideIframe(iframe, duration * 1000);
          } else {
            await new Promise(r => setTimeout(r, duration * 1000));
          }
        } catch (e) {
          console.warn("Auto-Scroll fehlgeschlagen:", e);
          await new Promise(r => setTimeout(r, duration * 1000));
        } finally {
          finish();
        }
      };
      setTimeout(finish, duration * 1000 + 2000);
    }

    function smoothScrollInsideIframe(iframe, durationMs) {
      return new Promise((resolve, reject) => {
        let doc, win;
        try {
          win = iframe.contentWindow;
          doc = iframe.contentDocument || win.document;
          // Cross-Origin -> wirft hier oder bei Zugriff auf scrollHeight
          const maxScroll =
            Math.max(0, (doc.documentElement.scrollHeight || doc.body.scrollHeight) - iframe.clientHeight);

          const start = performance.now();
          const step = (now) => {
            const t = Math.min(1, (now - start) / durationMs);
            const y = maxScroll * t;
            win.scrollTo(0, y);
            if (t < 1) requestAnimationFrame(step);
            else resolve();
          };
          requestAnimationFrame(step);
        } catch (err) {
          reject(err);
        }
      });
    }

    // Minimaler Fallback: bisheriges Translate (ohne Layout zu killen geht aber nur eingeschränkt)
    function fallbackTranslateMode(iframe, durationMs) {
      return new Promise((resolve) => setTimeout(resolve, durationMs));
    }

  function showHtml(url, duration, current_url_index, pgid, strLiveticker, int_aktuellerStand) {
    clearAllDisplays();
    hideAllContainers();

    const container = document.getElementById('iframe-container');
    container.style.display = 'block';

    let htmlUrl = '/api/mediapc/uploads?filename=';
    htmlUrl += encodeURIComponent(url) + '&pgid=' + encodeURIComponent(pgid) + '&as=' + encodeURIComponent(int_aktuellerStand);

    const iframe = document.createElement('iframe');
    iframe.src = htmlUrl;
    iframe.style.position = 'absolute';
    iframe.style.top = '0';
    iframe.style.left = '0';
    iframe.style.width = '100%';
    iframe.style.border = 'none';
    iframe.style.height = strLiveticker ? 'calc(100% - 50px)' : '100%';

    container.appendChild(iframe);

    // WICHTIG: Auch hier Schutz einbauen
    let hasFinished = false;
    setTimeout(() => {
        if (hasFinished) return;
        hasFinished = true;
        iframe.remove();
        requestNextContent(current_url_index);
    }, duration * 1000);
  }

  let currentImageIndex = 1;

  function showPicture(url, duration, current_url_index, pgid, strLiveticker, invokeNext = true) {
    clearAllDisplays();
    hideAllContainers();

    const container = document.getElementById('image-container');
    container.style.display = 'block';
    if (isTransitioning) return;
    isTransitioning = true;

    duration = parseFloat(duration);

    const nextImageIndex = currentImageIndex === 1 ? 2 : 1;
    const currentImg = document.getElementById('image' + currentImageIndex);
    const nextImg = document.getElementById('image' + nextImageIndex);

    const imageUrl = `/api/mediapc/uploads?filename=${encodeURIComponent(url)}&pgid=${encodeURIComponent(pgid)}`;
    nextImg.src = imageUrl;
    nextImg.style.height = '100%';

    nextImg.style.opacity = '1';
    currentImg.style.opacity = '0';

    setTimeout(() => {
      isTransitioning = false;
      currentImageIndex = nextImageIndex;
      if (invokeNext) requestNextContent(current_url_index);
    }, duration * 1000);
  }

  let currentVideoIndex = 1;
  function showVideo(url, duration, current_url_index, pgid, strLiveticker) {
    clearAllDisplays();
    hideAllContainers();

    const container = document.getElementById('video-container');
    container.style.display = 'block';
    if (isVideoTransitioning) return;
    isVideoTransitioning = true;

    duration = parseFloat(duration);

    const nextIndex = currentVideoIndex === 1 ? 2 : 1;
    const currentVideo = document.getElementById('video' + currentVideoIndex);
    const nextVideo = document.getElementById('video' + nextIndex);

    const videoUrl = `/api/mediapc/uploads?filename=${encodeURIComponent(url)}&pgid=${encodeURIComponent(pgid)}`;

    nextVideo.src = videoUrl;
    nextVideo.autoplay = true;
    nextVideo.muted = true;
    nextVideo.currentTime = 0;
    nextVideo.style.height = strLiveticker ? 'calc(100% - 50px)' : '100%';

    nextVideo.onloadeddata = () => {
      nextVideo.style.opacity = '1';
      currentVideo.style.opacity = '0';
    };

    setTimeout(() => {
      isVideoTransitioning = false;
      currentVideoIndex = nextIndex;
      requestNextContent(current_url_index);
    }, duration * 1000);
  }

  /* -----------------------------------------------------------
     Liveticker
  ----------------------------------------------------------- */
  function updateLiveticker(message) {
    const tickerContainer = document.querySelector('.ticker-container');
    const tickerTransition = document.getElementById('ticker-transition');
    const livetickerText = document.getElementById('livetickertext');

    const logoImg = `<img src="${logoUrl}" class="ticker-image">`;
    const replacedMessage = (message || '').replace(/pic_replace/g, logoImg);

    const repeatCount = 20;
    const fullMessage = replacedMessage.repeat(repeatCount);

    livetickerText.innerHTML = fullMessage;

    requestAnimationFrame(() => {
      const width = livetickerText.offsetWidth;
      const seconds = width / 100; // ~100px/s
      tickerTransition.style.animationDuration = `${seconds}s`;
    });

    tickerContainer.style.display = message ? 'block' : 'none';
  }
});
