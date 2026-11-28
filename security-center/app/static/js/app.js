const csrf = document.querySelector('meta[name="csrf-token"]').content;
const isAdmin =
  document.querySelector('meta[name="user-role"]')
    ?.content === 'admin';

let rawNcEvents = [];
let ncLogError = '';
const NC_LOG_LEVELS = {
  0: 'DEBUG',
  1: 'INFO',
  2: 'WARNING',
  3: 'ERROR',
  4: 'FATAL'
};
let rawOpsEvents = [];
let opsLogSources = {};
let opsLogError = '';
let opsLogPartial = false;

const OPS_LOG_LABELS = {
  ssh_success: 'SSH SUCCESS',
  ssh_failure: 'SSH FAILURE',
  auth_failure: 'AUTH FAILURE',
  ban: 'BAN',
  unban: 'UNBAN',
  found: 'FOUND',
  warning: 'WARNING',
  error: 'ERROR',
  sudo: 'SUDO',
  session: 'SESSION',
  polling: 'POLLING',
  other: 'OTHER'
};

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function showMsg(txt, ok = true) {
  const container = document.getElementById('toastContainer');
  const el = document.createElement('div');
  el.className = 'toast ' + (ok ? 'ok' : 'err');
  el.textContent = (ok ? '✓ ' : '✕ ') + txt;
  container.appendChild(el);
  setTimeout(() => { el.style.opacity = '0'; setTimeout(() => el.remove(), 250); }, 4000);
}

async function api(url, opts = {}) {
  opts.headers = Object.assign({'Content-Type': 'application/json', 'X-CSRF-Token': csrf}, opts.headers || {});
  const r = await fetch(url, opts);
  if (r.status === 401) { location.href = '/login'; return {}; }
  return r.json();
}

function renderHealthCard(key, item) {
  const isOps = key === 'ops';
  const title = isOps ? 'CLOUD-OPS (Control Node)' : 'CLOUD-APP (Application Node)';
  const ip = isOps ? '100.64.0.20' : '100.64.0.10';
  const ok = item && item.ok;
  const d = (item && item.data) || {};

  if (!ok) {
    return `<div class="card">
      <div class="card-header">
        <div><h3 class="card-title">🖥️ ${title}</h3><div class="card-sub mono">${ip}</div></div>
        <span class="badge err">● OFFLINE / ERROR</span>
      </div>
      <div style="color:#fca5a5;font-size:13px">${esc(item?.error || 'Không thể kết nối tới nút')}</div>
    </div>`;
  }

  const f2bOk = d.fail2ban === 'active';
  const ufwOk = d.ufw === 'active';
  let servicesHtml = `
    <div class="svc-item">
      <span class="svc-label">Fail2ban IPS</span>
      <span class="svc-val"><span class="dot ${f2bOk ? 'ok' : 'err'}"></span>${f2bOk ? 'Đang chạy' : esc(d.fail2ban)}</span>
    </div>
    <div class="svc-item">
      <span class="svc-label">UFW Firewall</span>
      <span class="svc-val"><span class="dot ${ufwOk ? 'ok' : 'err'}"></span>${ufwOk ? 'Đã bật' : esc(d.ufw)}</span>
    </div>`;

  if (!isOps) {
    const ncOk = d.nextcloud === 'online';
    servicesHtml += `
    <div class="svc-item">
      <span class="svc-label">Nextcloud Core</span>
      <span class="svc-val"><span class="dot ${ncOk ? 'ok' : 'err'}"></span>${ncOk ? 'Online' : 'Offline'} ${d.nextcloud_version ? `<span class="badge neutral">v${esc(d.nextcloud_version)}</span>` : ''}</span>
    </div>`;
  } else {
    servicesHtml += `
    <div class="svc-item">
      <span class="svc-label">Control Plane</span>
      <span class="svc-val"><span class="dot ok"></span>Gunicorn + TLS</span>
    </div>`;
  }

  return `<div class="card">
    <div class="card-header">
      <div><h3 class="card-title">🖥️ ${title}</h3><div class="card-sub mono">${ip}</div></div>
      <span class="badge ok">● ONLINE</span>
    </div>
    <div class="svc-list">${servicesHtml}</div>
  </div>`;
}

function renderF2b(elId, srv, res) {
  const el = document.getElementById(elId);
  if (!res || !res.ok) {
    el.innerHTML = `<span class="badge err">${esc(res?.error || 'Lỗi truy vấn Fail2ban')}</span>`;
    return;
  }
  const d = res.data;
  const bannedList = d.banned_ips || [];
  const ipsHtml = bannedList.length
    ? bannedList.map(ip => {
        if (isAdmin) {
          return `<span class="ip-chip"
            title="Bấm để điền vào khung gỡ chặn"
            data-quick-unban-ip="${esc(ip)}">
            🚫 ${esc(ip)} <span>✕</span>
          </span>`;
        }

        return `<span class="ip-chip">
          🚫 ${esc(ip)}
        </span>`;
      }).join('')
    : '<span style="color:var(--muted);font-size:12px">✓ Hiện không có IP nào đang bị chặn</span>';

  el.innerHTML = `
    <div class="stat-row">
      <div class="stat-box">
        <div class="stat-num ${d.currently_banned > 0 ? 'danger-num' : ''}">${d.currently_banned}</div>
        <div class="stat-lbl">IP đang bị chặn</div>
      </div>
      <div class="stat-box">
        <div class="stat-num">${d.total_banned}</div>
        <div class="stat-lbl">Tổng lượt đã chặn</div>
      </div>
    </div>
    <div style="font-size:12px;color:var(--muted);margin-bottom:6px">Danh sách IP đang bị khóa:</div>
    <div class="ip-pool">${ipsHtml}</div>`;

  if (isAdmin) {
    el.querySelectorAll('[data-quick-unban-ip]')
      .forEach(chip => {
        chip.addEventListener('click', () => {
          quickUnban(srv, chip.dataset.quickUnbanIp);
        });
      });
  }
}

