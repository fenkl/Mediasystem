// Zentraler API-Prefix. In Dev proxyt Vite /api -> Flask.

// UNGENUTZT!!! KANN EIGENTLICH WEG!!!

const API_BASE = '/api';

function rewritePath(url) {
  let u = url;
  u = u.replace(/^\/admin\/api\/v1\b/, `${API_BASE}/admin`);
  u = u.replace(/^\/mediapc\/api\/v1\b/, `${API_BASE}/mediapc`);
  u = u.replace(/^\/admin(?!\/assets|\/static)\b/, `${API_BASE}/admin`);
  return u;
}

// "jQuery-ähnliches" Ajax über fetch
const ajax = async (opts = {}) => {
  try {
    const method = (opts.type || opts.method || 'GET').toUpperCase();
    const headers = new Headers(opts.headers || {});
    let body = opts.data;

    if (body && !(body instanceof FormData) && typeof body !== 'string') {
      if (!headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
      body = JSON.stringify(body);
    }

    const url = rewritePath(opts.url);
    const res = await fetch(url, {
      method,
      headers,
      body,
      credentials: 'include',   // Session-Cookie mitschicken
      redirect: 'follow'
    });

    if (res.status === 401 || res.status === 403) {
      window.location.href = '/src/admin/login.html';
      return;
    }

    const ct = res.headers.get('content-type') || '';
    const isJson = ct.includes('application/json');
    const payload = isJson ? await res.json() : await res.text();

    const jqXHR = {
      status: res.status,
      responseJSON: isJson ? payload : null,
      responseText: isJson ? null : payload
    };

    if (res.ok) {
      opts.success && opts.success(payload, res.statusText || 'success', jqXHR);
    } else {
      const errMsg = isJson ? (payload?.error || payload?.message || 'error') : payload;
      opts.error && opts.error(jqXHR, 'error', errMsg);
    }
  } catch (err) {
    const jqXHR = { status: 0, responseJSON: { error: err?.message || 'network_error' } };
    opts.error && opts.error(jqXHR, 'error', err?.message);
  }
};

// jQuery vorhanden? Dann überschreiben, sonst Minimal-$ bereitstellen.
if (window.$) {
  window.$.ajax = ajax;
} else {
  window.$ = { ajax };
}

// optional für Debug
window.ajax = ajax;
