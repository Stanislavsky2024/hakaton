(function () {
  'use strict';

  const list = document.getElementById('attestation-schedule');
  const API_URL = list.dataset.apiUrl;

  const badge = document.getElementById('semester-badge');
  const SEMESTER_API_URL = badge.dataset.apiUrl;

  const registerBtn = document.getElementById('register-btn');
  const ME_API_URL = registerBtn.dataset.apiUrl;

  const ROLE_PAGES = {
    student: 'student.html',
    teacher: 'teacher.html',
    dean: 'dean.html'
  };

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
    }
  }

  async function handleRegisterClick(event) {
    event.preventDefault();

    try {
      const res = await fetch(ME_API_URL, {
        headers: { 'Accept': 'application/json' }
      });

      if (res.status === 401) {
        window.location.href = 'sign-in.html';
        return;
      }

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }

      const user = await res.json();
      window.location.href = ROLE_PAGES[user.role] || 'sign-in.html';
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
