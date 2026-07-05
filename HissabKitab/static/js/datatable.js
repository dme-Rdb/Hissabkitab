/*************************************************************
 * datatable.js — generic client-side DataTable controller.
 * Same 2:5:3 [filters | table | inline form] layout as the
 * original Apps Script Shared_ui.html, but talks to Flask JSON
 * endpoints (/api/table/<tableKey>/...) instead of google.script.run.
 *
 * new DataTableModule({
 *   tableKey: 'ENQUIRY_MASTER',        // key from config.TABLES
 *   mount: document.getElementById('enqTableMount'),
 *   columns: [...],
 *   filterColumns: [...],
 *   dateColumn: 'Enq Date',
 *   formRenderer: function(panelEl, existingRowOrNull, helpers){ ... },
 *   formFields: [{name,label,type}],
 *   onSave: function(data, existingRowOrNull, helpers){ ... }
 * })
 *************************************************************/
function DataTableModule(cfg) {
  const self = this;
  self.cfg = cfg;
  self.state = { page: 1, search: '', filters: {}, dateFrom: '', dateTo: '', sortBy: cfg.dateColumn || null, sortDir: 'desc', pageSize: cfg.pageSize || 25 };
  self.headers = [];

  self.root = document.createElement('div');
  self.root.className = 'dt-shell';
  self.root.innerHTML = `
    <div class="dt-col dt-col-filters">
      <div class="panel">
        <div class="panel-head"><h3>Filters</h3></div>
        <div class="panel-body dt-filter-body">
          <div class="form-field"><label>Search</label><input class="input dt-search" placeholder="Search all columns..."></div>
          <div class="dt-filters"></div>
          ${cfg.dateColumn ? `
          <div class="form-field"><label>From Date</label><input type="date" class="input dt-datefrom"></div>
          <div class="form-field"><label>To Date</label><input type="date" class="input dt-dateto"></div>` : ''}
          <div class="form-field"><label>Rows per page</label>
            <select class="input dt-pagesize">
              <option value="10">10</option><option value="25" selected>25</option>
              <option value="50">50</option><option value="100">100</option>
            </select>
          </div>
          <div style="display:flex;flex-direction:column;gap:6px;margin-top:6px;">
            <button class="btn btn-sm dt-refresh">&#8635; Refresh</button>
            <button class="btn btn-sm dt-csv">&#11015; Export CSV</button>
            <button class="btn btn-sm dt-pdf">&#11015; Export PDF</button>
            <button class="btn btn-sm dt-print">&#128424; Print</button>
            ${(cfg.formRenderer || cfg.formFields) ? '<button class="btn btn-primary btn-sm dt-add">+ New</button>' : ''}
          </div>
        </div>
      </div>
    </div>

    <div class="dt-col dt-col-table">
      <div class="table-wrap"><table class="data-table"><thead><tr></tr></thead><tbody></tbody></table></div>
      <div class="pagination">
        <div class="dt-meta">Loading...</div>
        <div class="pages"></div>
      </div>
    </div>

    <div class="dt-col dt-col-form">
      <div class="panel">
        <div class="panel-head"><h3 class="dt-form-title">Details</h3></div>
        <div class="panel-body dt-form-mount">
          <div class="empty-state">Select a row to view details, or click "+ New" to add one.</div>
        </div>
      </div>
    </div>`;
  cfg.mount.innerHTML = '';
  cfg.mount.appendChild(self.root);

  self.searchEl = self.root.querySelector('.dt-search');
  self.dateFromEl = self.root.querySelector('.dt-datefrom');
  self.dateToEl = self.root.querySelector('.dt-dateto');
  self.pagesizeEl = self.root.querySelector('.dt-pagesize');
  self.theadRow = self.root.querySelector('thead tr');
  self.tbody = self.root.querySelector('tbody');
  self.metaEl = self.root.querySelector('.dt-meta');
  self.pagesEl = self.root.querySelector('.pages');
  self.filtersWrap = self.root.querySelector('.dt-filters');
  self.formMount = self.root.querySelector('.dt-form-mount');
  self.formTitleEl = self.root.querySelector('.dt-form-title');

  self.searchEl.addEventListener('input', debounce(() => { self.state.search = self.searchEl.value; self.state.page = 1; self.load(); }, 350));
  self.root.querySelector('.dt-refresh').addEventListener('click', () => self.load());
  self.root.querySelector('.dt-csv').addEventListener('click', () => self.exportCsv());
  self.root.querySelector('.dt-pdf').addEventListener('click', () => self.exportPdf());
  self.root.querySelector('.dt-print').addEventListener('click', () => window.print());
  self.pagesizeEl.addEventListener('change', () => { self.state.pageSize = parseInt(self.pagesizeEl.value); self.state.page = 1; self.load(); });
  if (cfg.dateColumn) {
    self.dateFromEl.addEventListener('change', () => { self.state.dateFrom = self.dateFromEl.value; self.load(); });
    self.dateToEl.addEventListener('change', () => { self.state.dateTo = self.dateToEl.value; self.load(); });
  }
  const addBtn = self.root.querySelector('.dt-add');
  if (addBtn) addBtn.addEventListener('click', () => self.openForm(null));

  (cfg.filterColumns || []).forEach(col => {
    apiGet(`/api/table/${cfg.tableKey}/distinct/${encodeURIComponent(col)}`).then(values => {
      const wrap = document.createElement('div');
      wrap.className = 'form-field';
      wrap.innerHTML = `<label>${escapeHtml(col)}</label>`;
      const sel = document.createElement('select');
      sel.className = 'input';
      sel.innerHTML = `<option value="">All</option>` + values.map(v => `<option value="${escapeAttr(v)}">${escapeHtml(v)}</option>`).join('');
      sel.addEventListener('change', () => { self.state.filters[col] = sel.value; self.state.page = 1; self.load(); });
      wrap.appendChild(sel);
      self.filtersWrap.appendChild(wrap);
    });
  });

  window.addEventListener('globalSearch', function (e) {
    if (self.isActive()) { self.searchEl.value = e.detail.value; self.state.search = e.detail.value; self.state.page = 1; self.load(); }
  });

  self.load();
}

