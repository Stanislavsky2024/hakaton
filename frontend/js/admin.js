(function () {
  'use strict';

  // Секция деканата объединённого кабинета. Контракт — api_docs.html, раздел 5.
  const NETWORK_ERROR = 'Не удалось связаться с сервером. Попробуйте позже.';

  function errorMessage(data, status) {
    return (data && data.message) || `Ошибка HTTP ${status}`;
  }

  function filenameFromDisposition(header) {
    const utf8 = /filename\*=UTF-8''([^;]+)/i.exec(header || '');
    if (utf8) {
      try {
        return decodeURIComponent(utf8[1]);
      } catch (err) {
        console.error(err);
      }
    }
    const match = /filename="?([^";]+)"?/.exec(header || '');
    return match ? match[1] : null;
  }

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function initAdminSection(root) {
    const byId = (id) => (root.getElementById ? root.getElementById(id) : root.querySelector(`#${id}`));

    const weekSelect = byId('admin-week-select');
    if (!weekSelect) {
      return;
    }

    const facultyFilter = byId('admin-faculty-filter');
    const courseFilter = byId('admin-course-filter');
    const groupFilter = byId('admin-group-filter');
    const downloadBtn = byId('download-excel-btn');
    const previewBody = byId('admin-preview-body');
    const statusEl = byId('admin-status');
    const summaryBadge = byId('summary-badge');
    const toast = document.getElementById('toast');

    let semester = null;
    let schedule = [];
    let rows = [];
    let resultsSeq = 0;
    let toastTimer = null;

    function showToast(text) {
      clearTimeout(toastTimer);
      toast.textContent = text;
      toast.classList.add('show');
      toastTimer = setTimeout(() => toast.classList.remove('show'), 2800);
    }

    function setStatus(text) {
      statusEl.textContent = text;
      statusEl.hidden = false;
    }

    function hideStatus() {
      statusEl.textContent = '';
      statusEl.hidden = true;
    }

    function selectedWeek() {
      return schedule.find((w) => String(w.week) === weekSelect.value) || null;
    }

    function edStartYear() {
      return courseFilter.value ? semester.year - Number(courseFilter.value) + 1 : null;
    }

    function resultsParams() {
      const week = selectedWeek();
      const params = new URLSearchParams({ year: String(semester.year), test_week_num: week.week });
      if (facultyFilter.value) {
        params.set('faculty', facultyFilter.value);
      }
      if (edStartYear() !== null) {
        params.set('ed_start_year', String(edStartYear()));
      }
      return params;
    }

    // Предпросмотр фильтрует группу на клиенте: строки уже загружены, фильтрация
    // мгновенная и список групп не схлопывается. Серверный фильтр group_name
    // задокументирован для обоих эндпоинтов и используется в экспорте.
    function visibleRows() {
      return groupFilter.value ? rows.filter((r) => r.group_name === groupFilter.value) : rows;
    }

    function fillSelect(select, values, allLabel, keepValue) {
      const previous = keepValue ? select.value : '';
      select.textContent = '';
      const all = document.createElement('option');
      all.value = '';
      all.textContent = allLabel;
      select.appendChild(all);
      for (const value of values) {
        const option = document.createElement('option');
        option.value = value;
        option.textContent = value;
        select.appendChild(option);
      }
      if (previous && values.includes(previous)) {
        select.value = previous;
      }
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

    function renderTable() {
      const visible = visibleRows();
      previewBody.textContent = '';
      for (const row of visible) {
        const tr = document.createElement('tr');
        const pill = StudentUtils.gradePill(row.grade);
        const gradeCell = document.createElement('td');
        const span = document.createElement('span');
        span.className = `grade-pill ${pill.className}`;
        span.textContent = pill.text;
        gradeCell.appendChild(span);
        tr.append(
          makeCell(row.faculty),
          makeCell(String(semester.year - row.ed_start_year + 1)),
          makeCell(row.group_name, true),
          makeCell(row.subject_name),
          makeCell(row.teacher_name),
          makeCell(row.student_name),
          makeCell(row.record_book_num),
          gradeCell
        );
        previewBody.appendChild(tr);
      }

      const week = selectedWeek();
      const parts = [`${visible.length} записей`, `${semester.year} — неделя ${week.week}`];
      if (facultyFilter.value) {
        parts.push(facultyFilter.value);
      }
      if (courseFilter.value) {
        parts.push(`${courseFilter.value} курс`);
      }
      if (groupFilter.value) {
        parts.push(`группа ${groupFilter.value}`);
      }
      summaryBadge.textContent = parts.join(' • ');

      if (!visible.length) {
        setStatus('По выбранным фильтрам данные за контрольную неделю отсутствуют');
      } else {
        hideStatus();
      }
    }

    async function loadResults() {
      if (!semester || !selectedWeek()) {
        return;
      }
      const seq = ++resultsSeq;
      previewBody.textContent = '';
      setStatus('Загрузка…');
      try {
        const res = await Api.authFetch(`/api/admin/attestation-results?${resultsParams()}`);
        if (seq !== resultsSeq) {
          return;
        }
        if (res.status === 401) {
          window.location.href = 'login.html';
          return;
        }
        if (!res.ok) {
          let data = null;
          try {
            data = await res.json();
          } catch (err) {
            console.error(err);
          }
          setStatus(errorMessage(data, res.status));
          return;
        }
        const data = await res.json();
        rows = data.results || [];
        // Список факультетов обновляем только без фильтра, иначе он схлопнется до выбранного.
        if (!facultyFilter.value) {
          fillSelect(facultyFilter, [...new Set(rows.map((r) => r.faculty))], 'Все факультеты', false);
        }
        fillSelect(groupFilter, [...new Set(rows.map((r) => r.group_name))], 'Все группы', true);
        renderTable();
      } catch (err) {
        console.error(err);
        if (seq === resultsSeq) {
          setStatus(NETWORK_ERROR);
        }
      }
    }

    async function loadReference() {
      try {
        const [semesterRes, scheduleRes] = await Promise.all([
          fetch('/api/current-semester', { headers: { 'Accept': 'application/json' } }),
          fetch('/api/attestation-schedule', { headers: { 'Accept': 'application/json' } })
        ]);
        if (!semesterRes.ok || !scheduleRes.ok) {
          setStatus('Не удалось загрузить расписание контрольных недель');
          return;
        }
        semester = await semesterRes.json();
        schedule = await scheduleRes.json();
        weekSelect.textContent = '';
        for (const week of schedule) {
          const option = document.createElement('option');
          option.value = String(week.week);
          option.textContent = `${week.week}-я контрольная неделя (${week.dates})`;
          weekSelect.appendChild(option);
        }
        if (schedule.length) {
          weekSelect.value = String(schedule[schedule.length - 1].week);
        }
        loadResults();
      } catch (err) {
        console.error(err);
        setStatus(NETWORK_ERROR);
      }
    }

    async function exportReport() {
      if (!semester || !selectedWeek()) {
        return;
      }
      downloadBtn.disabled = true;
      try {
        // Экспорт принимает group_name (название группы) — унифицированно с полем group_name в строках ответа.
        const params = resultsParams();
        if (groupFilter.value) {
          params.set('group_name', groupFilter.value);
        }
        const res = await Api.authFetch(`/api/admin/reports/export?${params}`);
        if (res.status === 401) {
          window.location.href = 'login.html';
          return;
        }
        if (!res.ok) {
          let data = null;
          try {
            data = await res.json();
          } catch (err) {
            console.error(err);
          }
          showToast(errorMessage(data, res.status));
          return;
        }
        const blob = await res.blob();
        const week = selectedWeek();
        const filename = filenameFromDisposition(res.headers.get('Content-Disposition'))
          || `vedomost_${semester.year}_week${week.week}.xlsx`;
        downloadBlob(blob, filename);
      } catch (err) {
        console.error(err);
        showToast(NETWORK_ERROR);
      } finally {
        downloadBtn.disabled = false;
      }
    }

    weekSelect.addEventListener('change', loadResults);
    facultyFilter.addEventListener('change', loadResults);
    courseFilter.addEventListener('change', loadResults);
    groupFilter.addEventListener('change', renderTable);
    downloadBtn.addEventListener('click', exportReport);

    loadReference();
  }

  window.AdminSection = { init: initAdminSection };
})();
