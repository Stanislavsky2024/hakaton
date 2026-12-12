(function () {
  'use strict';

  // Секция преподавателя объединённого кабинета. Контракт — api_docs.html, раздел 4.
  // Оценки по документации — только 2..5; зачёт/незачёт закомментированы до расширения контракта (B1).
  const GRADE_OPTIONS = [
    ['', 'Не выставлена'],
    ['5', '5 (Отлично)'],
    ['4', '4 (Хорошо)'],
    ['3', '3 (Удовл.)'],
    ['2', '2 (Неуд.)']
    // ['ЗАЧЕТ', 'Зачёт'],
    // ['НЕЗАЧЕТ', 'Незачёт']
  ];

  const NETWORK_ERROR = 'Не удалось связаться с сервером. Попробуйте позже.';

  // Исторические оценки вне контракта 2–5 (например, зачёт/незачёт) показываем
  // read-only и не отправляем на сервер: null стёр бы оценку, а строка вне 2–5
  // отклонила бы всю ведомость (F1).
  const LEGACY_GRADE_LABELS = new Map([
    ['ЗАЧЕТ', 'зачёт'],
    ['НЕЗАЧЕТ', 'незачёт']
  ]);

  function isLegacyGrade(grade) {
    return grade !== null && !GRADE_OPTIONS.some(([value]) => value === grade);
  }

  function legacyGradeLabel(grade) {
    const key = String(grade).toUpperCase().replace(/Ё/g, 'Е');
    return `${LEGACY_GRADE_LABELS.get(key) || grade} (историческая оценка)`;
  }

  function hasSavableGrades(list) {
    return list.some((s) => !s.legacy);
  }

  function errorMessage(data, status) {
    if (data && data.message) {
      const details = Array.isArray(data.details)
        ? data.details.map((d) => d.issue).filter(Boolean).join('; ')
        : '';
      return details ? `${data.message}: ${details}` : data.message;
    }
    return `Ошибка HTTP ${status}`;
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

  function initTeacherSection(root) {
    const byId = (id) => (root.getElementById ? root.getElementById(id) : root.querySelector(`#${id}`));

    const weekSelect = byId('teacher-week-select');
    if (!weekSelect) {
      return;
    }

    const pairSelect = byId('teacher-pair-select');
    const gradesBody = byId('grading-table-body');
    const gradesStatus = byId('teacher-grades-status');
    const banner = byId('week-status-banner');
    const bannerText = byId('week-banner-text');
    const saveBtn = byId('save-grades-btn');
    const exportBtn = byId('export-grades-btn');
    const pairsBody = byId('teacher-pairs-body');
    const toast = document.getElementById('toast');

    let weeks = [];
    let pairs = [];
    let students = [];
    let sheetSeq = 0;
    let toastTimer = null;

    function showToast(text) {
      clearTimeout(toastTimer);
      toast.textContent = text;
      toast.classList.add('show');
      toastTimer = setTimeout(() => toast.classList.remove('show'), 2500);
    }

    function setStatus(text) {
      gradesStatus.textContent = text;
      gradesStatus.hidden = false;
    }

    function hideStatus() {
      gradesStatus.textContent = '';
      gradesStatus.hidden = true;
    }

    function weekKey(week) {
      return `${week.year}-${week.test_week_num}`;
    }

    function selectedWeek() {
      return weeks.find((w) => weekKey(w) === weekSelect.value) || null;
    }

    function selectedPair() {
      return pairs.find((p) => String(p.pair_id) === pairSelect.value) || null;
    }

    function isEditable() {
      const week = selectedWeek();
      return Boolean(week && week.is_editable);
    }

    function updateBanner() {
      const week = selectedWeek();
      const editable = isEditable();
      banner.className = `status-banner ${editable ? 'status-active' : 'status-closed'}`;
      bannerText.textContent = week
        ? `${week.year} — ${week.test_week_num}-я контрольная неделя (${week.dates}): `
          + (editable ? 'приём оценок открыт.' : 'редактирование оценок недоступно.')
        : '';
      saveBtn.disabled = !editable || !hasSavableGrades(students);
      exportBtn.disabled = !week || !selectedPair();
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

    async function patchGrade(student, select) {
      const week = selectedWeek();
      const pair = selectedPair();
      if (!week || !pair) {
        return;
      }
      const grade = select.value === '' ? null : select.value;
      const previous = student.grade === null ? '' : student.grade;
      select.disabled = true;
      try {
        const res = await Api.authFetch(`/api/teachers/pairs/${pair.pair_id}/grades/${student.student_id}`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ year: week.year, test_week_num: week.test_week_num, grade })
        });
        if (res.status === 401) {
          window.location.href = 'login.html';
          return;
        }
        let data = null;
        try {
          data = await res.json();
        } catch (err) {
          console.error(err);
        }
        if (!res.ok) {
          select.value = previous;
          showToast(errorMessage(data, res.status));
          return;
        }
        student.grade = grade;
      } catch (err) {
        console.error(err);
        select.value = previous;
        showToast(NETWORK_ERROR);
      } finally {
        select.disabled = !isEditable();
      }
    }

    function renderSheet() {
      gradesBody.textContent = '';
      const editable = isEditable();
      students.forEach((student, idx) => {
        const tr = document.createElement('tr');
        tr.append(makeCell(String(idx + 1)), makeCell(student.full_name, true), makeCell(student.record_book_num));

        const td = document.createElement('td');
        const select = document.createElement('select');
        if (student.legacy) {
          const option = document.createElement('option');
          option.value = student.grade;
          option.textContent = legacyGradeLabel(student.grade);
          select.appendChild(option);
          select.value = student.grade;
          select.disabled = true;
        } else {
          for (const [value, label] of GRADE_OPTIONS) {
            const option = document.createElement('option');
            option.value = value;
            option.textContent = label;
            select.appendChild(option);
          }
          select.value = student.grade === null ? '' : student.grade;
          select.disabled = !editable;
          select.addEventListener('change', () => patchGrade(student, select));
        }
        td.appendChild(select);
        tr.appendChild(td);
        gradesBody.appendChild(tr);
      });
      updateBanner();
    }

    async function loadSheet() {
      const week = selectedWeek();
      const pair = selectedPair();
      if (!week || !pair) {
        return;
      }
      const seq = ++sheetSeq;
      gradesBody.textContent = '';
      setStatus('Загрузка…');
      try {
        const res = await Api.authFetch(`/api/teachers/pairs/${pair.pair_id}/grades?year=${week.year}&test_week_num=${week.test_week_num}`);
        if (seq !== sheetSeq) {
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
        students = (data.students || []).map((s) => {
          const grade = s.grade === null || s.grade === undefined ? null : String(s.grade);
          return {
            student_id: s.student_id,
            record_book_num: s.record_book_num,
            full_name: s.full_name,
            grade,
            legacy: isLegacyGrade(grade)
          };
        });
        if (!students.length) {
          setStatus('В группе нет студентов');
          updateBanner();
          return;
        }
        hideStatus();
        renderSheet();
      } catch (err) {
        console.error(err);
        if (seq === sheetSeq) {
          setStatus(NETWORK_ERROR);
        }
      }
    }

    function renderPairsTable() {
      pairsBody.textContent = '';
      for (const pair of pairs) {
        const tr = document.createElement('tr');
        tr.append(
          makeCell(pair.group_name, true),
          makeCell(pair.faculty || ''),
          makeCell(pair.subject_name),
          makeCell(pair.type || '')
        );
        pairsBody.appendChild(tr);
      }
    }

    async function loadWeeks() {
      try {
        const res = await Api.authFetch('/api/teachers/me/weeks');
        if (res.status === 401) {
          window.location.href = 'login.html';
          return;
        }
        if (!res.ok) {
          setStatus(`Не удалось загрузить список недель (HTTP ${res.status})`);
          return;
        }
        weeks = [...await res.json()].sort((a, b) => (b.year - a.year) || (b.test_week_num - a.test_week_num));
        weekSelect.textContent = '';
        for (const week of weeks) {
          const option = document.createElement('option');
          option.value = weekKey(week);
          option.textContent = `${week.year} — ${week.test_week_num}-я неделя (${week.dates})`;
          weekSelect.appendChild(option);
        }
        const editable = weeks.find((w) => w.is_editable);
        if (editable) {
          weekSelect.value = weekKey(editable);
        }
        updateBanner();
      } catch (err) {
        console.error(err);
        setStatus(NETWORK_ERROR);
      }
    }

    async function loadPairs() {
      try {
        const res = await Api.authFetch('/api/teachers/me/pairs');
        if (res.status === 401) {
          window.location.href = 'login.html';
          return;
        }
        if (!res.ok) {
          setStatus(`Не удалось загрузить список пар (HTTP ${res.status})`);
          return;
        }
        pairs = await res.json();
        pairSelect.textContent = '';
        for (const pair of pairs) {
          const option = document.createElement('option');
          option.value = String(pair.pair_id);
          option.textContent = `${pair.group_name} — ${pair.subject_name} (${pair.type})`;
          pairSelect.appendChild(option);
        }
        renderPairsTable();
        updateBanner();
      } catch (err) {
        console.error(err);
        setStatus(NETWORK_ERROR);
      }
    }

    async function saveAll() {
      const week = selectedWeek();
      const pair = selectedPair();
      if (!week || !pair || !students.length) {
        return;
      }
      const savable = students.filter((s) => !s.legacy);
      if (!savable.length) {
        showToast('Нет оценок для сохранения: исторические оценки не изменяются');
        return;
      }
      saveBtn.disabled = true;
      try {
        const res = await Api.authFetch(`/api/teachers/pairs/${pair.pair_id}/grades`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            year: week.year,
            test_week_num: week.test_week_num,
            grades: savable.map((s) => ({ student_id: s.student_id, grade: s.grade }))
          })
        });
        if (res.status === 401) {
          window.location.href = 'login.html';
          return;
        }
        let data = null;
        try {
          data = await res.json();
        } catch (err) {
          console.error(err);
        }
        if (!res.ok) {
          showToast(errorMessage(data, res.status));
          return;
        }
        showToast(`Ведомость сохранена: обновлено оценок — ${data.updated_count}`);
      } catch (err) {
        console.error(err);
        showToast(NETWORK_ERROR);
      } finally {
        saveBtn.disabled = !isEditable() || !hasSavableGrades(students);
      }
    }

    async function exportSheet() {
      const week = selectedWeek();
      const pair = selectedPair();
      if (!week || !pair) {
        return;
      }
      exportBtn.disabled = true;
      try {
        const res = await Api.authFetch(`/api/teachers/pairs/${pair.pair_id}/export?year=${week.year}&test_week_num=${week.test_week_num}`);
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
        const filename = filenameFromDisposition(res.headers.get('Content-Disposition'))
          || `vedomost_${pair.group_name}_week${week.test_week_num}.xlsx`;
        downloadBlob(blob, filename);
      } catch (err) {
        console.error(err);
        showToast(NETWORK_ERROR);
      } finally {
        exportBtn.disabled = !selectedWeek() || !selectedPair();
      }
    }

    weekSelect.addEventListener('change', () => {
      updateBanner();
      loadSheet();
    });
    pairSelect.addEventListener('change', loadSheet);
    saveBtn.addEventListener('click', saveAll);
    exportBtn.addEventListener('click', exportSheet);

    root.querySelectorAll('.tab-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        root.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
        root.querySelectorAll('.tab-content').forEach((c) => c.classList.remove('active'));
        btn.classList.add('active');
        byId(btn.dataset.tab).classList.add('active');
      });
    });

    updateBanner();
    // Ведомость загружается один раз, когда готовы и недели, и пары.
    Promise.all([loadWeeks(), loadPairs()]).then(() => loadSheet());
  }

  window.TeacherSection = { init: initTeacherSection };
})();
