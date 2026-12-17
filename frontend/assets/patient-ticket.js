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
let ticketId = "", stopWs = null, wsQueue = null;

async function load() {
  if ($("view").hidden) $("state").replaceChildren(stateBox("loading", "Đang tra cứu phiếu…"));
  let t;
  try {
    t = await api(`/tickets/${encodeURIComponent(ticketId)}`);
  } catch (e) {
    $("view").hidden = true;
    document.title = "Tra cứu phiếu khám";
    const notFound = /không tìm thấy|404/i.test(e.message);
    $("state").replaceChildren(stateBox("err", notFound ? `Không tìm thấy phiếu “${ticketId}”. Kiểm tra lại mã phiếu.` : "Không tra cứu được: " + e.message, notFound ? null : load));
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

function lookup(code) {
  code = code.trim().toLowerCase();
  if (!TICKET_RE.test(code)) {
    $("view").hidden = true;
    $("state").replaceChildren(stateBox("err", "Mã phiếu không đúng định dạng. Ví dụ đúng: noi-tong-quat-12"));
    return;
  }
  ticketId = code;
  history.replaceState(null, "", `?id=${encodeURIComponent(code)}`);
  load();
}

$("form").onsubmit = (e) => { e.preventDefault(); lookup($("code").value); };
const fromUrl = new URLSearchParams(location.search).get("id");
if (fromUrl) { $("code").value = fromUrl; lookup(fromUrl); } else { $("code").focus(); }
