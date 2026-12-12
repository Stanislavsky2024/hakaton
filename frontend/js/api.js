(function () {
  'use strict';

  const ACCESS_TOKEN_KEY = 'access_token';
  const REFRESH_TOKEN_KEY = 'refresh_token';
  const REFRESH_API_URL = '/api/auth/refresh';

  let refreshPromise = null;

  function saveAccessToken(token) {
    localStorage.setItem(ACCESS_TOKEN_KEY, token);
  }

  function saveRefreshToken(token) {
    localStorage.setItem(REFRESH_TOKEN_KEY, token);
  }

  function getRefreshToken() {
    return localStorage.getItem(REFRESH_TOKEN_KEY);
  }

  function clearTokens() {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
  }

  function hasTokens() {
    return Boolean(localStorage.getItem(ACCESS_TOKEN_KEY) || getRefreshToken());
  }

  async function refreshAccessToken() {
    const refreshToken = getRefreshToken();
    if (!refreshToken) {
      return null;
    }

    const res = await fetch(REFRESH_API_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      body: JSON.stringify({ refresh_token: refreshToken })
    });

    if (!res.ok) {
      return null;
    }

    const data = await res.json();
    saveAccessToken(data.access_token);
    return data.access_token;
  }

  function refreshAccessTokenOnce() {
    if (!refreshPromise) {
      refreshPromise = refreshAccessToken().finally(() => {
        refreshPromise = null;
      });
    }
    return refreshPromise;
  }

  const WRONG_CURRENT_PASSWORD_MESSAGE = 'Неверный текущий пароль';

  // Бизнес-401 (неверный текущий пароль) не означает истечение токена:
  // refresh и повторный запрос привели бы к разлогину вместо показа ошибки.
  async function isWrongCurrentPassword(res) {
    try {
      const data = await res.clone().json();
      return Boolean(data && data.message === WRONG_CURRENT_PASSWORD_MESSAGE);
    } catch (err) {
      return false;
    }
  }

  async function authFetch(url, options = {}) {
    const headers = { 'Accept': 'application/json', ...options.headers };
    const accessToken = localStorage.getItem(ACCESS_TOKEN_KEY);
    if (accessToken) {
      headers['Authorization'] = `Bearer ${accessToken}`;
    }

    let res = await fetch(url, { ...options, headers });

    if (res.status === 401) {
      if (await isWrongCurrentPassword(res)) {
        return res;
      }
      const newToken = await refreshAccessTokenOnce();
      if (!newToken) {
        clearTokens();
        if (!window.location.pathname.endsWith('login.html')) {
          window.location.href = 'login.html';
        }
        return res;
      }

      headers['Authorization'] = `Bearer ${newToken}`;
      res = await fetch(url, { ...options, headers });
      // Бизнес-401 может проявиться только после refresh: истёкший токен на первом
      // ответе маскирует ошибку пароля (F2). Исключение то же, что и для первого ответа.
      if (res.status === 401 && !(await isWrongCurrentPassword(res))) {
        clearTokens();
        if (!window.location.pathname.endsWith('login.html')) {
          window.location.href = 'login.html';
        }
      }
    }

    return res;
  }

  // Контракт API (api_docs.html) — только массив roles; прочие формы игнорируются.
  function normalizeRoles(roles) {
    return Array.isArray(roles) ? roles.filter((role) => typeof role === 'string' && role) : [];
  }

  window.Api = { authFetch, saveAccessToken, saveRefreshToken, getRefreshToken, clearTokens, hasTokens, normalizeRoles };
})();
