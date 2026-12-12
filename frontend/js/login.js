(function () {
  'use strict';

  const loginForm = document.getElementById('login-form');
  const registerForm = document.getElementById('register-form');
  const verifyForm = document.getElementById('verify-form');
  const resendBtn = document.getElementById('resend-code');
  const resetForm = document.getElementById('reset-form');
  const resetConfirmForm = document.getElementById('reset-confirm-form');
  const resetResendBtn = document.getElementById('reset-resend');

  const tabLogin = document.getElementById('tab-login');
  const tabRegister = document.getElementById('tab-register');

  const LOGIN_API_URL = loginForm.dataset.apiUrl;
  const REGISTER_API_URL = registerForm.dataset.apiUrl;
  const VERIFY_API_URL = verifyForm.dataset.apiUrl;
  const RESET_API_URL = resetForm.dataset.apiUrl;
  const ME_API_URL = '/api/me';

  // Все роли живут на одной объединённой странице с вкладками.
  const CABINET_PAGE = 'cabinet.html';

  const NETWORK_ERROR = 'Не удалось связаться с сервером. Попробуйте позже.';

  // Кулдаун повторной отправки кода — только на клиенте (см. frontend_warnings.md в корне проекта).
  // Дедлайн хранится в localStorage, чтобы таймер переживал перезагрузку страницы.
  const RESEND_COOLDOWN_MS = 60 * 1000;
  const RESEND_COOLDOWN_STORAGE_KEYS = new Map([
    [resendBtn, 'resend_cooldown_verify'],
    [resetResendBtn, 'resend_cooldown_reset']
  ]);
  const resendCooldownUntil = new Map();
  const resendTimers = new Map();
  const resendBaseText = new Map();

  function resendCooldownLeft(btn) {
    return Math.max(0, (resendCooldownUntil.get(btn) || 0) - Date.now());
  }

  function armResendCooldown(btn, until) {
    if (!resendBaseText.has(btn)) {
      resendBaseText.set(btn, btn.textContent);
    }
    resendCooldownUntil.set(btn, until);
    localStorage.setItem(RESEND_COOLDOWN_STORAGE_KEYS.get(btn), String(until));
    clearInterval(resendTimers.get(btn));
    const tick = () => {
      const leftMs = resendCooldownLeft(btn);
      if (leftMs <= 0) {
        clearInterval(resendTimers.get(btn));
        resendTimers.delete(btn);
        localStorage.removeItem(RESEND_COOLDOWN_STORAGE_KEYS.get(btn));
        btn.disabled = false;
        btn.textContent = resendBaseText.get(btn);
        return;
      }
      btn.disabled = true;
      btn.textContent = `${resendBaseText.get(btn)} (${Math.ceil(leftMs / 1000)} с)`;
    };
    tick();
    resendTimers.set(btn, setInterval(tick, 1000));
  }

  function startResendCooldown(btn) {
    armResendCooldown(btn, Date.now() + RESEND_COOLDOWN_MS);
  }

  function resumeResendCooldown(btn) {
    const key = RESEND_COOLDOWN_STORAGE_KEYS.get(btn);
    const until = Number(localStorage.getItem(key) || 0);
    if (until > Date.now()) {
      armResendCooldown(btn, until);
    } else if (until) {
      localStorage.removeItem(key);
    }
  }

  function releaseResendButton(btn) {
    btn.disabled = resendCooldownLeft(btn) > 0;
  }

  let pendingLogin = '';
  let pendingResetLogin = '';
  let pendingResetTempToken = '';

  async function postJson(url, body) {
    const res = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      body: JSON.stringify(body)
    });

    let data = null;
    try {
      data = await res.json();
    } catch (err) {
      console.error(err);
    }

    return { res, data };
  }

  function redirectByRoles(roles) {
    // Успешная авторизация — verify-состояние (temp_token/verify_login) больше не нужно.
    clearVerifyState();
    window.location.href = CABINET_PAGE;
  }

  function showMessage(id, message, isError = true) {
    const el = document.getElementById(id);
    el.textContent = message;
    el.classList.toggle('error', isError);
    el.hidden = false;
  }

  function hideMessage(id) {
    const el = document.getElementById(id);
    el.textContent = '';
    el.classList.remove('error');
    el.hidden = true;
  }

  function errorMessage(res, data) {
    if (data && data.message) {
      const details = Array.isArray(data.details)
        ? data.details.map((d) => d.issue).filter(Boolean).join('; ')
        : '';
      return details ? `${data.message}: ${details}` : data.message;
    }
    return `Ошибка HTTP ${res.status}`;
  }

  function clearVerifyState() {
    localStorage.removeItem('temp_token');
    localStorage.removeItem('verify_login');
  }

  function switchMode(mode) {
    const isLogin = mode === 'login';
    tabLogin.classList.toggle('active', isLogin);
    tabRegister.classList.toggle('active', !isLogin);
    loginForm.hidden = !isLogin;
    registerForm.hidden = isLogin;
    verifyForm.hidden = true;
    resetForm.hidden = true;
    resetConfirmForm.hidden = true;
    clearVerifyState();
    pendingLogin = '';
    hideMessage('login-message');
    hideMessage('register-message');
    hideMessage('verify-error');
    hideMessage('reset-message');
    hideMessage('reset-confirm-error');
  }

  // Перезагрузка на шаге подтверждения e-mail: восстанавливаем форму из localStorage.
  function restoreVerifyState() {
    const tempToken = localStorage.getItem('temp_token');
    const login = localStorage.getItem('verify_login');
    if (!tempToken || !login) {
      clearVerifyState();
      return;
    }
    pendingLogin = login;
    registerForm.elements.login.value = login;
    document.getElementById('verify-email').textContent = login;
    tabLogin.classList.toggle('active', false);
    tabRegister.classList.toggle('active', true);
    loginForm.hidden = true;
    registerForm.hidden = true;
    verifyForm.hidden = false;
  }

  async function handleLogin(event) {
    event.preventDefault();
    hideMessage('login-message');

    const submitBtn = loginForm.querySelector('.auth-submit');
    submitBtn.disabled = true;

    try {
      const { res, data } = await postJson(LOGIN_API_URL, {
        login: loginForm.elements.login.value.trim(),
        password: loginForm.elements.password.value
      });

      if (!res.ok) {
        showMessage('login-message', errorMessage(res, data));
        return;
      }

      Api.saveAccessToken(data.access_token);
      Api.saveRefreshToken(data.refresh_token);
      redirectByRoles(data.roles);
    } catch (err) {
      console.error(err);
      showMessage('login-message', NETWORK_ERROR);
    } finally {
      submitBtn.disabled = false;
    }
  }

  async function handleRegister(event) {
    event.preventDefault();
    // при повторной отправке кода форма регистрации скрыта — ошибки показываем в форме верификации
    const messageId = verifyForm.hidden ? 'register-message' : 'verify-error';
    hideMessage(messageId);

    if (registerForm.elements.password.value !== registerForm.elements.password_confirm.value) {
      showMessage(messageId, 'Пароли не совпадают');
      return;
    }

    // Пароль живёт только в памяти страницы (поле формы): после перезагрузки
    // повторная отправка кода требует ввести пароль заново.
    if (!registerForm.elements.password.value) {
      const login = pendingLogin || registerForm.elements.login.value.trim();
      switchMode('register');
      registerForm.elements.login.value = login;
      showMessage('register-message', 'Для повторной отправки кода введите пароль заново');
      return;
    }

    const submitBtn = registerForm.querySelector('.auth-submit');
    submitBtn.disabled = true;
    resendBtn.disabled = true;

    try {
      startResendCooldown(resendBtn);
      const { res, data } = await postJson(REGISTER_API_URL, {
        login: registerForm.elements.login.value.trim(),
        password: registerForm.elements.password.value
      });

      if (!res.ok) {
        showMessage(messageId, errorMessage(res, data));
        return;
      }

      localStorage.setItem('temp_token', data.temp_token);
      pendingLogin = registerForm.elements.login.value.trim();
      localStorage.setItem('verify_login', pendingLogin);
      document.getElementById('verify-email').textContent = pendingLogin;
      registerForm.hidden = true;
      verifyForm.hidden = false;
      hideMessage('verify-error');
    } catch (err) {
      console.error(err);
      showMessage(messageId, NETWORK_ERROR);
    } finally {
      submitBtn.disabled = false;
      releaseResendButton(resendBtn);
    }
  }

  async function handleVerify(event) {
    event.preventDefault();
    hideMessage('verify-error');

    const tempToken = localStorage.getItem('temp_token');
    if (!tempToken || !pendingLogin) {
      clearVerifyState();
      switchMode('register');
      showMessage('register-message', 'Данные подтверждения устарели. Зарегистрируйтесь заново');
      return;
    }

    const submitBtn = verifyForm.querySelector('.auth-submit');
    submitBtn.disabled = true;

    try {
      const { res, data } = await postJson(VERIFY_API_URL, {
        login: pendingLogin,
        temp_token: tempToken,
        verify_code: verifyForm.elements.verify_code.value.trim()
      });

      if (!res.ok) {
        showMessage('verify-error', errorMessage(res, data));
        if (res.status === 409) {
          clearVerifyState();
        }
        return;
      }

      clearVerifyState();
      Api.saveAccessToken(data.access_token);
      Api.saveRefreshToken(data.refresh_token);
      redirectByRoles(data.roles);
    } catch (err) {
      console.error(err);
      showMessage('verify-error', NETWORK_ERROR);
    } finally {
      submitBtn.disabled = false;
    }
  }

  function showResetRequest() {
    loginForm.hidden = true;
    registerForm.hidden = true;
    verifyForm.hidden = true;
    resetConfirmForm.hidden = true;
    resetForm.hidden = false;
    hideMessage('reset-message');
  }

  async function handleResetRequest(event) {
    event.preventDefault();
    hideMessage('reset-message');

    const submitBtn = resetForm.querySelector('.auth-submit');
    submitBtn.disabled = true;

    try {
      const login = resetForm.elements.login.value.trim();
      const { res, data } = await postJson(RESET_API_URL, { login });

      if (!res.ok) {
        showMessage('reset-message', errorMessage(res, data));
        return;
      }

      pendingResetLogin = login;
      pendingResetTempToken = data.temp_token;
      document.getElementById('reset-email').textContent = login;
      resetForm.hidden = true;
      resetConfirmForm.hidden = false;
      startResendCooldown(resetResendBtn);
      hideMessage('reset-confirm-error');
    } catch (err) {
      console.error(err);
      showMessage('reset-message', NETWORK_ERROR);
    } finally {
      submitBtn.disabled = false;
    }
  }

  async function handleResetConfirm(event) {
    event.preventDefault();
    hideMessage('reset-confirm-error');

    if (!pendingResetLogin || !pendingResetTempToken) {
      const login = pendingResetLogin;
      pendingResetLogin = '';
      showResetRequest();
      resetForm.elements.login.value = login;
      showMessage('reset-message', 'Данные сброса устарели. Запросите код заново');
      return;
    }

    const newPassword = resetConfirmForm.elements.new_password.value;
    if (newPassword !== resetConfirmForm.elements.new_password_confirm.value) {
      showMessage('reset-confirm-error', 'Пароли не совпадают');
      return;
    }

    const submitBtn = resetConfirmForm.querySelector('.auth-submit');
    submitBtn.disabled = true;

    try {
      const { res, data } = await postJson(RESET_API_URL, {
        login: pendingResetLogin,
        temp_token: pendingResetTempToken,
        reset_code: resetConfirmForm.elements.reset_code.value.trim(),
        new_password: newPassword
      });

      if (!res.ok) {
        showMessage('reset-confirm-error', errorMessage(res, data));
        return;
      }

      const login = pendingResetLogin;
      pendingResetLogin = '';
      pendingResetTempToken = '';
      resetForm.reset();
      resetConfirmForm.reset();
      switchMode('login');
      loginForm.elements.login.value = login;
      showMessage('login-message', (data && data.message) || 'Пароль изменён. Войдите с новым паролем.', false);
    } catch (err) {
      console.error(err);
      showMessage('reset-confirm-error', NETWORK_ERROR);
    } finally {
      submitBtn.disabled = false;
    }
  }

  async function handleResetResend() {
    hideMessage('reset-confirm-error');
    resetResendBtn.disabled = true;

    try {
      startResendCooldown(resetResendBtn);
      const { res, data } = await postJson(RESET_API_URL, { login: pendingResetLogin });

      if (!res.ok) {
        showMessage('reset-confirm-error', errorMessage(res, data));
        return;
      }

      pendingResetTempToken = data.temp_token;
    } catch (err) {
      console.error(err);
      showMessage('reset-confirm-error', NETWORK_ERROR);
    } finally {
      releaseResendButton(resetResendBtn);
    }
  }

  function backToLogin() {
    pendingResetLogin = '';
    pendingResetTempToken = '';
    switchMode('login');
  }

  async function redirectIfLoggedIn() {
    if (!Api.hasTokens()) {
      return;
    }

    try {
      const res = await Api.authFetch(ME_API_URL);
      if (res.ok) {
        const user = await res.json();
        redirectByRoles(user.roles);
      }
    } catch (err) {
      console.error(err);
    }
  }

  tabLogin.addEventListener('click', () => switchMode('login'));
  tabRegister.addEventListener('click', () => switchMode('register'));

  loginForm.addEventListener('submit', handleLogin);
  registerForm.addEventListener('submit', handleRegister);
  verifyForm.addEventListener('submit', handleVerify);
  resendBtn.addEventListener('click', (event) => {
    if (resendCooldownLeft(resendBtn) > 0) {
      return;
    }
    return handleRegister(event);
  });

  document.getElementById('forgot-password').addEventListener('click', showResetRequest);
  resetForm.addEventListener('submit', handleResetRequest);
  resetConfirmForm.addEventListener('submit', handleResetConfirm);
  resetResendBtn.addEventListener('click', (event) => {
    if (resendCooldownLeft(resetResendBtn) > 0) {
      return;
    }
    return handleResetResend(event);
  });
  document.getElementById('reset-back').addEventListener('click', backToLogin);
  document.getElementById('reset-confirm-back').addEventListener('click', backToLogin);

  restoreVerifyState();
  resumeResendCooldown(resendBtn);
  resumeResendCooldown(resetResendBtn);
  redirectIfLoggedIn();
})();
