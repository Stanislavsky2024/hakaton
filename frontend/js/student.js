(function () {
  'use strict';

  function gradePill(grade) {
    if (grade === null || grade === undefined || grade === '') {
      return { text: '—', className: 'grade-none' };
    }
    const normalized = String(grade).toLowerCase().replace('ё', 'е');
    if (normalized === 'зачет') {
      return { text: 'зачёт', className: 'grade-5' };
    }
    if (normalized === 'незачет') {
      return { text: 'незачёт', className: 'grade-2' };
    }
    const num = Number(grade);
    if (Number.isInteger(num) && num >= 1 && num <= 5) {
      return { text: String(num), className: `grade-${num}` };
    }
    return { text: String(grade), className: 'grade-none' };
  }

  function scholarshipStatus(status) {
    if (status === 'assigned') {
      return { text: 'Назначена', className: 'grade-5' };
    }
    if (status === 'not_assigned') {
      return { text: 'Не назначена', className: 'grade-none' };
    }
    if (status === 'pending') {
      return { text: 'На рассмотрении', className: 'grade-none' };
    }
    return { text: String(status), className: 'grade-none' };
  }

  function sortWeeks(weeks) {
    return [...weeks].sort((a, b) => (b.year - a.year) || (b.test_week_num - a.test_week_num));
  }

  function formatMoney(amount) {
    return `${new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 2 }).format(amount)} ₽`;
  }

  function formatFio(user) {
    return [user.last_name, user.first_name, user.middle_name].filter(Boolean).join(' ') || 'Пользователь';
  }

  window.StudentUtils = { gradePill, scholarshipStatus, sortWeeks, formatMoney, formatFio };

  // Секция студента объединённого кабинета. root — контейнер секции
  // (или document на одностраничном демо без секций).
  function initStudentSection(root) {
    const byId = (id) => (root.getElementById ? root.getElementById(id) : root.querySelector(`#${id}`));

    const weekSelect = byId('week-select');
    if (!weekSelect) {
      return;
    }

    const gradesBody = byId('student-grades-body');
    const gradesStatus = byId('grades-status');
    const scholarshipBody = byId('scholarship-body');
    const scholarshipStatusEl = byId('scholarship-status');
    const scholarshipAmountEl = byId('scholarship-amount');

    const NETWORK_ERROR = 'Не удалось связаться с сервером. Попробуйте позже.';
    const GRADES_CACHE_TTL_MS = 60 * 1000;
    const gradesCache = new Map();
    let weeks = [];
    let gradesSeq = 0;

    function setStatus(el, text) {
      el.textContent = text;
      el.hidden = false;
    }

    function hideStatus(el) {
      el.textContent = '';
      el.hidden = true;
    }

    function makePill(info) {
      const span = document.createElement('span');
      span.className = `grade-pill ${info.className}`;
      span.textContent = info.text;
      return span;
    }

    function makeCell(text, strong = false) {
      const td = document.createElement('td');
      if (strong) {
        const b = document.createElement('strong');
        b.textContent = text;
        td.appendChild(b);
      } else {
        td.textContent = text;
      }
      return td;
    }

    function makePillCell(info) {
      const td = document.createElement('td');
      td.appendChild(makePill(info));
      return td;
    }

    function renderGradesTable(grades) {
      gradesBody.textContent = '';
      for (const item of grades) {
        const tr = document.createElement('tr');
        tr.append(
          makeCell(item.subject_name, true),
          makeCell(item.teacher_name || ''),
          makeCell(item.category || ''),
          makePillCell(gradePill(item.grade))
        );
        gradesBody.appendChild(tr);
      }
    }

    async function loadGrades(key) {
      const week = weeks.find((w) => `${w.year}-${w.test_week_num}` === key);
      if (!week) {
        return;
      }
      const seq = ++gradesSeq;
      const cached = gradesCache.get(key);
      if (cached && Date.now() - cached.fetchedAt < GRADES_CACHE_TTL_MS) {
        hideStatus(gradesStatus);
        renderGradesTable(cached.grades);
        return;
      }

      gradesBody.textContent = '';
      setStatus(gradesStatus, 'Загрузка…');
      try {
        const res = await Api.authFetch(`/api/students/me/grades?year=${week.year}&test_week_num=${week.test_week_num}`);
        if (seq !== gradesSeq) {
          return;
        }
        if (res.status === 401) {
          window.location.href = 'login.html';
          return;
        }
        if (!res.ok) {
          setStatus(gradesStatus, `Не удалось загрузить оценки (HTTP ${res.status})`);
          return;
        }
        const data = await res.json();
        if (seq !== gradesSeq) {
          return;
        }
        const grades = data || [];
        gradesCache.set(key, { grades, fetchedAt: Date.now() });
        if (!grades.length) {
          setStatus(gradesStatus, 'Нет данных об оценках за эту неделю');
          return;
        }
        hideStatus(gradesStatus);
        renderGradesTable(grades);
      } catch (err) {
        console.error(err);
        if (seq === gradesSeq) {
          setStatus(gradesStatus, NETWORK_ERROR);
        }
      }
    }

    function renderWeekOptions(list) {
      weekSelect.textContent = '';
      for (const week of list) {
        const option = document.createElement('option');
        option.value = `${week.year}-${week.test_week_num}`;
        option.textContent = week.label;
        weekSelect.appendChild(option);
      }
    }

    async function loadWeeks() {
      try {
        const res = await Api.authFetch('/api/students/me/weeks');
        if (res.status === 401) {
          window.location.href = 'login.html';
          return;
        }
        if (!res.ok) {
          setStatus(gradesStatus, `Не удалось загрузить список недель (HTTP ${res.status})`);
          return;
        }
        const data = await res.json();
        if (!Array.isArray(data)) {
          console.error('/api/students/me/weeks: ожидался массив недель, получено:', data);
          setStatus(gradesStatus, 'Некорректный ответ сервера');
          return;
        }
        weeks = sortWeeks(data);
        if (!weeks.length) {
          setStatus(gradesStatus, 'Нет доступных контрольных недель');
          return;
        }
        renderWeekOptions(weeks);
        weekSelect.value = `${weeks[0].year}-${weeks[0].test_week_num}`;
        loadGrades(weekSelect.value);
      } catch (err) {
        console.error(err);
        setStatus(gradesStatus, NETWORK_ERROR);
      }
    }

    function renderScholarship(data) {
      scholarshipAmountEl.textContent = formatMoney(data.total_expected_amount);
      scholarshipBody.textContent = '';
      for (const item of data.items || []) {
        const tr = document.createElement('tr');
        tr.append(
          makeCell(item.category, true),
          makeCell(item.reason || ''),
          makePillCell(scholarshipStatus(item.status)),
          makeCell(formatMoney(item.amount), true)
        );
        scholarshipBody.appendChild(tr);
      }
    }

    async function loadScholarship() {
      try {
        const res = await Api.authFetch('/api/students/me/scholarships');
        if (res.status === 401) {
          window.location.href = 'login.html';
          return;
        }
        if (!res.ok) {
          setStatus(scholarshipStatusEl, `Не удалось загрузить стипендию (HTTP ${res.status})`);
          return;
        }
        hideStatus(scholarshipStatusEl);
        renderScholarship(await res.json());
      } catch (err) {
        console.error(err);
        setStatus(scholarshipStatusEl, NETWORK_ERROR);
      }
    }

    root.querySelectorAll('.tab-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        root.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
        root.querySelectorAll('.tab-content').forEach((c) => c.classList.remove('active'));
        btn.classList.add('active');
        byId(btn.dataset.tab).classList.add('active');
      });
    });

    weekSelect.addEventListener('change', () => loadGrades(weekSelect.value));

    loadWeeks();
    loadScholarship();
  }

  window.StudentSection = { init: initStudentSection };
})();
