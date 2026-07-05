// ===== Grouped top-nav dropdown behavior =====
document.addEventListener('DOMContentLoaded', function () {
  const groups = document.querySelectorAll('.nav-group');
  groups.forEach(g => {
    const btn = g.querySelector('.nav-group-btn');
    if (!btn) return;
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      const wasOpen = g.classList.contains('open');
      groups.forEach(x => x.classList.remove('open'));
      if (!wasOpen) g.classList.add('open');
    });
  });
  document.addEventListener('click', () => groups.forEach(g => g.classList.remove('open')));

  // highlight the active nav link based on current path
  const path = window.location.pathname;
  document.querySelectorAll('.nav-group-link').forEach(a => {
    if (a.getAttribute('href') && path.startsWith(a.getAttribute('href')) && a.getAttribute('href') !== '/') {
      a.classList.add('active');
    }
  });
});

// ===== Toast helper (used by every module) =====
function toast(msg, type) {
  const wrap = document.getElementById('toastWrap');
  const el = document.createElement('div');
  el.className = 'toast ' + (type || '');
  el.textContent = msg;
  wrap.appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

// ===== escaping helpers =====
function escapeHtml(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
function escapeAttr(s) { return escapeHtml(s); }

function formatCell(header, value) {
  if (value == null || value === '') return '';
  if (/status/i.test(header)) {
    const v = String(value).toLowerCase();
    let cls = 'badge-pending';
    if (/open|active|approved|paid|allotted/.test(v)) cls = 'badge-open';
    else if (/closed|complete|delivered/.test(v)) cls = 'badge-closed';
    else if (/reject|cancel|fail|lost/.test(v)) cls = 'badge-rejected';
    return `<span class="badge ${cls}">${escapeHtml(value)}</span>`;
  }
  return escapeHtml(value);
}

function debounce(fn, ms) { let t; return function (...a) { clearTimeout(t); t = setTimeout(() => fn.apply(this, a), ms); }; }

// ===== Generic fetch wrapper (replaces google.script.run) =====
async function apiPost(url, body) {
  const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
  if (!res.ok) throw new Error('Request failed: ' + res.status);
  return res.json();
}
async function apiGet(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error('Request failed: ' + res.status);
  return res.json();
}

// ===== Export utilities =====
function exportTableToCsv(headers, rows, filename) {
  let csv = headers.map(h => '"' + String(h).replace(/"/g, '""') + '"').join(',') + '\n';
  rows.forEach(r => { csv += headers.map(h => '"' + String(r[h] == null ? '' : r[h]).replace(/"/g, '""') + '"').join(',') + '\n'; });
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = filename || 'export.csv';
  document.body.appendChild(link); link.click(); link.remove();
}

function exportTableToPdf(headers, rows, filename, title) {
  const doc = new jspdf.jsPDF({ orientation: 'landscape' });
  doc.setFontSize(13); doc.text(title || filename, 14, 12);
  doc.autoTable({
    head: [headers],
    body: rows.map(r => headers.map(h => r[h] == null ? '' : String(r[h]))),
    startY: 18, styles: { fontSize: 7 }, headStyles: { fillColor: [47, 93, 138] }
  });
  doc.save((filename || 'export') + '.pdf');
}
