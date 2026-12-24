// Màn hình gọi số (TV): tải hàng đợi bằng GET /queues/{id}, nhận số mới qua WebSocket (QUEUE_UPDATE).
// queueId lấy từ <body data-queue="…">. Trạng thái tạm dừng (isOpen) đọc từ GET /queues.
const queueId = document.body.dataset.queue;
const REFRESH_MS = 30000;   // lấy số mới không phát WebSocket -> tự tải lại định kỳ để thấy người mới vào hàng
const NEXT_COUNT = 5;
const TIPS = [
  "Uống đủ nước, khoảng 1,5–2 lít mỗi ngày nếu không có chỉ định khác của bác sĩ.",
  "Rửa tay bằng xà phòng ít nhất 20 giây trước khi ăn và sau khi đi vệ sinh.",
  "Mang theo đơn thuốc cũ và kết quả xét nghiệm gần nhất khi đi khám.",
  "Đeo khẩu trang khi ho, sốt để bảo vệ người xung quanh.",
  "Đi bộ nhẹ nhàng 30 phút mỗi ngày giúp tim mạch khỏe mạnh.",
  "Ngủ đủ 7–8 tiếng mỗi đêm giúp cơ thể hồi phục tốt hơn.",
];
let lastCalled = null, tipIdx = 0, soundOn = localStorage.getItem("pqs-sound") === "1", audio = null;
startClock($("clock"));

// ---- Âm báo: 2 nốt ngắn, nhỏ, phát 1 lần cho mỗi số mới. Trình duyệt chỉ cho phát âm thanh sau khi người dùng bấm. ----
function chime() {
  if (!soundOn || !audio) return;
  const t0 = audio.currentTime;
  [[660, 0], [880, 0.35]].forEach(([f, dt]) => {
    const o = audio.createOscillator(), g = audio.createGain();
    o.frequency.value = f;
    g.gain.setValueAtTime(0.0001, t0 + dt);
    g.gain.exponentialRampToValueAtTime(0.12, t0 + dt + 0.03);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dt + 0.6);
    o.connect(g).connect(audio.destination);
    o.start(t0 + dt); o.stop(t0 + dt + 0.65);
  });
}
function showSound() {
  $("sound").setAttribute("aria-pressed", String(soundOn));
  $("sound").querySelector("use").setAttribute("href", ASSET_BASE + "icons.svg#" + (soundOn ? "volume" : "mute"));
  $("sound").lastChild.textContent = soundOn ? "Tắt âm báo" : "Bật âm báo";
}
$("sound").onclick = () => {
  soundOn = !soundOn;
  localStorage.setItem("pqs-sound", soundOn ? "1" : "0");
  if (soundOn) { audio = audio || new AudioContext(); audio.resume(); chime(); }
  showSound();
};
// Đã bật từ lần trước: AudioContext cần một lần chạm/bấm bất kỳ trên trang mới phát được
if (soundOn) document.addEventListener("pointerdown", () => { audio = audio || new AudioContext(); audio.resume(); }, { once: true });
showSound();

function render(q) {
  $("title").textContent = q.queueName;
  $("roomtag").textContent = q.room;
  document.title = `Màn hình gọi số – ${q.queueName}`;
  $("called").textContent = q.currentDisplay || "—";
  $("called").classList.toggle("idle", !q.currentDisplay);
  $("announce").textContent = q.currentDisplay
    ? `Mời bệnh nhân số ${q.currentDisplay} vào ${q.room}`
    : "Chưa gọi số nào. Vui lòng chờ.";
  $("when").textContent = q.lastCalledAt ? `Gọi lúc ${timeText(q.lastCalledAt)}` : "";

  $("first").replaceChildren(...q.waiting.slice(0, NEXT_COUNT).map((w, i) => {
    const li = el("li", {}, w.displayNumber);
    li.append(el("small", {}, i === 0 ? "kế tiếp" : `sau ${i} lượt`));
    return li;
  }));
  $("empty").hidden = q.waiting.length > 0;
  $("count").textContent = q.waitingCount;
  $("avg").textContent = q.avgServiceMinutes;
  $("updated").textContent = "Cập nhật lúc " + new Date().toLocaleTimeString("vi-VN");

  if (q.isOpen !== undefined) {
    const paused = q.isOpen === false;
    $("notice").classList.toggle("alert", paused);
    $("noticeText").textContent = paused
      ? `${q.queueName} tạm dừng nhận số mới. Người đã có số vẫn được gọi theo thứ tự.`
      : `${q.queueName} đang tiếp nhận bệnh nhân tại ${q.room}.`;
  }

  if ((lastCalled !== null && q.currentNumber !== lastCalled) || q.recall === true) {
    $("called").classList.remove("flash"); void $("called").offsetWidth; $("called").classList.add("flash");
    chime();
  }
  lastCalled = q.currentNumber;
}

async function refreshNotice() {
  try {
    const { queues } = await api("/queues");
    const q = queues.find((x) => x.queueId === queueId);
    if (!q) return;
    const paused = q.isOpen === false;
    $("notice").classList.toggle("alert", paused);
    $("noticeText").textContent = paused
      ? `${q.queueName} tạm dừng nhận số mới. Người đã có số vẫn được gọi theo thứ tự.`
      : `${q.queueName} đang tiếp nhận bệnh nhân tại ${q.room}.`;
  } catch { /* giữ thông báo cũ, lỗi mạng đã hiện ở chân trang */ }
}

async function refresh() {
  try { render(await api(`/queues/${queueId}`)); }
  catch (e) { $("updated").textContent = "Lỗi tải hàng đợi: " + e.message; if (lastCalled === null) $("announce").textContent = "Không tải được dữ liệu. Đang thử lại…"; }
  refreshNotice();
}

function nextTip() { $("tip").textContent = TIPS[tipIdx++ % TIPS.length]; }
nextTip();
setInterval(nextTip, 20000);

refresh();
connectQueue(queueId, {
  onMessage: (msg) => { if (msg.type === "QUEUE_UPDATE") render(msg); },
  onStatus: (on, text) => {
    $("conn").className = "conn" + (on ? " on" : ""); $("conn").textContent = text;
    if (on) refresh();   // nối lại -> đồng bộ lại phòng khi lỡ tin nhắn
  },
});
setInterval(refresh, REFRESH_MS);
