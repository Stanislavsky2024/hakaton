(function () {
  'use strict';

  const list = document.getElementById('attestation-schedule');
  const API_URL = list.dataset.apiUrl;

  const badge = document.getElementById('semester-badge');
  const SEMESTER_API_URL = badge.dataset.apiUrl;

  const registerBtn = document.getElementById('register-btn');
  const ME_API_URL = registerBtn.dataset.apiUrl;

  // Все роли живут на одной объединённой странице с вкладками.
  const CABINET_PAGE = 'cabinet.html';

  async function loadSchedule() {
    setStatus('Загрузка…');

    try {
      const res = await fetch(API_URL, {
        headers: { 'Accept': 'application/json' }
      });

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }

      const weeks = await res.json();
      renderSchedule(weeks);
    } catch (err) {
      console.error(err);
      setStatus('Не удалось загрузить график', true);
    }
  }

  async function loadSemester() {
    try {
      const res = await fetch(SEMESTER_API_URL, {
        headers: { 'Accept': 'application/json' }
      });

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }

      const semester = await res.json();
      badge.textContent = `${semester.name} ${semester.year}`;
    } catch (err) {
      console.error(err);
      badge.hidden = true;
    }
  }

  async function handleRegisterClick(event) {
    event.preventDefault();

    try {
      const res = await Api.authFetch(ME_API_URL);

      if (res.status === 401 || res.status === 422 || res.status === 404) {
        window.location.href = 'login.html';
        return;
    }


      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }

      const user = await res.json();
      window.location.href = Api.normalizeRoles(user.roles).length ? CABINET_PAGE : 'login.html';
    } catch (err) {
      console.error(err);
      const note = document.querySelector('.cta-note');
      note.textContent = 'Не удалось связаться с сервером. Попробуйте позже.';
      note.classList.add('error');
    }
  }

  function renderSchedule(weeks) {
    list.innerHTML = '';

    if (!weeks.length) {
      setStatus('График пока не опубликован');
      return;
    }

    for (const week of weeks) {
      const li = document.createElement('li');

      const label = document.createElement('strong');
      label.textContent = `${week.week}-я неделя:`;

      li.appendChild(label);
      li.appendChild(document.createTextNode(` ${week.dates}`));
      list.appendChild(li);
    }
  }

  function setStatus(message, isError = false) {
    list.innerHTML = '';
    const li = document.createElement('li');
    li.textContent = message;
    if (isError) {
      li.classList.add('error');
    }
    list.appendChild(li);
  }

  registerBtn.addEventListener('click', handleRegisterClick);

  document.addEventListener('DOMContentLoaded', () => {
    loadSchedule();
    loadSemester();
  });
})();