function quickUnban(srv, ip) {
  if (!isAdmin) {
    showMsg('Bạn không có quyền thực hiện thao tác này', false);
    return;
  }

  unbanServer.value = srv;
  unbanIp.value = ip;
  unbanReason.focus();
  showMsg(`Đã chọn IP ${ip} từ ${srv.toUpperCase()}. Nhập lý do để gỡ chặn.`, true);
}

async function doUnban() {
  if (!isAdmin) {
    showMsg('Bạn không có quyền thực hiện thao tác này', false);
    return;
  }

  const r = await api('/api/fail2ban/unban', {
    method: 'POST',
    body: JSON.stringify({server: unbanServer.value, jail: 'sshd', ip: unbanIp.value.trim(), reason: unbanReason.value.trim()})
  });
  showMsg(r.ok ? 'Đã gỡ chặn IP thành công' : (r.error || 'Gỡ chặn thất bại'), r.ok);
  if (r.ok) { unbanIp.value = ''; unbanReason.value = ''; refreshAll(); }
}

async function checkNcBf() {
  const ip = ncIp.value.trim();
  if (!ip) { showMsg('Vui lòng nhập địa chỉ IP cần kiểm tra', false); return; }
  ncResult.textContent = 'Đang truy vấn Nextcloud trên CLOUD-APP...';
  const r = await api('/api/nextcloud/bruteforce/attempts?ip=' + encodeURIComponent(ip));
  if (!r.ok) {
    ncResult.innerHTML = `<span style="color:#fca5a5">✕ ${esc(r.error || 'Lỗi truy vấn')}</span>`;
    return;
  }
  const raw = r.data.result;
  ncResult.innerHTML = `<span style="color:#93c5fd">Kết quả (${esc(ip)}):</span>&nbsp;<span class="mono" style="color:var(--text)">${esc(typeof raw === 'string' ? raw : JSON.stringify(raw))}</span>`;
}

async function resetNcBf() {
  if (!isAdmin) {
    showMsg('Bạn không có quyền thực hiện thao tác này', false);
    return;
  }

  const ip = ncIp.value.trim();
  const reason = ncReason.value.trim();
  if (!ip) { showMsg('Vui lòng nhập địa chỉ IP cần đặt lại', false); ncIp.focus(); return; }
  if (reason.length < 5) { showMsg('Vui lòng nhập lý do đặt lại tối thiểu 5 ký tự', false); ncReason.focus(); return; }
  const r = await api('/api/nextcloud/bruteforce/reset', {
    method: 'POST',
    body: JSON.stringify({ip, reason})
  });
  showMsg(r.ok ? `Đã đặt lại brute-force cho IP ${ip}` : (r.error || 'Thao tác thất bại'), r.ok);
  if (r.ok) { ncReason.value = ''; checkNcBf(); refreshAll(); }
}

function copySecret() {
  const sec = document.getElementById('totpSecretText').textContent.trim();
  navigator.clipboard.writeText(sec).then(() => showMsg('Đã sao chép TOTP Secret Key vào bộ nhớ tạm', true));
}

async function toggleMfa(enabled) {
  const code = document.getElementById('mfaCode').value.trim();

  if (!/^[0-9]{6}$/.test(code)) {
    showMsg('Vui lòng nhập mã OTP hợp lệ gồm 6 chữ số', false);
    return;
  }

  if (!enabled && !window.confirm(
    'Bạn có chắc muốn tắt MFA? TOTP Secret cũ sẽ không còn hiệu lực.'
  )) {
    return;
  }

  const r = await api('/api/mfa/toggle', {method: 'POST', body: JSON.stringify({enabled, code: mfaCode.value.trim()})});
  showMsg(r.message || r.error, r.ok);
  if (r.ok) setTimeout(() => location.reload(), 800);
}


function updateNextcloudLogs(response) {
  rawNcEvents = [];
  ncLogError = '';

  if (!response || response.ok !== true) {
    ncLogError = 'Không thể tải nhật ký Nextcloud';
  } else if (!Array.isArray(response.data?.events)) {
    ncLogError = 'Dữ liệu nhật ký không hợp lệ';
  } else {
    rawNcEvents = response.data.events
      .filter(event => event && typeof event === 'object')
      .map(event => ({
        time: String(event.time ?? ''),
        remoteAddr: String(event.remoteAddr ?? ''),
        level: Number.isInteger(event.level)
          && event.level >= 0 && event.level <= 4
          ? event.level : -1,
        app: String(event.app ?? ''),
        message: String(event.message ?? '')
      }));
  }

  renderNextcloudLogs();
}


