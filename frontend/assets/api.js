// Hàm dùng chung: gọi REST API, mở WebSocket, đồng hồ.
// Địa chỉ API đọc từ config.js (deploy.sh tự tạo sau khi triển khai, không chứa bí mật).
const CFG = window.PQS_CONFIG || {};

async function api(path, options = {}) {
  if (!CFG.API_URL) throw new Error("Chưa cấu hình API_URL trong config.js");
  const res = await fetch(CFG.API_URL + path, {
    ...options,
    // Chỉ gửi Content-Type khi có body (POST). GET không có header này là "simple request",
    // trình duyệt không gửi preflight OPTIONS (route GET không có OPTIONS -> 403, lỗi 16/12/2026).
    headers: { ...(options.body ? { "Content-Type": "application/json" } : {}), ...(options.headers || {}) },
  });
  let data = {};
  try { data = await res.json(); } catch { /* body rỗng */ }
  if (!res.ok) throw new Error(data.error || data.message || `Lỗi ${res.status}`);
  return data;
}

// Kết nối WebSocket của một phòng khám, tự nối lại khi bị ngắt
// (API Gateway đóng kết nối sau 10 phút không hoạt động hoặc tối đa 2 giờ).
function connectQueue(queueId, { onMessage, onStatus }) {
  let ws, stopped = false;
  const open = () => {
    if (!CFG.WS_URL) { onStatus(false, "Chưa cấu hình WS_URL"); return; }
    ws = new WebSocket(`${CFG.WS_URL}?queueId=${encodeURIComponent(queueId)}`);
    ws.onopen = () => onStatus(true, "Đã kết nối thời gian thực");
    ws.onmessage = (e) => { try { onMessage(JSON.parse(e.data)); } catch (err) { console.error(err); } };
    ws.onclose = () => {
      onStatus(false, "Mất kết nối, đang kết nối lại…");
      if (!stopped) setTimeout(open, 3000);
    };
  };
  open();
  return () => { stopped = true; ws && ws.close(); };
}

function startClock(el) {
  const tick = () => { el.textContent = new Date().toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit", day: "2-digit", month: "2-digit", year: "numeric" }); };
  tick(); setInterval(tick, 1000);
}

function minutesText(m) {
  if (!m) return "Bạn là người kế tiếp";
  return m < 60 ? `khoảng ${m} phút` : `khoảng ${Math.floor(m / 60)} giờ` + (m % 60 ? ` ${m % 60} phút` : "");
}

function el(tag, attrs = {}, text) {
  const e = document.createElement(tag);
  Object.assign(e, attrs);
  if (text !== undefined) e.textContent = text;
  return e;
}

// Tên file màn hình gọi số theo queueId (display/<file>.html)
const DISPLAY_FILES = { "noi-tong-quat": "noi-tong-quat", "nhi": "nhi-khoa", "tai-mui-hong": "tai-mui-hong" };

const $ = (id) => document.getElementById(id);

function timeText(iso) {
  return iso ? new Date(iso).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "–";
}

// Ô trạng thái dùng chung: kind = "loading" | "empty" | "err". retry: hàm gọi lại khi bấm "Thử lại".
function stateBox(kind, text, retry) {
  const box = el("div", { className: "state" + (kind === "err" ? " err" : "") });
  box.setAttribute("role", kind === "err" ? "alert" : "status");
  box.append(el("span", { className: kind === "loading" ? "loading" : "" }, text));
  if (retry) {
    const b = el("button", { className: "btn outline small", type: "button" }, "Thử lại");
    b.onclick = retry;
    box.append(el("br"), b);
  }
  return box;
}

// Đường dẫn tới thư mục assets (trang ở gốc hay thư mục con đều dùng được)
const ASSET_BASE = document.currentScript.src.replace(/api\.js.*$/, "");
function icon(name) {
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "i"); svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(NS, "use");
  use.setAttribute("href", `${ASSET_BASE}icons.svg#${name}`);
  svg.append(use);
  return svg;
}

// Trạng thái hiển thị của phiếu. "Sắp đến lượt" suy ra từ dữ liệu thật: đang chờ và còn ≤ 3 người phía trước
// (đúng ngưỡng NOTIFY_AHEAD = 3 của Lambda CallNext). Backend chỉ có 1 trạng thái CALLED cho "đang gọi/đang phục vụ".
const STATUS = {
  WAITING:   "Đang chờ",
  SOON:      "Sắp đến lượt",
  CALLED:    "Đang được gọi / đang khám",
  COMPLETED: "Đã hoàn thành",
  SKIPPED:   "Đã bỏ qua (vắng mặt)",
};
function viewStatus(t) {
  return t.status === "WAITING" && t.peopleAhead <= 3 ? "SOON" : t.status;
}

// Chạy fn cho từng phần tử, tối đa `limit` request cùng lúc (stage prod giới hạn 20 request/giây, burst 10)
async function mapLimit(items, limit, fn) {
  const out = new Array(items.length);
  let next = 0;
  const worker = async () => { while (next < items.length) { const i = next++; out[i] = await fn(items[i], i); } };
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return out;
}

function durationText(ms) {
  const m = Math.round(ms / 60000);
  return m < 60 ? `${m} phút` : `${Math.floor(m / 60)} giờ` + (m % 60 ? ` ${m % 60} phút` : "");
}
