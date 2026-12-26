// Dashboard nhân viên y tế (Week 3/4):
//   GET /queues, GET /queues/{id} (công khai)
//   GET /queues/{id}/statistics, GET /queues/{id}/tickets, POST /queues/{id}/call-next, PATCH /queues/{id} (cần Authorization: Bearer <token>)
//   + WebSocket QUEUE_UPDATE.
// Mọi trạng thái hiển thị đều đọc lại từ backend sau mỗi thao tác; không tự đổi trạng thái trên giao diện.
startClock($("clock"));

const VIEWS = { overview: "Tổng quan", queue: "Quản lý hàng đợi", clinics: "Quản lý phòng khám", stats: "Thống kê lượt khám" };
const POLL_MS = 15000;       // lấy số mới không phát WebSocket -> tải lại định kỳ
const TICKET_WINDOW = 200;   // Week 4: tăng lên 200 (tối đa của API GET /queues/{id}/tickets) để hiển thị toàn bộ phiếu
const SHIFTS = [["Sáng (07–12)", 7, 12], ["Chiều (12–17)", 12, 17]];

let queues = [], sums = {}, stats = {}, tickets = {}, view = "overview", queueId = null;
let stopWs = null, busy = false, filter = "ALL", loaded = false;

// ---------- tiện ích ----------
function feed(text, kind = "") {
  const ul = $("feed");
  if (!ul.dataset.used) { ul.replaceChildren(); ul.dataset.used = "1"; }
  const li = el("li");
  li.append(el("time", {}, new Date().toLocaleTimeString("vi-VN")), el("span", { className: kind }, text));
  ul.prepend(li);
  while (ul.children.length > 50) ul.lastChild.remove();
}
function kpi(label, value, iconName, cls = "", sub = "") {
  const d = el("div", { className: "kpi " + cls });
  const l = el("span", { className: "label" }); l.append(icon(iconName), label);
  d.append(l, el("b", {}, value));
  if (sub) d.append(el("small", {}, sub));
  return d;
}
function table(id, head, rows) {
  const t = $(id);
  const thead = el("thead"), tr = el("tr");
  head.forEach((h) => tr.append(el("th", { scope: "col" }, h)));
  thead.append(tr);
  const tb = el("tbody");
  rows.forEach((cells) => {
    const r = el("tr");
    cells.forEach((c) => { const td = el("td"); c instanceof Node ? td.append(c) : (td.textContent = c); r.append(td); });
    tb.append(r);
  });
  t.replaceChildren(thead, tb);
}
const badge = (cls, text) => el("span", { className: "badge " + cls }, text);
const isToday = (iso) => iso && new Date(iso).toDateString() === new Date().toDateString();

// Thời gian chờ thực tế = calledAt − createdAt, trung bình các phiếu lấy số và được gọi trong hôm nay
// (bỏ phiếu lấy từ hôm trước: thời gian qua đêm không phải thời gian chờ thật)
function avgWait(list) {
  const done = list.filter((t) => t.calledAt && isToday(t.calledAt) && isToday(t.createdAt));
  if (!done.length) return null;
  return { ms: done.reduce((s, t) => s + (new Date(t.calledAt) - new Date(t.createdAt)), 0) / done.length, n: done.length };
}

// ---------- tải dữ liệu & phiên đăng nhập ----------
function updateAuthUI() {
  const authed = Boolean(getStaffToken());
  $("loginPanel").hidden = authed;
  $("logoutBtn").hidden = !authed;
  $("reload").hidden = !authed;
  $("staffUser").hidden = !authed;
  if (authed) $("staffUser").textContent = `Nhân viên: ${getStaffUser()}`;
  else $("updated").textContent = "Chưa đăng nhập";
}

function requireLogin(reasonText) {
  setStaffSession("", "");
  if (stopWs) { stopWs(); stopWs = null; }
  tickets = {}; sums = {}; stats = {}; loaded = false;
  for (const s of document.querySelectorAll("[data-view]")) s.hidden = true;
  $("conn").hidden = true;
  $("state").replaceChildren();
  updateAuthUI();
  if (reasonText) {
    $("loginMsg").className = "notice err";
    $("loginMsg").replaceChildren(icon("alert"), el("span", {}, reasonText));
  }
  $("loginUser").focus();
}