function renderNextcloudLogs() {
  const el = document.getElementById('ncLogs');
  const filter = document.getElementById('ncFilter');
  const levelFilter = document.getElementById('ncLevelFilter');
  const summary = document.getElementById('ncLogSummary');
  const status = document.getElementById('ncLogStatus');

  if (!el || !isAdmin) return;

  const counts = [0, 0, 0, 0, 0];

  rawNcEvents.forEach(event => {
    if (event.level >= 0 && event.level <= 4) {
      counts[event.level]++;
    }
  });

  counts.forEach((count, level) => {
    const counter = document.getElementById('ncCount' + level);

    if (counter) {
      counter.textContent = ncLogError ? '-' : count;
    }
  });

  if (status) {
    status.textContent = ncLogError
      ? 'Không khả dụng'
      : 'Đã kết nối';

    status.className = ncLogError
      ? 'badge err'
      : 'badge ok';
  }

  if (ncLogError) {
    el.textContent = ncLogError;

    if (summary) summary.textContent = 'Không có dữ liệu';

    return;
  }

  const query = (filter?.value || '').trim().toLowerCase();
  const selectedLevel = levelFilter?.value || 'all';

  const filtered = rawNcEvents.filter(event => {
    if (
      selectedLevel !== 'all'
      && String(event.level) !== selectedLevel
    ) {
      return false;
    }

    const searchable = [
      event.time,
      event.remoteAddr,
      NC_LOG_LEVELS[event.level] || 'UNKNOWN',
      event.app,
      event.message
    ].join(' ').toLowerCase();

    return !query || searchable.includes(query);
  });

  if (summary) {
    summary.textContent =
      `${filtered.length}/${rawNcEvents.length} sự kiện`;
  }

  if (!filtered.length) {
    el.textContent = rawNcEvents.length
      ? 'Không có sự kiện phù hợp với bộ lọc.'
      : 'Chưa có dữ liệu nhật ký.';

    return;
  }

  el.innerHTML = filtered.map(event => {
    const level = event.level;
    const label = NC_LOG_LEVELS[level] || 'UNKNOWN';

    let time = event.time;
    const date = new Date(event.time);

    if (!Number.isNaN(date.getTime())) {
      time = date.toLocaleString('vi-VN', {
        timeZone: 'Asia/Ho_Chi_Minh',
        hour12: false
      });
    }

    return `
      <div class="nc-event nc-level-${level}">
        <div class="nc-event-header">
          <span class="nc-level-label">${esc(label)}</span>
          <span class="nc-event-time">${esc(time)}</span>
        </div>
        <div class="nc-event-meta">
          <span>APP: ${esc(event.app || '-')}</span>
          <span>IP: ${esc(event.remoteAddr || '-')}</span>
        </div>
        <div class="nc-event-message">
          ${esc(event.message)}
        </div>
      </div>`;
  }).join('');
}



function updateOpsLogs(response) {
  rawOpsEvents = [];
  opsLogSources = {};
  opsLogError = '';
  opsLogPartial = false;

  if (!response || response.ok !== true) {
    opsLogError = 'Không thể tải nhật ký Security OPS';
  } else if (!Array.isArray(response.data?.events)) {
    opsLogError = 'Dữ liệu nhật ký OPS không hợp lệ';
  } else {
    opsLogSources = response.data.sources || {};
    opsLogPartial = response.data.partial === true;

    rawOpsEvents = response.data.events
      .filter(e => e && typeof e === 'object')
      .map(e => ({
        source: e.source === 'auth.log'
          ? 'auth.log'
          : e.source === 'fail2ban.log'
            ? 'fail2ban.log' : 'unknown',
        category: Object.prototype.hasOwnProperty.call(
          OPS_LOG_LABELS, e.category
        ) ? e.category : 'other',
        message: String(e.message ?? '')
      }));
  }

  renderOpsLogs();
}


