export function checkForLoginRedirect(data, xhr) {
  try {
    const onLoginPage =
      location.pathname.endsWith('/src/admin/login.html') ||
      location.pathname.endsWith('/admin/login.html');
    if (onLoginPage) return false;

    const status = xhr?.status ?? 0;
    if (status === 401 || status === 403) {
      redirectToLogin();
      return true;
    }

    const ct = (xhr?.getResponseHeader ? (xhr.getResponseHeader('Content-Type') || '') : '').toLowerCase();
    const isHtml = ct.includes('text/html');
    const body =
      typeof data === 'string' ? data :
      (xhr?.responseText && typeof xhr.responseText === 'string' ? xhr.responseText : '');

    if (isHtml && (/<form[^>]+id=["']loginForm["']/i.test(body) || /<h2[^>]*>\s*Login/i.test(body))) {
      redirectToLogin();
      return true;
    }
  } catch {
    redirectToLogin();
    return true;
  }
  return false;
}