async function loadQueues() {
  ({ queues } = await api("/queues"));
  await Promise.all(queues.map(async (q) => {
    const prev = sums[q.queueId];
    const [s, st] = await Promise.all([
      api(`/queues/${q.queueId}`),
      api(`/queues/${q.queueId}/statistics`, { staff: true }),
    ]);
    sums[q.queueId] = s; stats[q.queueId] = st;
    if (prev && s.lastIssued > prev.lastIssued) {
      const n = s.lastIssued - prev.lastIssued;
      feed(`${q.queueName}: có ${n} số mới (đến ${s.waiting.length ? s.waiting[s.waiting.length - 1].displayNumber : "#" + s.lastIssued})`, "ok");
    }
    if (prev && prev.waitingCount > 0 && s.waitingCount === 0) feed(`${q.queueName}: hàng đợi đã hết người chờ`, "warn");
    if (prev && (prev.lastIssued !== s.lastIssued || prev.currentNumber !== s.currentNumber)) delete tickets[q.queueId];
  }));
}

async function loadTickets(id) {
  // Week 3: dùng 1 request GET /queues/{id}/tickets thay cho 40 request GET /tickets/{id}
  const data = await api(`/queues/${id}/tickets?limit=${TICKET_WINDOW}`, { staff: true });
  tickets[id] = data.tickets || [];
}

// Chỉ chạy một lần tải tại một thời điểm (WebSocket + sau thao tác + poll có thể trùng nhau) -> tránh thông báo lặp
let inflight = null, again = false;
function refresh(reason) {
  if (inflight) { again = true; return inflight; }
  inflight = doRefresh(reason).finally(() => { inflight = null; if (again) { again = false; refresh(); } });
  return inflight;
}

async function doRefresh(reason) {
  if (!getStaffToken()) {
    updateAuthUI();
    return;
  }
  try {
    await loadQueues();
    if (view === "queue" && queueId && !tickets[queueId]) await loadTickets(queueId);
    if (view === "stats" || view === "overview") await Promise.all(queues.filter((q) => !tickets[q.queueId]).map((q) => loadTickets(q.queueId)));
    loaded = true;
    $("state").replaceChildren();
    render();
    $("updated").textContent = "Dữ liệu cập nhật lúc " + new Date().toLocaleTimeString("vi-VN");
  } catch (e) {
    if (e.status === 401 || e.status === 403) {
      requireLogin("Phiên đăng nhập nhân viên đã hết hạn hoặc không hợp lệ. Vui lòng đăng nhập lại.");
      return;
    }
    if (!loaded) $("state").replaceChildren(stateBox("err", "Không tải được dữ liệu: " + e.message, () => refresh()));
    else { $("updated").textContent = "Lỗi tải lại: " + e.message; if (reason !== "poll") feed("Lỗi tải dữ liệu: " + e.message, "err"); }
  }
}

// ---------- hiển thị ----------
function render() {
  for (const s of document.querySelectorAll("[data-view]")) s.hidden = !loaded || s.dataset.view !== view;
  for (const a of document.querySelectorAll("[data-nav]")) a.dataset.nav === view ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
  $("title").textContent = VIEWS[view];
  if (!loaded || (view === "queue" && !sums[queueId])) return;   // chưa chọn phòng khám
  ({ overview: renderOverview, queue: renderQueue, clinics: renderClinics, stats: renderStats })[view]();
}

function totals() {
  const t = { issued: 0, WAITING: 0, CALLED: 0, COMPLETED: 0, SKIPPED: 0 };
  for (const q of queues) { const st = stats[q.queueId]; t.issued += st.totalIssued; for (const k of ["WAITING", "CALLED", "COMPLETED", "SKIPPED"]) t[k] += st.byStatus[k]; }
  return t;
}