function renderOpsLogs() {
  const el = document.getElementById('opsLogs');

  if (!el || !isAdmin) return;

  const query = (
    document.getElementById('opsFilter')?.value || ''
  ).trim().toLowerCase();

  const source = (
    document.getElementById('opsSourceFilter')?.value || 'all'
  );

  const category = (
    document.getElementById('opsCategoryFilter')?.value || 'all'
  );

  const hidePolling = (
    document.getElementById('opsHidePolling')?.checked ?? true
  );

  const summary = document.getElementById('opsLogSummary');
  const status = document.getElementById('opsLogStatus');

  const countWhere = fn => rawOpsEvents.filter(fn).length;

  const counters = {
    opsCountSuccess: countWhere(
      e => e.category === 'ssh_success'
    ),
    opsCountFailure: countWhere(
      e => ['ssh_failure', 'auth_failure'].includes(e.category)
    ),
    opsCountBan: countWhere(
      e => ['ban', 'unban'].includes(e.category)
    ),
    opsCountAuth: countWhere(
      e => e.source === 'auth.log' && e.category !== 'polling'
    ),
    opsCountF2b: countWhere(
      e => e.source === 'fail2ban.log' && e.category !== 'polling'
    ),
    opsCountPolling: Object.values(opsLogSources)
      .reduce((sum, item) => {
        const n = Number(item?.polling_sampled || 0);
        return sum + (Number.isFinite(n) && n >= 0 ? n : 0);
      }, 0)
  };

  Object.entries(counters).forEach(([id, value]) => {
    const counter = document.getElementById(id);

    if (counter) {
      counter.textContent = opsLogError ? '-' : value;
    }
  });

  if (status) {
    status.textContent = opsLogError
      ? 'Không khả dụng'
      : opsLogPartial
        ? 'Thiếu nguồn nhật ký'
        : 'Đã kết nối';

    status.className = opsLogError
      ? 'badge err'
      : opsLogPartial
        ? 'badge warn'
        : 'badge ok';
  }

  if (opsLogError) {
    el.textContent = opsLogError;

    if (summary) summary.textContent = 'Không có dữ liệu';

    return;
  }

  const filtered = rawOpsEvents.filter(event => {
    if (hidePolling && event.category === 'polling') {
      return false;
    }

    if (source !== 'all' && source !== event.source) {
      return false;
    }

    if (category !== 'all' && category !== event.category) {
      return false;
    }

    const searchable = [
      event.source,
      OPS_LOG_LABELS[event.category],
      event.message
    ].join(' ').toLowerCase();

    return !query || searchable.includes(query);
  });

  const pollingReturned = countWhere(
    e => e.category === 'polling'
  );

  if (summary) {
    let info = `${filtered.length}/${rawOpsEvents.length} bản ghi`;

    if (hidePolling) {
      info += ` | Ẩn ${pollingReturned} polling`;
    }

    if (opsLogPartial) {
      const unavailable = Object.entries(opsLogSources)
        .filter(([key, value]) => value?.available === false)
        .map(([key]) => key);

      info += ' | Nguồn lỗi: ' + (
        unavailable.join(', ') || 'Không xác định'
      );
    }

    summary.textContent = info;
  }

  if (!filtered.length) {
    el.textContent = rawOpsEvents.length
      ? 'Không có nhật ký phù hợp với bộ lọc.'
      : 'Chưa có dữ liệu nhật ký.';

    return;
  }

  el.innerHTML = filtered.map(event => {
    const label = OPS_LOG_LABELS[event.category];

    const sourceLabel = event.source === 'auth.log'
      ? 'AUTH'
      : event.source === 'fail2ban.log'
        ? 'FAIL2BAN' : 'UNKNOWN';

    return `
      <div class="ops-event ops-category-${esc(event.category)}">
        <div class="ops-event-header">
          <span class="ops-event-category">${esc(label)}</span>
          <span class="ops-event-source">${esc(sourceLabel)}</span>
        </div>
        <div class="ops-event-message">${esc(event.message)}</div>
      </div>`;
  }).join('');
}



let rawAuditLogs = [];
let auditLogError = '';

function updateAuditLogs(response) {
  rawAuditLogs = [];
  auditLogError = '';

  if (!response || response.ok !== true) {
    auditLogError = 'Không thể tải Audit Log';
  } else if (!Array.isArray(response.logs)) {
    auditLogError = 'Dữ liệu Audit Log không hợp lệ';
  } else {
    rawAuditLogs = response.logs
      .filter(x => x && typeof x === 'object')
      .map(x => ({
        id: x.id,
        timestamp: String(x.timestamp ?? ''),
        actor: String(x.actor ?? ''),
        source_ip: String(x.source_ip ?? ''),
        target_server: String(x.target_server ?? ''),
        action: String(x.action ?? ''),
        target_value: String(x.target_value ?? ''),
        reason: String(x.reason ?? ''),
        status: String(x.status ?? '').toUpperCase(),
        detail: String(x.detail ?? '')
      }));
  }

  renderAuditLogs();
}