DataTableModule.prototype.isActive = function () { return true; };

DataTableModule.prototype.load = function () {
  const self = this;
  self.tbody.innerHTML = `<tr><td colspan="20" style="padding:24px;text-align:center"><span class="spinner"></span> Loading...</td></tr>`;
  apiPost(`/api/table/${self.cfg.tableKey}/query`, self.state).then(res => {
    self.headers = self.cfg.columns && self.cfg.columns.length ? self.cfg.columns : res.headers;
    self.lastRows = res.rows;
    self.renderHead();
    self.renderBody(res.rows);
    self.renderPagination(res);
  }).catch(err => {
    self.tbody.innerHTML = `<tr><td colspan="20" class="empty-state">Error loading data: ${escapeHtml(err.message || err)}</td></tr>`;
  });
};

DataTableModule.prototype.renderHead = function () {
  const self = this;
  let html = self.headers.map(h => `<th data-col="${escapeAttr(h)}">${escapeHtml(h)} ${self.state.sortBy === h ? (self.state.sortDir === 'asc' ? '&#9650;' : '&#9660;') : ''}</th>`).join('');
  html += `<th class="no-print">Actions</th>`;
  self.theadRow.innerHTML = html;
  self.theadRow.querySelectorAll('th[data-col]').forEach(th => {
    th.addEventListener('click', () => {
      const col = th.dataset.col;
      if (self.state.sortBy === col) { self.state.sortDir = self.state.sortDir === 'asc' ? 'desc' : 'asc'; }
      else { self.state.sortBy = col; self.state.sortDir = 'asc'; }
      self.load();
    });
  });
};

DataTableModule.prototype.renderBody = function (rows) {
  const self = this;
  if (!rows.length) {
    self.tbody.innerHTML = `<tr><td colspan="${self.headers.length + 1}" class="empty-state">No records found. Try adjusting your search or filters.</td></tr>`;
    return;
  }
  self.tbody.innerHTML = rows.map(r => {
    const cells = self.headers.map(h => `<td>${formatCell(h, r[h])}</td>`).join('');
    return `<tr data-id="${r._id}">${cells}
      <td class="no-print"><div class="row-actions">
        <button class="btn btn-icon btn-sm dt-view" title="View / Edit">&#9998;</button>
        <button class="btn btn-icon btn-sm dt-del" title="Delete">&#128465;</button>
      </div></td></tr>`;
  }).join('');

  self.tbody.querySelectorAll('tr').forEach((tr, idx) => {
    const row = rows[idx];
    tr.querySelector('.dt-view').addEventListener('click', (e) => { e.stopPropagation(); self.openForm(row); });
    tr.addEventListener('click', () => self.openForm(row));
    tr.querySelector('.dt-del').addEventListener('click', (e) => {
      e.stopPropagation();
      if (confirm('Delete this record permanently?')) {
        apiPost(`/api/table/${self.cfg.tableKey}/delete/${row._id}`, {}).then(() => { toast('Record deleted', 'success'); self.load(); })
          .catch(err => toast('Delete failed: ' + err.message, 'error'));
      }
    });
  });
};