function renderOverview() {
  const t = totals();
  const all = queues.flatMap((q) => tickets[q.queueId] || []);
  const w = avgWait(all);
  $("ov-kpis").replaceChildren(
    kpi("Tổng phiếu đã cấp", t.issued, "ticket", "", `${queues.length} phòng khám`),
    kpi("Đang chờ", t.WAITING, "clock", "waiting"),
    kpi("Đang phục vụ", t.CALLED, "megaphone", "serving"),
    kpi("Đã hoàn thành", t.COMPLETED, "check", "done"),
    kpi("Bỏ qua lượt", t.SKIPPED, "skip", "skipped"),
    kpi("Chờ thực tế TB", w ? durationText(w.ms) : "–", "chart", "", w ? `hôm nay, ${w.n} lượt đã gọi` : "chưa có lượt gọi hôm nay"));
  table("ov-table", ["Phòng khám", "Trạng thái", "Đang gọi", "Đang chờ", "Chờ dự kiến"], queues.map((q) => {
    const s = sums[q.queueId];
    return [`${q.queueName} · ${q.room}`, badge(q.isOpen === false ? "paused" : "open", q.isOpen === false ? "Tạm dừng" : "Đang nhận số"),
            s.currentDisplay || "–", s.waitingCount, s.waitingCount ? minutesText(s.estimatedWaitMinutesForNewTicket) : "–"];
  }));
}