function renderAuditLogs() {
  const body = document.getElementById('auditBody');

  if (!body || !isAdmin) return;

  const query = (
    document.getElementById('auditFilter')?.value || ''
  ).trim().toLowerCase();

  const statusFilter = (
    document.getElementById('auditStatusFilter')?.value
    || 'all'
  );

  const actionSelect = document.getElementById(
    'auditActionFilter'
  );

  const serverFilter = (
    document.getElementById('auditServerFilter')?.value
    || 'all'
  );

  const selectedAction = actionSelect?.value || 'all';

  if (actionSelect && !auditLogError) {
    const actions = [...new Set(
      rawAuditLogs.map(x => x.action).filter(Boolean)
    )].sort();

    actionSelect.replaceChildren(
      new Option('Tất cả hành động', 'all')
    );

    actions.forEach(action => {
      actionSelect.add(new Option(action, action));
    });

    if (
      selectedAction !== 'all'
      && !actions.includes(selectedAction)
    ) {
      actionSelect.add(
        new Option(selectedAction, selectedAction)
      );
    }

    actionSelect.value = selectedAction;
  }

  const counters = {
    auditTotal: rawAuditLogs.length,
    auditSuccess: rawAuditLogs.filter(
      x => x.status === 'SUCCESS'
    ).length,
    auditFailed: rawAuditLogs.filter(
      x => x.status === 'FAILED'
    ).length,
    auditDenied: rawAuditLogs.filter(
      x => x.status === 'DENIED'
    ).length
  };

  Object.entries(counters).forEach(([id, value]) => {
    const el = document.getElementById(id);

    if (el) {
      el.textContent = auditLogError ? '-' : value;
    }
  });

  const connection = document.getElementById(
    'auditLogStatus'
  );

  if (connection) {
    connection.textContent = auditLogError
      ? 'Không khả dụng'
      : 'Đã kết nối';

    connection.className = auditLogError
      ? 'badge err'
      : 'badge ok';
  }

  const count = document.getElementById('auditCount');

  if (auditLogError) {
    if (count) count.textContent = 'Không có dữ liệu';

    body.innerHTML =
      `<tr><td colspan="9">${esc(auditLogError)}</td></tr>`;

    return;
  }

  const filtered = rawAuditLogs.filter(x => {
    if (
      statusFilter !== 'all'
      && x.status !== statusFilter
    ) return false;

    if (
      selectedAction !== 'all'
      && x.action !== selectedAction
    ) return false;

    if (
      serverFilter !== 'all'
      && x.target_server !== serverFilter
    ) return false;

    const searchable = [
      x.timestamp, x.actor, x.source_ip,
      x.target_server, x.action, x.target_value,
      x.reason, x.status, x.detail
    ].join(' ').toLowerCase();

    return !query || searchable.includes(query);
  });

  if (count) {
    count.textContent =
      `${filtered.length}/${rawAuditLogs.length} bản ghi`;
  }

  if (!filtered.length) {
    body.innerHTML =
      '<tr><td colspan="9">Không có bản ghi phù hợp.</td></tr>';

    return;
  }

  body.innerHTML = filtered.map(x => {
    const badgeClass = x.status === 'SUCCESS'
      ? 'ok'
      : x.status === 'DENIED'
        ? 'warn'
        : x.status === 'FAILED'
          ? 'err' : 'neutral';

    return `
      <tr>
        <td class="mono">${esc(fmtTime(x.timestamp))}</td>
        <td><strong>${esc(x.actor)}</strong></td>
        <td class="mono">${esc(x.source_ip)}</td>
        <td>
          <span class="badge neutral">
            ${esc(x.target_server)}
          </span>
        </td>
        <td class="mono">${esc(x.action)}</td>
        <td class="mono">${esc(x.target_value)}</td>
        <td class="audit-text-cell">${esc(x.reason)}</td>
        <td>
          <span class="badge ${badgeClass}">
            ${esc(x.status)}
          </span>
        </td>
        <td class="audit-text-cell">${esc(x.detail || '-')}</td>
      </tr>`;
  }).join('');
}


function renderLogLines(elId, lines, query = '') {
  const el = document.getElementById(elId);
  const q = (query || '').trim().toLowerCase();
  const filtered = q ? lines.filter(l => l.toLowerCase().includes(q)) : lines;
  if (!filtered.length) {
    el.innerHTML = `<div style="color:var(--muted);padding:8px">${lines.length ? 'Không có dòng log nào khớp từ khóa lọc.' : 'Chưa có dữ liệu nhật ký.'}</div>`;
    return;
  }
  el.innerHTML = filtered.map(line => {
    const low = line.toLowerCase();
    let cls = 'log-line';
    if (low.includes('ban ') || low.includes('failed') || low.includes('error') || low.includes('invalid')) cls += ' log-err';
    else if (low.includes('unban') || low.includes('accepted') || low.includes('success')) cls += ' log-ok';
    else if (low.includes('warn') || low.includes('found')) cls += ' log-warn';
    return `<div class="${cls}">${esc(line)}</div>`;
  }).join('');
}

function scrollLogBottom(elId) {
  const el = document.getElementById(elId);
  el.scrollTop = el.scrollHeight;
}

function fmtTime(iso) {
  if (!iso) return '';
  return iso.replace('T', ' ').replace(/\.\d+/, '');
}

async function logout() {
  await api('/api/logout', {method: 'POST'});
  location.href = '/login';
}

async function refreshAll() {
  const btn = document.getElementById('refreshBtn');
  if (btn) btn.textContent = '↻ Đang tải...';
  try {
    const [st, f2b, ncl, opsl, aud] = await Promise.all([
      api('/api/status'),
      api('/api/fail2ban/status'),
      (isAdmin ? api('/api/logs/nextcloud') : Promise.resolve({ok: false})),
      (isAdmin ? api('/api/logs/ops') : Promise.resolve({ok: false})),
      (isAdmin ? api('/api/audit') : Promise.resolve({ok: false}))
    ]);

    if (st.ok) {
      healthGrid.innerHTML = renderHealthCard('ops', st.ops) + renderHealthCard('app', st.app);
    }
    if (f2b.ok) {
      renderF2b('f2bOps', 'cloud-ops', f2b.ops);
      renderF2b('f2bApp', 'cloud-app', f2b.app);
    }

    if (isAdmin) {
      updateNextcloudLogs(ncl);

      updateOpsLogs(opsl);

      updateAuditLogs(aud);

    }

    const now = new Date();
    document.getElementById('lastSync').textContent = 'Cập nhật: ' + now.toLocaleTimeString('vi-VN');
  } finally {
    if (btn) btn.textContent = '↻ Làm mới';
  }
}

setInterval(() => {
  const auto = document.getElementById('autoRefresh');
  if (auto && auto.checked && !document.hidden) refreshAll();
}, 15000);

refreshAll();

// TV2-04: Garage S3 monitoring

let garageLoading = false;