DataTableModule.prototype.openForm = function (existing) {
  const self = this;
  self.formTitleEl.textContent = existing ? 'Edit Record' : 'New Record';
  const helpers = {
    close: () => { self.formMount.innerHTML = '<div class="empty-state">Select a row to view details, or click "+ New" to add one.</div>'; self.formTitleEl.textContent = 'Details'; },
    refresh: () => self.load()
  };

  if (self.cfg.formRenderer) {
    self.formMount.innerHTML = '';
    self.cfg.formRenderer(self.formMount, existing, helpers);
    return;
  }

  const fields = self.cfg.formFields || self.headers.map(h => ({ name: h, label: h }));
  const values = existing || {};
  self.formMount.innerHTML = `
    <div class="form-grid" style="grid-template-columns:1fr;">
      ${fields.map(f => `
        <div class="form-field">
          <label>${escapeHtml(f.label)}</label>
          <input class="input" type="${f.type || 'text'}" data-field="${escapeAttr(f.name)}" value="${escapeAttr(values[f.name] || '')}">
        </div>`).join('')}
    </div>
    <div style="display:flex;gap:8px;margin-top:14px;">
      <button class="btn btn-primary dt-form-save">Save</button>
      <button class="btn dt-form-cancel">Cancel</button>
    </div>`;
  self.formMount.querySelector('.dt-form-cancel').addEventListener('click', helpers.close);
  self.formMount.querySelector('.dt-form-save').addEventListener('click', function () {
    const data = {};
    self.formMount.querySelectorAll('[data-field]').forEach(inp => data[inp.dataset.field] = inp.value);
    if (self.cfg.onSave) self.cfg.onSave(data, existing, helpers);
    else {
      const url = existing ? `/api/table/${self.cfg.tableKey}/update/${existing._id}` : `/api/table/${self.cfg.tableKey}/add`;
      apiPost(url, data).then(() => { toast(existing ? 'Updated' : 'Added', 'success'); helpers.close(); self.load(); })
        .catch(err => toast(err.message, 'error'));
    }
  });
};

DataTableModule.prototype.renderPagination = function (res) {
  const self = this;
  self.metaEl.textContent = `Showing ${res.rows.length ? ((res.page - 1) * res.pageSize + 1) : 0}\u2013${(res.page - 1) * res.pageSize + res.rows.length} of ${res.total} records`;
  let html = '';
  html += `<button ${res.page <= 1 ? 'disabled' : ''} class="dt-prev">&#8592; Prev</button>`;
  const maxBtns = 5;
  let startP = Math.max(1, res.page - 2), endP = Math.min(res.totalPages, startP + maxBtns - 1);
  for (let p = startP; p <= endP; p++) html += `<button class="dt-page ${p === res.page ? 'active' : ''}" data-p="${p}">${p}</button>`;
  html += `<button ${res.page >= res.totalPages ? 'disabled' : ''} class="dt-next">Next &#8594;</button>`;
  self.pagesEl.innerHTML = html;
  const prev = self.pagesEl.querySelector('.dt-prev'); if (prev) prev.addEventListener('click', () => { self.state.page--; self.load(); });
  const next = self.pagesEl.querySelector('.dt-next'); if (next) next.addEventListener('click', () => { self.state.page++; self.load(); });
  self.pagesEl.querySelectorAll('.dt-page').forEach(b => b.addEventListener('click', () => { self.state.page = parseInt(b.dataset.p); self.load(); }));
};

DataTableModule.prototype.exportCsv = function () {
  const self = this;
  apiPost(`/api/table/${self.cfg.tableKey}/query`, Object.assign({}, self.state, { page: 1, pageSize: 100000 }))
    .then(res => exportTableToCsv(self.headers, res.rows, self.cfg.tableKey + '.csv'));
};
DataTableModule.prototype.exportPdf = function () {
  const self = this;
  apiPost(`/api/table/${self.cfg.tableKey}/query`, Object.assign({}, self.state, { page: 1, pageSize: 100000 }))
    .then(res => exportTableToPdf(self.headers, res.rows, self.cfg.tableKey, self.cfg.title || self.cfg.tableKey));
};

