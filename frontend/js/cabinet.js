(function () {
  'use strict';

  const ROLE_ORDER = ['student', 'teacher', 'admin'];
  const ROLE_LABELS = {
    student: 'Студент',
    teacher: 'Преподаватель',
    admin: 'Сотрудник деканата'
  };

  // Список ролей из ответа API (массив roles или строка role) -> известные роли
  // в фиксированном порядке вкладок; незнакомые роли игнорируются.
  function knownRoles(roles) {
    const list = Api.normalizeRoles(roles);
    return ROLE_ORDER.filter((role) => list.includes(role));
  }

  function formatInfoList(value) {
    return Array.isArray(value) ? value.filter((item) => typeof item === 'string' && item).join(', ') : '';
  }

  function roleSubtitle(role, user) {
    if (role === 'student') {
      const group = user.student_info && user.student_info.group_name;
      return group ? `Студент • Группа ${group}` : 'Студент';
    }
    if (role === 'teacher' || role === 'admin') {
      // Контракт: teacher_info (teacher) и admin_info (admin) идентичны — speciality/position массивы строк.
      const info = role === 'teacher' ? user.teacher_info : user.admin_info;
      const details = [
        formatInfoList(info && info.speciality),
        formatInfoList(info && info.position)
      ].filter(Boolean).join(' • ');
      return details ? `${ROLE_LABELS[role]} • ${details}` : ROLE_LABELS[role];
    }
    return '';
  }

  window.CabinetUtils = { knownRoles, roleSubtitle, ROLE_LABELS, ROLE_ORDER };

  const userNameEl = document.getElementById('user-name');
  if (!userNameEl) {
    return;
  }

  const userRoleEl = document.getElementById('user-role');
  const roleTabsEl = document.getElementById('role-tabs');
  const logoutBtn = document.getElementById('logout-btn');
  const changePasswordBtn = document.getElementById('change-password-btn');
  const passwordModal = document.getElementById('password-modal');
  const passwordForm = document.getElementById('password-form');
  const passwordMessage = document.getElementById('password-message');

  const NETWORK_ERROR = 'Не удалось связаться с сервером. Попробуйте позже.';

  const sections = {
    student: document.getElementById('role-student'),
    teacher: document.getElementById('role-teacher'),
    admin: document.getElementById('role-admin')
  };
  const sectionModules = {
    student: () => window.StudentSection,
    teacher: () => window.TeacherSection,
    admin: () => window.AdminSection
  };
  const initializedSections = new Set();
  let currentUser = null;
  let activeRole = null;

  function showMessage(el, message, isError = true) {
    el.textContent = message;
    el.classList.toggle('error', isError);
    el.classList.toggle('success', !isError);
    el.hidden = false;
  }

  function hideMessage(el) {
    el.textContent = '';
    el.classList.remove('error', 'success');
    el.hidden = true;
  }

  // A12: базовая a11y-обвязка модального окна — фокус при открытии, возврат фокуса,
  // блокировка прокрутки, Escape только для открытого окна, автозакрытие после успеха.
  let lastFocusedEl = null;
  let successCloseTimer = null;

  function openPasswordModal() {
    hideMessage(passwordMessage);
    clearTimeout(successCloseTimer);
    lastFocusedEl = document.activeElement;
    passwordModal.hidden = false;
    document.body.style.overflow = 'hidden';
    passwordForm.elements.old_password.focus();
  }

  function closePasswordModal() {
    if (passwordModal.hidden) {
      return;
    }
    passwordModal.hidden = true;
    document.body.style.overflow = '';
    if (lastFocusedEl && typeof lastFocusedEl.focus === 'function') {
      lastFocusedEl.focus();
    }
  }

  function activateRole(role) {
    activeRole = role;

    for (const key of ROLE_ORDER) {
      if (sections[key]) {
        sections[key].classList.toggle('active', key === role);
      }
    }

    if (roleTabsEl) {
      roleTabsEl.querySelectorAll('.role-tab-btn').forEach((btn) => {
        btn.classList.toggle('active', btn.dataset.role === role);
      });
    }

    userRoleEl.textContent = roleSubtitle(role, currentUser);

    if (!initializedSections.has(role)) {
      const module = sectionModules[role]();
      if (module) {
        initializedSections.add(role);
        module.init(sections[role] || document);
      }
    }
  }

  function renderRoleTabs(roles) {
    if (!roleTabsEl) {
      return;
    }
    roleTabsEl.textContent = '';
    // Единственная роль — вкладка не нужна.
    if (roles.length <= 1) {
      roleTabsEl.hidden = true;
      return;
    }
    roleTabsEl.hidden = false;
    for (const role of roles) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'role-tab-btn';
      btn.dataset.role = role;
      btn.textContent = ROLE_LABELS[role];
      btn.addEventListener('click', () => {
        if (role !== activeRole) {
          activateRole(role);
        }
      });
      roleTabsEl.appendChild(btn);
    }
  }

  async function loadProfile() {
    try {
      const res = await Api.authFetch('/api/me');
      if (res.status === 401) {
        window.location.href = 'login.html';
        return;
      }
      if (!res.ok) {
        userRoleEl.textContent = `Не удалось загрузить профиль (HTTP ${res.status})`;
        return;
      }
      currentUser = await res.json();
      userNameEl.textContent = StudentUtils.formatFio(currentUser);

      const roles = knownRoles(currentUser.roles);
      if (!roles.length) {
        window.location.href = 'index.html';
        return;
      }
      renderRoleTabs(roles);
      activateRole(roles[0]);
    } catch (err) {
      console.error(err);
      userRoleEl.textContent = NETWORK_ERROR;
    }
  }

  async function loadSemester() {
    const badges = document.querySelectorAll('[data-semester-badge]');
    try {
      const res = await fetch('/api/current-semester', { headers: { 'Accept': 'application/json' } });
      if (!res.ok) {
        badges.forEach((el) => { el.hidden = true; });
        return;
      }
      const semester = await res.json();
      badges.forEach((el) => {
        el.textContent = `${semester.name} ${semester.year}`;
      });
    } catch (err) {
      console.error(err);
      badges.forEach((el) => { el.hidden = true; });
    }
  }

  async function handleLogout() {
    try {
      await Api.authFetch('/api/auth/logout', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: Api.getRefreshToken() })
      });
    } catch (err) {
      console.error(err);
    }
    Api.clearTokens();
    window.location.href = 'login.html';
  }

  async function handleChangePassword(event) {
    event.preventDefault();
    hideMessage(passwordMessage);

    const newPassword = passwordForm.elements.new_password.value;
    if (newPassword !== passwordForm.elements.new_password_confirm.value) {
      showMessage(passwordMessage, 'Пароли не совпадают');
      return;
    }

    const submitBtn = passwordForm.querySelector('.modal-submit');
    submitBtn.disabled = true;

    try {
      const res = await Api.authFetch('/api/auth/change-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          old_password: passwordForm.elements.old_password.value,
          new_password: newPassword
        })
      });

      let data = null;
      try {
        data = await res.json();
      } catch (err) {
        console.error(err);
      }

      if (!res.ok) {
        showMessage(passwordMessage, (data && data.message) || `Ошибка HTTP ${res.status}`);
        return;
      }

      showMessage(passwordMessage, (data && data.message) || 'Пароль успешно изменен', false);
      passwordForm.reset();
      successCloseTimer = setTimeout(closePasswordModal, 1500);
    } catch (err) {
      console.error(err);
      showMessage(passwordMessage, NETWORK_ERROR);
    } finally {
      submitBtn.disabled = false;
    }
  }

  logoutBtn.addEventListener('click', handleLogout);

  changePasswordBtn.addEventListener('click', openPasswordModal);

  document.getElementById('password-close').addEventListener('click', closePasswordModal);

  passwordModal.addEventListener('click', (event) => {
    if (event.target === passwordModal) {
      closePasswordModal();
    }
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !passwordModal.hidden) {
      closePasswordModal();
    }
  });

  // Фокус-ловушка: Tab не уходит за пределы открытого модального окна.
  passwordModal.addEventListener('keydown', (event) => {
    if (event.key !== 'Tab') {
      return;
    }
    const focusable = Array.from(passwordModal.querySelectorAll('input, button'));
    if (!focusable.length) {
      return;
    }
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });

  passwordForm.addEventListener('submit', handleChangePassword);

  loadProfile();
  loadSemester();
})();