function garageBytes(value) {
  if (value === null || value === undefined) return 'N/A';

  const n = Number(value);
  if (!Number.isFinite(n) || n < 0) return 'N/A';

  const units = ['B', 'KiB', 'MiB', 'GiB', 'TiB'];

  let size = n;
  let i = 0;

  while (size >= 1024 && i < units.length - 1) {
    size /= 1024;
    i++;
  }

  return size.toFixed(i === 0 ? 0 : 2) + ' ' + units[i];
}


function renderGarageMetrics(m) {
  if (!m || !m.available) {
    return `
      <h4>S3 API Metrics</h4>
      <div class="badge warn">
        Metrics hiện không khả dụng
      </div>
    `;
  }

  const stats = [
    ['PutObject', m.put_object],
    ['GetObject', m.get_object],
    ['DeleteObject', m.delete_object],
    ['API Errors', m.api_errors]
  ];

  return `
    <h4>S3 API Metrics</h4>

    <div class="garage-stats">
      ${stats.map(([label, value]) => `
        <div class="garage-stat">
          <div class="garage-label">${esc(label)}</div>
          <div class="garage-value">
            ${esc(value ?? 'N/A')}
          </div>
        </div>
      `).join('')}
    </div>

    <div class="card-sub">
      Tổng yêu cầu S3: ${esc(m.total_requests ?? 'N/A')}
      | Bộ đếm có thể đặt lại khi Garage khởi động lại.
    </div>
  `;
}


function renderBucketQuota(buckets) {
  return `
    <h4>Bucket Quota Monitoring</h4>

    ${buckets.map(b => {
      const pct = b.usage_percent;

      const valid =
        typeof pct === 'number' &&
        Number.isFinite(pct) &&
        pct >= 0;

      const level = b.warning_level;

      const color =
        level === 'critical' ? '#ef4444' :
        level === 'warning' ? '#f59e0b' :
        '#22c55e';

      const badge =
        !valid ? 'neutral' :
        level === 'critical' ? 'err' :
        level === 'warning' ? 'warn' : 'ok';

      const label =
        !valid ? 'N/A' :
        level === 'critical' ? 'Nguy hiểm' :
        level === 'warning' ? 'Cảnh báo' :
        'Bình thường';

      const percentText =
        !valid ? 'N/A' :
        pct > 0 && pct < 0.01 ? '<0.01%' :
        pct.toFixed(2) + '%';

      return `
        <div class="garage-disk">
          <div class="garage-disk-head">
            <strong>${esc(b.name)}</strong>
            <span class="badge ${badge}">
              ${esc(label)}
            </span>
          </div>

          <div class="garage-disk-head">
            <span>${esc(b.size)}</span>
            <strong>${esc(percentText)}</strong>
          </div>

          <div class="garage-progress">
            <div style="
              width:${valid ? Math.min(100, pct) : 0}%;
              background:${color}">
            </div>
          </div>

          <div class="card-sub">
            Quota: ${esc(b.quota || 'N/A')}
          </div>
        </div>
      `;
    }).join('')}

    <div class="card-sub">
      Cảnh báo từ 80%, nghiêm trọng từ 95% quota.
      Tỷ lệ sử dụng là giá trị gần đúng.
    </div>
  `;
}

function renderGarage(d) {
  const disk = d.disk || {};
  const buckets = d.buckets || [];

  const healthy =
    Number(d.expected_nodes) > 0 &&
    d.healthy_nodes === d.expected_nodes;

  const badge = document.getElementById('garageBadge');

  badge.className = 'badge ' + (healthy ? 'ok' : 'err');
  badge.textContent = healthy ? 'HEALTHY' : 'DEGRADED';

  const rawPercent = disk.usage_percent;

  const usage = typeof rawPercent === 'number' &&
    Number.isFinite(rawPercent)
    ? Math.max(0, Math.min(100, rawPercent))
    : null;

  const stats = [
    ['Garage Version', d.version ? 'v' + d.version : 'N/A'],
    ['Healthy Nodes',
      (d.healthy_nodes ?? 'N/A') + '/' +
      (d.expected_nodes ?? 'N/A')],
    ['Layout Capacity', d.layout_capacity || 'N/A'],
    ['Layout Version', d.layout_version || 'N/A']
  ];

  const statsHtml = stats.map(([label, value]) => `
    <div class="garage-stat">
      <div class="garage-label">${esc(label)}</div>
      <div class="garage-value">${esc(value)}</div>
    </div>
  `).join('');

  const rows = buckets.map(b => `
    <tr>
      <td><strong>${esc(b.name)}</strong></td>
      <td>${esc(b.objects)}</td>
      <td>${esc(b.size)}</td>
      <td>${esc(b.quota || 'N/A')}</td>
    </tr>
  `).join('');

  document.getElementById('garageContent').innerHTML = `
    <div class="garage-stats">${statsHtml}</div>

    <div class="garage-disk">
      <h4>Dung lượng ổ đĩa Garage</h4>

      <div class="garage-disk-head">
        <strong>${usage === null ? 'N/A' : usage + '%'}</strong>
        <span class="mono">${esc(disk.mount || '')}</span>
      </div>

      <div class="garage-progress">
        <div style="width:${usage ?? 0}%;
          background:${disk.warning ? '#ef4444' : '#22c55e'}">
        </div>
      </div>

      <div class="card-sub">
        Đã sử dụng: ${garageBytes(disk.used_bytes)}
        | Còn trống: ${garageBytes(disk.available_bytes)}
        | Tổng: ${garageBytes(disk.total_bytes)}
      </div>

      <div style="margin-top:10px">
        <span class="badge ${
          usage === null ? 'neutral' : disk.warning ? 'err' : 'ok'
        }">
          ${
            usage === null
              ? 'Chưa xác định dung lượng'
              : disk.warning
              ? 'Cảnh báo: dung lượng từ 80%'
              : 'Dung lượng trong giới hạn an toàn'
          }
        </span>
      </div>
    </div>

    ${renderGarageMetrics(d.metrics)}
${renderBucketQuota(buckets)}
<h4>Bucket Monitoring</h4>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Bucket</th>
            <th>Objects</th>
            <th>Usage</th>
            <th>Quota</th>
          </tr>
        </thead>
        <tbody>
          ${rows || '<tr><td colspan="4">Không có dữ liệu</td></tr>'}
        </tbody>
      </table>
    </div>
  `;

  const timestamp = d.updated_at ? new Date(d.updated_at) : null;

  document.getElementById('garageUpdated').textContent =
    'Cập nhật: ' +
    (timestamp && !isNaN(timestamp.getTime())
      ? timestamp.toLocaleString('vi-VN')
      : 'N/A') +
    ' | Tự động làm mới mỗi 60 giây';
}