/* ===== shared small modal — kept only for nested add actions (e.g. "add a
   contact" inside the Customer form), same as the original Apps Script version ===== */
function openFormModal(opts) {
  let overlay = document.getElementById('sharedModalOverlay');
  if (!overlay) {
    overlay = document.createElement('div');
    overlay.id = 'sharedModalOverlay';
    overlay.className = 'overlay';
    overlay.style.cssText = 'position:fixed;inset:0;background:rgba(20,28,40,.45);display:none;align-items:center;justify-content:center;z-index:200;';
    document.body.appendChild(overlay);
  }
  const values = opts.values || {};
  overlay.innerHTML = `
    <div class="modal" style="background:#fff;border-radius:12px;max-width:640px;width:92%;max-height:88vh;overflow:auto;box-shadow:0 20px 60px rgba(0,0,0,.25);">
      <div style="display:flex;align-items:center;justify-content:space-between;padding:16px 20px;border-bottom:1px solid var(--border);">
        <h3 style="margin:0;font-size:15px;">${escapeHtml(opts.title)}</h3>
        <button class="btn btn-icon" id="sharedModalClose">&times;</button>
      </div>
      <div style="padding:18px 20px;">
        <div class="form-grid">
          ${opts.fields.map(f => `
            <div class="form-field">
              <label>${escapeHtml(f.label)}</label>
              <input class="input" type="${f.type || 'text'}" data-field="${escapeAttr(f.name)}" value="${escapeAttr(values[f.name] || '')}">
            </div>`).join('')}
        </div>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;padding:14px 20px;border-top:1px solid var(--border);">
        <button class="btn" id="sharedModalCancel">Cancel</button>
        <button class="btn btn-primary" id="sharedModalSave">Save</button>
      </div>
    </div>`;
  overlay.style.display = 'flex';
  function close() { overlay.style.display = 'none'; }
  overlay.querySelector('#sharedModalClose').onclick = close;
  overlay.querySelector('#sharedModalCancel').onclick = close;
  overlay.querySelector('#sharedModalSave').onclick = function () {
    const data = {};
    overlay.querySelectorAll('[data-field]').forEach(inp => data[inp.dataset.field] = inp.value);
    opts.onSave(data, close);
  };
}

/* ===== shared Excel upload widget — used by Geotracker/Fasttag/Hpcl ===== */
function createUploadWidget(mount, cfg) {
  mount.innerHTML = `
    <div class="panel" style="margin-bottom:16px;">
      <div class="panel-body" style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;">
        <input type="file" class="input upload-file" accept=".xlsx,.xls,.csv" style="max-width:280px">
        <button class="btn btn-primary upload-btn">&#11014; Upload &amp; Append</button>
        <span class="upload-status" style="font-size:12px;color:var(--ink-soft)"></span>
      </div>
    </div>`;
  const fileInput = mount.querySelector('.upload-file');
  const status = mount.querySelector('.upload-status');
  mount.querySelector('.upload-btn').addEventListener('click', function () {
    const file = fileInput.files[0];
    if (!file) { toast('Choose a file first', 'error'); return; }
    status.textContent = 'Reading file...';
    const reader = new FileReader();
    reader.onload = function (e) {
      try {
        const wb = XLSX.read(e.target.result, { type: 'array' });
        const ws = wb.Sheets[wb.SheetNames[0]];
        const json = XLSX.utils.sheet_to_json(ws, { header: 1, raw: false, defval: '' });
        if (!json.length) { status.textContent = 'File is empty.'; return; }
        const fileHeaders = json[0].map(h => String(h).trim());
        const dataRows = json.slice(1).filter(r => r.some(c => c !== ''));
        status.textContent = 'Uploading ' + dataRows.length + ' rows...';
        apiPost(cfg.uploadUrl, { headers: cfg.expectedHeaders || fileHeaders, rows: dataRows }).then(res => {
          status.textContent = 'Imported ' + res.inserted + ' rows successfully.';
          toast('Import complete: ' + res.inserted + ' rows', 'success');
          if (cfg.onDone) cfg.onDone();
          fileInput.value = '';
        }).catch(err => { status.textContent = 'Import failed.'; toast('Import failed: ' + err.message, 'error'); });
      } catch (err) {
        status.textContent = 'Could not parse file.';
        toast('Parse error: ' + err.message, 'error');
      }
    };
    reader.readAsArrayBuffer(file);
  });
}