function renderQueue() {
  const q = queues.find((x) => x.queueId === queueId);
  const s = sums[queueId], st = stats[queueId], list = tickets[queueId] || [];
  const serving = st.byStatus.CALLED > 0;            // số đang gọi chưa được ghi hoàn thành / bỏ qua
  const w = avgWait(list);
  $("q-kpis").replaceChildren(
    kpi("Tổng phiếu đã cấp", st.totalIssued, "ticket"),
    kpi("Đang chờ", s.waitingCount, "clock", "waiting", s.waitingCount ? `chờ dự kiến ${minutesText(s.estimatedWaitMinutesForNewTicket)}` : "không có người chờ"),
    kpi("Đang phục vụ", serving ? s.currentDisplay : "–", "megaphone", "serving"),
    kpi("Đã hoàn thành", st.byStatus.COMPLETED, "check", "done"),
    kpi("Bỏ qua lượt", st.byStatus.SKIPPED, "skip", "skipped"),
    kpi("Chờ thực tế TB", w ? durationText(w.ms) : "–", "chart", "", w ? `hôm nay, ${w.n} lượt` : "chưa có lượt gọi hôm nay"));

  $("s-number").textContent = s.currentDisplay || "—";
  $("s-badge").className = "badge " + (serving ? "CALLED" : s.currentDisplay ? "COMPLETED" : "");
  $("s-badge").textContent = serving ? "Đang phục vụ" : s.currentDisplay ? "Đã xong lượt" : "Chưa gọi số nào";
  $("s-time").textContent = s.lastCalledAt ? `gọi lúc ${timeText(s.lastCalledAt)}` : "";
  $("b-next").disabled = busy || s.waitingCount === 0;   // tạm dừng chỉ chặn lấy số mới, vẫn gọi tiếp người đã chờ
  $("b-next").lastChild.textContent = s.waitingCount ? `Gọi số tiếp theo (${s.waiting[0].displayNumber})` : "Không còn người chờ";
  $("b-skip").disabled = busy || !serving || s.waitingCount === 0;
  $("b-recall").disabled = busy || !serving;
  $("b-finish").disabled = busy || !serving;
  const isOpen = q ? q.isOpen !== false : true;
  $("b-toggle").disabled = busy;
  $("b-toggle").lastChild.textContent = isOpen ? "Tạm dừng nhận số" : "Mở lại nhận số";
  $("openDisplay").href = `../display/${DISPLAY_FILES[queueId] || queueId}.html`;

  // Bảng phiếu
  const waitingSorted = list.filter((x) => x.status === "WAITING").sort((a, b) => a.ticketNumber - b.ticketNumber);
  const pos = new Map(waitingSorted.map((w2, i) => [w2.ticketNumber, i + 1]));
  const term = $("search").value.trim().toLowerCase();
  const rows = list.filter((t) => (filter === "ALL" || t.status === filter) &&
                                  (!term || t.ticketId.includes(term) || t.displayNumber.toLowerCase().includes(term)));
  $("t-note").textContent = `${rows.length}/${list.length} phiếu · đọc lúc ${new Date().toLocaleTimeString("vi-VN")}`;
  if (!list.length) { $("t-box").replaceChildren(stateBox(tickets[queueId] ? "empty" : "loading", tickets[queueId] ? "Chưa có phiếu nào." : "Đang tải danh sách phiếu…")); return; }
  if (!rows.length) { $("t-box").replaceChildren(stateBox("empty", "Không có phiếu khớp bộ lọc.")); return; }
  const t = el("table", { className: "tbl", id: "t-table" });
  $("t-box").replaceChildren(t);
  const refNum = Math.max(s.currentNumber || 0, s.maxCalledNumber || 0);
  table("t-table", ["Số thứ tự", "Thời gian lấy số", "Vị trí", "Trạng thái", "Thao tác"], rows.map((x) => {
    const vs = x.status === "WAITING" && pos.get(x.ticketNumber) <= 3 ? "SOON" : x.status;
    const codeParam = x.accessCode ? `&code=${encodeURIComponent(x.accessCode)}` : "";
    const link = el("a", { href: `../patient/ticket.html?id=${encodeURIComponent(x.ticketId)}${codeParam}`, target: "_blank", rel: "noopener" }, "Xem phiếu");
    const actions = el("span");
    actions.style.cssText = "display:inline-flex;gap:8px;align-items:center;flex-wrap:wrap";
    actions.append(link);
    if (x.status === "SKIPPED") {
      const late = Math.max(0, refNum - x.ticketNumber);
      if (late <= 10) {
        const btn = el("button", { className: "btn outline small", type: "button", disabled: busy, title: `Gọi lại phiếu đến trễ (trễ ${late}/10 lượt)` }, "Gọi lại");
        btn.onclick = () => recallSkipped(x, late);
        actions.append(btn);
      } else {
        actions.append(el("small", { className: "muted", title: `Đã trễ ${late} lượt (tối đa 10 lượt)` }, `Quá 10 lượt`));
      }
    }
    return [x.displayNumber, new Date(x.createdAt).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" }),
            x.status === "WAITING" ? `Thứ ${pos.get(x.ticketNumber) ?? "?"}` : "–", badge(vs, STATUS[vs]), actions];
  }));
  t.querySelectorAll("tbody tr").forEach((tr, i) => { if (rows[i].status === "CALLED") tr.className = "current"; });
}

function renderClinics() {
  table("cl-table", ["Phòng khám", "Mã (prefix)", "Phòng", "Khám TB", "Trạng thái", "Đang gọi", "Đang chờ", "Thao tác"], queues.map((q) => {
    const s = sums[q.queueId];
    const open = q.isOpen !== false;
    const btn = el("button", { className: "btn outline small", type: "button", disabled: busy });
    btn.append(icon("pause"), open ? "Tạm dừng" : "Mở lại");
    btn.onclick = () => toggleQueueOpen(q.queueId, !open);
    return [q.queueName, q.prefix, q.room, `${q.avgServiceMinutes} phút`, badge(open ? "open" : "paused", open ? "Đang nhận số" : "Tạm dừng"),
            s.currentDisplay || "–", s.waitingCount, btn];
  }));
}