async function refreshGarage() {
  if (!document.getElementById('garagePanel')) return;
  if (garageLoading) return;

  garageLoading = true;

  const badge = document.getElementById('garageBadge');

  try {
    const result = await api('/api/garage/status', {
      cache: 'no-store'
    });

    if (!result.ok || !result.data) {
      throw new Error(result.error || 'Garage API unavailable');
    }

    renderGarage(result.data);

  } catch (err) {
    badge.className = 'badge err';
    badge.textContent = 'UNAVAILABLE';

    document.getElementById('garageContent').textContent =
      'Không thể tải dữ liệu Garage: ' + err.message;

    document.getElementById('garageUpdated').textContent =
      'Dữ liệu hiện không khả dụng';

  } finally {
    garageLoading = false;
  }
}

setInterval(() => {
  const auto = document.getElementById('autoRefresh');

  if (auto && auto.checked && !document.hidden) {
    refreshGarage();
  }
}, 60000);

refreshGarage();

// TV2-05: Infrastructure Monitoring

let infraLoading = false;

function infraBadge(level) {
  const levels = {
    normal: ['ok', 'NORMAL'],
    warning: ['warn', 'WARNING'],
    critical: ['err', 'CRITICAL'],
    unknown: ['neutral', 'UNKNOWN'],
    disabled: ['neutral', 'DISABLED']
  };

  const item = levels[level] || levels.unknown;

  return `<span class="badge ${item[0]}">
    ${item[1]}
  </span>`;
}


function infraOverall(d) {
  const levels = [
    d.cpu?.warning_level,
    d.memory?.warning_level,
    d.swap?.warning_level,
    d.disk?.warning_level,
    ...(d.docker?.containers || [])
      .map(c => c.warning_level),
    ...(d.system_services?.services || [])
      .map(s => s.warning_level)
  ];

  if (levels.includes('critical')) return 'critical';
  if (levels.includes('warning')) return 'warning';

  if (
    !d.docker?.available ||
    !d.system_services?.available ||
    levels.some(v =>
      !['normal', 'disabled'].includes(v)
    )
  ) {
    return 'unknown';
  }

  return 'normal';
}


function infraUptime(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) {
    return 'N/A';
  }

  const days = Math.floor(seconds / 86400);

  const hours = Math.floor(
    (seconds % 86400) / 3600
  );

  const minutes = Math.floor(
    (seconds % 3600) / 60
  );

  return `${days}d ${hours}h ${minutes}m`;
}


function infraResource(label, data, detail) {
  data = data || {};

  const raw = data.usage_percent;

  const valid =
    typeof raw === 'number' &&
    Number.isFinite(raw) &&
    raw >= 0 &&
    raw <= 100;

  const percent = valid ? raw : 0;

  const colors = {
    normal: '#22c55e',
    warning: '#f59e0b',
    critical: '#ef4444',
    unknown: '#64748b',
    disabled: '#64748b'
  };

  const color =
    colors[data.warning_level] || colors.unknown;

  return `
    <div class="infra-resource">

      <div class="infra-resource-head">
        <span>${esc(label)}</span>
        ${infraBadge(data.warning_level)}
      </div>

      <div class="infra-value">
        ${valid ? percent.toFixed(2) + '%' : 'N/A'}
      </div>

      <div class="garage-progress">
        <div style="width:${percent}%;
                    background:${color}">
        </div>
      </div>

      <div class="card-sub">
        ${esc(detail)}
      </div>

    </div>
  `;
}


function infraCapacity(d) {
  if (!d) return 'N/A';

  return garageBytes(d.used_bytes) +
    ' / ' +
    garageBytes(d.total_bytes);
}


