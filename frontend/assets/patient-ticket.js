// Tra cứu phiếu: GET /tickets/{ticketId}; khi đang xem, nhận WebSocket QUEUE_UPDATE của phòng khám để tự tải lại.
// Dùng: ticket.html (nhập mã) hoặc ticket.html?id=noi-tong-quat-12 (link từ phiếu khám).
// Giới hạn đã biết: mã phiếu đoán được (chuyên-khoa-số) và API chưa có mã xác minh -> ghi trong docs/API_Contract.md (Week 3).
const TICKET_RE = /^[a-z0-9-]{2,40}-\d{1,6}$/;
const CALLOUT = {
  WAITING: (t) => `Còn ${t.peopleAhead} người phía trước bạn`,
  SOON: (t) => t.peopleAhead ? `Sắp đến lượt: còn ${t.peopleAhead} người phía trước` : "Bạn là người kế tiếp, vui lòng chuẩn bị",
  CALLED: (t) => `Đến lượt bạn: mời vào ${t.room}`,
  COMPLETED: () => "Lượt khám đã hoàn thành",
  SKIPPED: () => "Lượt của bạn đã bị bỏ qua. Vui lòng liên hệ quầy hướng dẫn.",
};
const SMS_LABELS = {
  PENDING: "Chờ gửi khi còn ≤ 3 lượt",
  SENT: "Đã gửi SMS qua AWS SNS",
  FAILED: "Gửi SMS thất bại (AWS từ chối)",
  TEST_MODE_NOT_SENT: "Chế độ kiểm thử (chưa gửi SMS thật do Learner Lab chặn)",
};
let ticketId = "", accessCode = "", stopWs = null, wsQueue = null;

async function load() {
  if ($("view").hidden) $("state").replaceChildren(stateBox("loading", "Đang tra cứu phiếu…"));
  let t;
  try {
    const q = accessCode ? `?code=${encodeURIComponent(accessCode)}` : "";
    t = await api(`/tickets/${encodeURIComponent(ticketId)}${q}`);
  } catch (e) {
    $("view").hidden = true;
    document.title = "Tra cứu phiếu khám";
    const clientErr = e.status === 404 || e.status === 403 || /không tìm thấy|404|mã xác minh|403/i.test(e.message);
    const msg = e.status === 404 ? `Không tìm thấy phiếu “${ticketId}”. Kiểm tra lại mã phiếu.` : e.message;
    $("state").replaceChildren(stateBox("err", msg, clientErr ? null : load));
    return;
  }
  $("state").replaceChildren();
  const vs = viewStatus(t);
  $("callout").className = "callout " + vs;
  $("callout").replaceChildren(icon(vs === "CALLED" ? "megaphone" : vs === "COMPLETED" ? "check" : vs === "SKIPPED" ? "alert" : "clock"), el("span", {}, CALLOUT[vs](t)));
  $("clinic").textContent = t.queueName;
  $("room").textContent = t.room;
  $("number").textContent = t.displayNumber;
  $("tcode").textContent = t.ticketId;
  $("status").replaceChildren(el("span", { className: "badge " + vs }, STATUS[vs]));
  $("created").textContent = new Date(t.createdAt).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" });
  $("current").textContent = t.currentDisplay || "Chưa gọi";
  $("ahead").textContent = t.status === "WAITING" ? `${t.peopleAhead} người` : "–";
  $("wait").textContent = t.status === "WAITING" ? (t.peopleAhead ? minutesText(t.estimatedWaitMinutes) : "Bạn là người kế tiếp") : "–";
  const hasEmail = Boolean(t.emailMasked || t.emailStatus);
  $("email-l").hidden = $("email-st").hidden = !hasEmail;
  if (hasEmail) {
    const elabel = t.emailStatus === "PENDING_CONFIRMATION"
      ? "Đã gửi thư xác nhận (bấm Confirm subscription trong Gmail)"
      : t.emailStatus === "CONFIRMED"
        ? "Đã xác nhận, sẽ nhận thông báo khi còn ≤ 3 lượt"
        : t.emailStatus === "SUBSCRIBE_FAILED" ? "Đăng ký email thất bại" : (t.emailStatus || "Đã đăng ký");
    $("email-st").textContent = `${t.emailMasked || ""} · ${elabel}`;
  }
  const hasSms = Boolean(t.phoneMasked || t.smsStatus);
  $("sms-l").hidden = $("sms").hidden = !hasSms;
  if (hasSms) {
    const label = SMS_LABELS[t.smsStatus] || t.smsStatus || "PENDING";
    $("sms").textContent = `${t.phoneMasked || ""} · ${label}` + (t.smsError ? ` (${t.smsError})` : "");
  }
  $("updated").textContent = "Cập nhật lúc " + new Date().toLocaleTimeString("vi-VN");
  $("view").hidden = false;
  document.title = `${t.displayNumber} – ${STATUS[vs]}`;

  if (wsQueue !== t.queueId) {           // chỉ nghe đúng phòng khám của phiếu
    if (stopWs) stopWs();
    wsQueue = t.queueId;
    $("conn").hidden = false;
    stopWs = connectQueue(t.queueId, {
      onMessage: (m) => { if (m.type === "QUEUE_UPDATE") load(); },
      onStatus: (on, text) => { $("conn").className = "conn" + (on ? " on" : ""); $("conn").textContent = on ? "Tự cập nhật" : text; },
    });
  }
}

function lookup(code, vcode = "") {
  code = code.trim().toLowerCase();
  if (!TICKET_RE.test(code)) {
    $("view").hidden = true;
    $("state").replaceChildren(stateBox("err", "Mã phiếu không đúng định dạng. Ví dụ đúng: noi-tong-quat-12"));
    return;
  }
  ticketId = code;
  accessCode = (vcode || "").trim().toUpperCase();
  const qs = `?id=${encodeURIComponent(code)}` + (accessCode ? `&code=${encodeURIComponent(accessCode)}` : "");
  history.replaceState(null, "", qs);
  load();
}

$("form").onsubmit = (e) => { e.preventDefault(); lookup($("code").value, $("vcode").value); };
const params = new URLSearchParams(location.search);
const fromUrl = params.get("id");
const codeFromUrl = params.get("code") || "";
if (codeFromUrl) $("vcode").value = codeFromUrl;
if (fromUrl) { $("code").value = fromUrl; lookup(fromUrl, codeFromUrl); } else { $("code").focus(); }