function renderStats() {
  table("st-table", ["Phòng khám", "Đã cấp", "Đang chờ", "Đang phục vụ", "Hoàn thành", "Bỏ qua", "Tỉ lệ hoàn thành", "Chờ thực tế TB (hôm nay)"], queues.map((q) => {
    const st = stats[q.queueId], b = st.byStatus, w = avgWait(tickets[q.queueId] || []);
    const finished = b.COMPLETED + b.SKIPPED;
    return [q.queueName, st.totalIssued, b.WAITING, b.CALLED, b.COMPLETED, b.SKIPPED,
            finished ? Math.round(100 * b.COMPLETED / finished) + "%" : "–", w ? `${durationText(w.ms)} (${w.n} lượt)` : "–"];
  }));
  // Theo ca hôm nay: đếm phiếu cấp và phiếu được gọi theo giờ trong ngày
  const shiftOf = (iso) => { const h = new Date(iso).getHours(); const s = SHIFTS.find(([, a, b]) => h >= a && h < b); return s ? s[0] : "Ngoài giờ"; };
  const names = [...SHIFTS.map((s) => s[0]), "Ngoài giờ"];
  const rows = [];
  for (const q of queues) {
    const list = tickets[q.queueId] || [];
    for (const n of names) {
      const issued = list.filter((t) => isToday(t.createdAt) && shiftOf(t.createdAt) === n).length;
      const called = list.filter((t) => t.calledAt && isToday(t.calledAt) && shiftOf(t.calledAt) === n).length;
      if (issued || called) rows.push([q.queueName, n, issued, called]);
    }
  }
  $("sh-note").textContent = `${new Date().toLocaleDateString("vi-VN")} · tối đa ${TICKET_WINDOW} phiếu gần nhất mỗi phòng`;
  if (rows.length) table("sh-table", ["Phòng khám", "Ca", "Phiếu cấp", "Lượt đã gọi"], rows);
  else $("sh-table").replaceChildren(el("caption", { className: "muted" }, "Hôm nay chưa có phiếu nào."));
}

// ---------- thao tác ----------
async function callNext(action) {
  const s = sums[queueId];
  if (busy) return;
  if ((action === "complete" || action === "skip") && !s.waitingCount) { feed("Không còn người chờ để gọi", "warn"); return; }
  if (action === "skip" && !confirm(`Ghi số ${s.currentDisplay} là vắng mặt (bỏ qua lượt) và gọi số tiếp theo?`)) return;
  if (action === "finish" && !confirm(`Hoàn thành lượt ${s.currentDisplay} mà không gọi số mới?`)) return;
  busy = true; renderQueue();
  $("msg").className = "notice info"; $("msg").replaceChildren(icon("info"), el("span", { className: "loading" }, "Đang gửi yêu cầu…"));
  try {
    const r = await api(`/queues/${queueId}/call-next`, { method: "POST", staff: true, body: JSON.stringify({ action }) });
    let text;
    if (action === "recall") {
      text = `Đã gọi lại ${r.called.displayNumber}, gửi tới ${r.websocket.sent} màn hình.`;
    } else if (action === "finish") {
      text = `Đã hoàn thành lượt ${r.finished.displayNumber} (không gọi số mới), gửi tới ${r.websocket.sent} màn hình.`;
    } else {
      const prev = r.previous ? `${s.currentDisplay} → ${r.previous.status === "SKIPPED" ? "bỏ qua (vắng mặt)" : "hoàn thành"}. ` : "";
      const smsNote = (r.sms && r.sms.length)
        ? `, SMS: ${r.sms.map((x) => `${x.displayNumber} (${x.status})`).join(", ")}`
        : "";
      text = `${prev}Đã gọi ${r.called.displayNumber}, gửi tới ${r.websocket.sent} màn hình`
        + (r.notified.length ? `, email SNS: ${r.notified.join(", ")}` : "")
        + smsNote + ".";
    }
    $("msg").className = "notice ok"; $("msg").replaceChildren(icon("check"), el("span", {}, text));
    feed(text, "ok");
  } catch (e) {
    const text = /409/.test(e.message) || /người khác|không còn|không có số/i.test(e.message) ? `${e.message}. Dữ liệu đã được tải lại.` : `Thao tác không thành công: ${e.message}`;
    $("msg").className = "notice err"; $("msg").replaceChildren(icon("alert"), el("span", {}, text));
    feed(text, "err");
  }
  busy = false;
  delete tickets[queueId];
  await refresh();
}