function renderInfraServer(name, result) {

  if (!result || !result.ok || !result.data) {
    return `
      <div class="infra-server">
        <div class="infra-server-head">
          <h3>${esc(name)}</h3>
          <span class="badge err">
            UNAVAILABLE
          </span>
        </div>

        <p>Không thể thu thập dữ liệu máy chủ.</p>
      </div>
    `;
  }

  const d = result.data;

  const cpu = d.cpu || {};
  const docker = d.docker || {};
  const services = d.system_services || {};

  const overall = infraOverall(d);

  const containers = docker.containers || [];

  const activeCount = (services.services || [])
    .filter(s => s.status === 'active').length;

  const containerRows = containers.map(c => `
    <tr>
      <td>${esc(c.name)}</td>
      <td>${esc(c.status)}</td>
      <td>${esc(c.health)}</td>
      <td>${infraBadge(c.warning_level)}</td>
    </tr>
  `).join('');

  const serviceItems = (services.services || [])
    .map(s => `
      <div class="infra-service">
        <span>${esc(s.name)}</span>
        <span>${esc(s.status)}</span>
        ${infraBadge(s.warning_level)}
      </div>
    `).join('');

  const timestamp = d.updated_at
    ? new Date(d.updated_at)
    : null;

  const updated =
    timestamp && !isNaN(timestamp.getTime())
      ? timestamp.toLocaleString('vi-VN')
      : 'N/A';

  return `
    <div class="infra-server">

      <div class="infra-server-head">
        <div>
          <h3>${esc(name)}</h3>

          <div class="card-sub">
            ${esc(cpu.logical_cores ?? 'N/A')} vCPU
            | Uptime: ${esc(
              infraUptime(d.uptime_seconds)
            )}
          </div>
        </div>

        ${infraBadge(overall)}
      </div>

      <div class="infra-resource-grid">

        ${infraResource(
          'CPU Usage',
          cpu,
          'Load 1/5/15m: ' +
          [
            cpu.load_1m ?? 'N/A',
            cpu.load_5m ?? 'N/A',
            cpu.load_15m ?? 'N/A'
          ].join(' / ')
        )}

        ${infraResource(
          'RAM Usage',
          d.memory,
          infraCapacity(d.memory)
        )}

        ${infraResource(
          'System Disk',
          d.disk,
          infraCapacity(d.disk)
        )}

        ${infraResource(
          'Swap Usage',
          d.swap,
          d.swap?.enabled
            ? infraCapacity(d.swap)
            : 'Swap disabled'
        )}

      </div>

      <h4>Docker Containers</h4>

      <div class="card-sub">
        Running:
        ${esc(docker.running ?? 'N/A')}
        /
        ${esc(docker.expected ?? 'N/A')}
      </div>

      ${docker.available ? `
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Container</th>
                <th>Status</th>
                <th>Health</th>
                <th>Warning</th>
              </tr>
            </thead>

            <tbody>
              ${containerRows ||
                '<tr><td colspan="4">Không có dữ liệu</td></tr>'}
            </tbody>
          </table>
        </div>
      ` : `
        <p>Docker Monitoring Unavailable</p>
      `}

      <h4>System Services</h4>

      <div class="card-sub">
        Active:
        ${services.available ? activeCount : 'N/A'}
        /
        ${services.available
          ? (services.services || []).length
          : 'N/A'}
      </div>

      <div class="infra-services">
        ${services.available
          ? serviceItems
          : 'Service Monitoring Unavailable'}
      </div>

      <div class="card-sub"
           style="margin-top:12px">
        Cập nhật: ${esc(updated)}
      </div>

    </div>
  `;
}


async function refreshInfrastructure() {

  if (!document.getElementById('infraPanel')) {
    return;
  }

  if (infraLoading) return;

  infraLoading = true;

  const badge =
    document.getElementById('infraBadge');

  const content =
    document.getElementById('infraContent');

  const updated =
    document.getElementById('infraUpdated');

  try {

    const result = await api(
      '/api/infrastructure/status',
      {cache: 'no-store'}
    );

    if (!result || !result.app || !result.ops) {
      throw new Error(
        'Infrastructure API unavailable'
      );
    }

    const available =
      result.available_servers ?? 0;

    badge.className = 'badge ' + (
      available === 2 ? 'ok' :
      available === 1 ? 'warn' : 'err'
    );

    badge.textContent =
      available + '/2 AVAILABLE';

    content.innerHTML = `
      <div class="infra-grid">

        ${renderInfraServer(
          'CLOUD-APP',
          result.app
        )}

        ${renderInfraServer(
          'CLOUD-OPS',
          result.ops
        )}

      </div>

      <div class="card-sub"
           style="margin-top:12px">

        CPU/RAM/Disk: cảnh báo từ 80%,
        nghiêm trọng từ 95%.

        Swap: cảnh báo từ 50%,
        nghiêm trọng từ 80%.

      </div>
    `;

    updated.textContent =
      'Tự động cập nhật mỗi 30 giây';

  } catch (err) {

    badge.className = 'badge err';
    badge.textContent = 'UNAVAILABLE';

    content.textContent =
      'Không thể tải dữ liệu Infrastructure Monitoring.';

    updated.textContent =
      'Dữ liệu hiện không khả dụng';

  } finally {

    infraLoading = false;

  }
}


setInterval(() => {

  const auto =
    document.getElementById('autoRefresh');

  if (auto && auto.checked && !document.hidden) {
    refreshInfrastructure();
  }

}, 30000);


refreshInfrastructure();