async function recallSkipped(ticket, late) {
  const s = sums[queueId], st = stats[queueId];
  if (busy) return;
  const serving = st && st.byStatus.CALLED > 0;
  const note = serving ? ` (Số đang phục vụ ${s.currentDisplay} sẽ được ghi Hoàn thành.)` : "";
  if (!confirm(`Gọi lại phiếu đã bỏ qua ${ticket.displayNumber} (trễ ${late}/10 lượt)?${note}`)) return;
  busy = true; renderQueue();
  $("msg").className = "notice info"; $("msg").replaceChildren(icon("info"), el("span", { className: "loading" }, `Đang gọi lại ${ticket.displayNumber}…`));
  try {
    const r = await api(`/queues/${queueId}/call-next`, {
      method: "POST",
      staff: true,
      body: JSON.stringify({ action: "recall-skipped", ticketNumber: ticket.ticketNumber }),
    });
    const prev = r.previous ? `${s.currentDisplay} → hoàn thành. ` : "";
    const text = `${prev}Đã gọi lại phiếu bỏ qua ${r.called.displayNumber} (trễ ${r.lateTurns} lượt), gửi tới ${r.websocket.sent} màn hình.`;
    $("msg").className = "notice ok"; $("msg").replaceChildren(icon("check"), el("span", {}, text));
    feed(text, "ok");
  } catch (e) {
    const text = `Không gọi lại được ${ticket.displayNumber}: ${e.message}`;
    $("msg").className = "notice err"; $("msg").replaceChildren(icon("alert"), el("span", {}, text));
    feed(text, "err");
  }
  busy = false;
  delete tickets[queueId];
  await refresh();
}

async function toggleQueueOpen(id, nextOpen) {
  if (busy) return;
  const q = queues.find((x) => x.queueId === id);
  const name = q ? q.queueName : id;
  const verb = nextOpen ? "Mở lại nhận số" : "Tạm dừng nhận số";
  if (!confirm(`${verb} cho phòng khám ${name}?`)) return;
  busy = true; render();
  if (view === "queue") {
    $("msg").className = "notice info"; $("msg").replaceChildren(icon("info"), el("span", { className: "loading" }, "Đang cập nhật trạng thái phòng khám…"));
  }
  try {
    const r = await api(`/queues/${id}`, { method: "PATCH", staff: true, body: JSON.stringify({ isOpen: nextOpen }) });
    const text = `${name}: đã ${nextOpen ? "mở lại" : "tạm dừng"} nhận số (gửi tới ${r.websocket.sent} màn hình).`;
    if (view === "queue") { $("msg").className = "notice ok"; $("msg").replaceChildren(icon("check"), el("span", {}, text)); }
    feed(text, nextOpen ? "ok" : "warn");
  } catch (e) {
    const text = `Không đổi được trạng thái ${name}: ${e.message}`;
    if (view === "queue") { $("msg").className = "notice err"; $("msg").replaceChildren(icon("alert"), el("span", {}, text)); }
    feed(text, "err");
  }
  busy = false;
  await refresh();
}

function connectWs() {
  if (stopWs) stopWs();
  $("conn").hidden = false;
  let wasOn = null;
  // Chỉ nghe đúng phòng khám đang quản lý; QUEUE_UPDATE đến khi có nhân viên (kể cả ở máy khác) gọi số
  stopWs = connectQueue(queueId, {
    onMessage: (m) => { if (m.type === "QUEUE_UPDATE") { delete tickets[queueId]; refresh(); } },
    onStatus: (on, text) => {
      $("conn").className = "conn meta" + (on ? " on" : "");
      $("conn").textContent = on ? "Thời gian thực" : "Mất kết nối";
      if (wasOn !== null && on !== wasOn) feed(on ? "WebSocket đã kết nối lại" : "WebSocket mất kết nối, đang kết nối lại…", on ? "ok" : "warn");
      wasOn = on;
    },
  });
}

function selectQueue(id) {
  queueId = id;
  history.replaceState(null, "", `#queue`);
  const q = queues.find((x) => x.queueId === id);
  if (q && q.isOpen === false) feed(`${q.queueName} đang tạm dừng nhận số`, "warn");
  connectWs();
  refresh();
}

function go(hash) {
  view = VIEWS[hash] ? hash : "overview";
  render();
  if (view === "queue" && !queueId && queues.length) { $("queue").value = queues[0].queueId; selectQueue(queues[0].queueId); return; }
  refresh();
}

// ---------- khởi động ----------
async function init() {
  updateAuthUI();
  if (!getStaffToken()) {
    $("loginUser").focus();
    return;
  }
  $("state").replaceChildren(stateBox("loading", "Đang tải dữ liệu từ AWS…"));
  try {
    await loadQueues();
  } catch (e) {
    if (e.status === 401 || e.status === 403) {
      requireLogin("Phiên đăng nhập đã hết hạn hoặc chưa hợp lệ. Vui lòng đăng nhập lại.");
      return;
    }
    $("state").replaceChildren(stateBox("err", "Không tải được dữ liệu: " + e.message, init));
    return;
  }
  if (!queues.length) { $("state").replaceChildren(stateBox("empty", "Chưa có phòng khám nào trong bảng pqs-Queues.")); return; }
  $("queue").replaceChildren(...queues.map((q) => el("option", { value: q.queueId }, `${q.queueName} (${q.room})`)));
  const fromUrl = new URLSearchParams(location.search).get("queueId");
  if (fromUrl && queues.some((q) => q.queueId === fromUrl)) { $("queue").value = fromUrl; queueId = fromUrl; connectWs(); view = "queue"; }
  for (const q of queues) if (q.isOpen === false) feed(`${q.queueName} đang tạm dừng nhận số`, "warn");
  go(view === "queue" ? "queue" : location.hash.slice(1));
}

$("loginForm").onsubmit = async (e) => {
  e.preventDefault();
  const username = $("loginUser").value.trim();
  const password = $("loginPass").value;
  if (!username || !password) return;
  $("loginSubmit").disabled = true;
  $("loginMsg").className = "notice info";
  $("loginMsg").replaceChildren(icon("info"), el("span", { className: "loading" }, "Đang xác thực…"));
  try {
    const r = await api("/staff/login", { method: "POST", body: JSON.stringify({ username, password }) });
    setStaffSession(r.token, r.username);
    $("loginPass").value = "";
    $("loginMsg").replaceChildren(); $("loginMsg").className = "notice";
    tickets = {}; sums = {}; stats = {}; loaded = false;
    await init();
  } catch (err) {
    $("loginMsg").className = "notice err";
    $("loginMsg").replaceChildren(icon("alert"), el("span", {}, err.message));
  }
  $("loginSubmit").disabled = false;
};
$("logoutBtn").onclick = () => requireLogin("");

window.addEventListener("hashchange", () => go(location.hash.slice(1)));
$("queue").onchange = () => selectQueue($("queue").value);
$("reload").onclick = () => { if (!getStaffToken()) { $("loginUser").focus(); return; } tickets = {}; refresh(); };
$("b-next").onclick = () => callNext("complete");
$("b-skip").onclick = () => callNext("skip");
$("b-recall").onclick = () => callNext("recall");
$("b-finish").onclick = () => callNext("finish");
$("b-toggle").onclick = () => {
  const q = queues.find((x) => x.queueId === queueId);
  toggleQueueOpen(queueId, q ? q.isOpen === false : false);
};
$("search").oninput = () => renderQueue();
document.querySelectorAll("[data-filter]").forEach((b) => {
  b.onclick = () => {
    filter = b.dataset.filter;
    document.querySelectorAll("[data-filter]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    renderQueue();
  };
});
setInterval(() => { if (!busy && !document.hidden && loaded) refresh("poll"); }, POLL_MS);
init();
