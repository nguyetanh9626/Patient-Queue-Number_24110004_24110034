// Kiosk người bệnh.
// API thật: GET /queues (chuyên khoa, isOpen), GET /queues/{id} (đang chờ, thời gian chờ),
//           POST /queues/{id}/tickets (cấp số bằng atomic counter trong DynamoDB).
// Lịch hẹn: data/appointments-demo.json – DỮ LIỆU THỬ NGHIỆM, chỉ để minh họa luồng "Đã có lịch hẹn".
const STEPS = ["mode", "clinic", "confirm", "done"];
const VN_PHONE_RE = /^(0|\+?84)[35789]\d{8}$/;
const EMAIL_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;
let mode = null, appt = null, selected = null, summary = null, busy = false;

function showStep(step) {
  for (const s of STEPS) $("s-" + s).hidden = s !== step;
  const idx = STEPS.indexOf(step);
  document.querySelectorAll("#stepper li").forEach((li) => {
    const i = STEPS.indexOf(li.dataset.step);
    li.classList.toggle("done", i < idx);
    if (i === idx) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
  });
  // Người có lịch hẹn bỏ qua bước chọn chuyên khoa
  document.querySelector('#stepper li[data-step="clinic"]').hidden = mode === "appt";
  let n = 0;
  document.querySelectorAll("#stepper li").forEach((li) => { if (!li.hidden) li.firstChild.textContent = ++n; });
  window.scrollTo({ top: 0 });
}

function notice(id, kind, text) {
  const box = $(id);
  box.className = "notice " + kind;
  box.replaceChildren();
  if (text) box.append(icon(kind === "ok" ? "check" : kind === "info" ? "info" : "alert"), el("span", {}, text));
}

// ---------- Bước 1 ----------
$("c-walk").onclick = () => {
  mode = "walk"; appt = null;
  $("c-walk").setAttribute("aria-pressed", "true"); $("c-appt").setAttribute("aria-pressed", "false");
  $("apptForm").hidden = true;
  showStep("clinic");
  loadClinics();
};
$("c-appt").onclick = () => {
  $("c-appt").setAttribute("aria-pressed", "true"); $("c-walk").setAttribute("aria-pressed", "false");
  $("apptForm").hidden = false;
  $("apptCode").focus();
};

$("apptForm").onsubmit = async (e) => {
  e.preventDefault();
  const code = $("apptCode").value.trim().toUpperCase();
  if (!code) { notice("apptMsg", "err", "Vui lòng nhập mã lịch hẹn."); return; }
  notice("apptMsg", "info", "Đang kiểm tra mã…");
  try {
    const demo = await (await fetch("../data/appointments-demo.json")).json();
    const found = demo.appointments.find((a) => a.code === code);
    if (!found) { notice("apptMsg", "err", `Không tìm thấy lịch hẹn “${code}”. Kiểm tra lại mã, hoặc chọn “Đến khám trực tiếp”.`); return; }
    const { queues } = await api("/queues");
    const q = queues.find((x) => x.queueId === found.queueId);
    if (!q) { notice("apptMsg", "err", "Chuyên khoa của lịch hẹn này hiện không có trong hệ thống."); return; }
    if (q.isOpen === false) { notice("apptMsg", "warn", `${q.queueName} đang tạm dừng nhận số. Vui lòng liên hệ quầy hướng dẫn.`); return; }
    mode = "appt"; appt = found;
    notice("apptMsg", "ok", `Mã hợp lệ: ${q.queueName}, khung giờ ${found.slot} (lịch hẹn thử nghiệm).`);
    await choose(q);
  } catch (err) {
    notice("apptMsg", "err", "Không kiểm tra được mã: " + err.message);
  }
};

// ---------- Bước 2 ----------
async function loadClinics() {
  $("clinics").replaceChildren(stateBox("loading", "Đang tải danh sách chuyên khoa…"));
  let queues;
  try {
    ({ queues } = await api("/queues"));
  } catch (e) {
    $("clinics").replaceChildren(stateBox("err", "Không tải được danh sách chuyên khoa: " + e.message, loadClinics));
    return;
  }
  if (!queues.length) { $("clinics").replaceChildren(stateBox("empty", "Hiện chưa có chuyên khoa nào nhận số.")); return; }

  $("clinics").replaceChildren(...queues.map((q) => {
    const open = q.isOpen !== false;
    const b = el("button", { className: "clinic", type: "button", disabled: !open });
    b.setAttribute("aria-pressed", "false");
    const waiting = el("dd", {}, "…"), wait = el("dd", {}, "…");
    const dl = el("dl");
    dl.append(el("dt", {}, "Phòng"), el("dd", {}, q.room),
              el("dt", {}, "Đang chờ"), waiting,
              el("dt", {}, "Chờ dự kiến"), wait,
              el("dt", {}, "Khám trung bình"), el("dd", {}, `${q.avgServiceMinutes} phút/lượt`));
    const top = el("div", { className: "top" });
    top.append(el("strong", {}, q.queueName), el("span", { className: "badge " + (open ? "open" : "paused") }, open ? "Đang nhận số" : "Tạm dừng nhận số"));
    b.append(top, dl);
    b.onclick = () => choose(q);
    if (open) {
      api(`/queues/${q.queueId}`)
        .then((s) => { waiting.textContent = `${s.waitingCount} người`; wait.textContent = s.waitingCount ? minutesText(s.estimatedWaitMinutesForNewTicket) : "Không phải chờ"; })
        .catch(() => { waiting.textContent = wait.textContent = "Không tải được"; });
    } else {
      waiting.textContent = wait.textContent = "–";
    }
    return b;
  }));
}

// ---------- Bước 3 ----------
async function choose(q) {
  selected = q;
  $("cf-mode").textContent = mode === "appt" ? `Có lịch hẹn ${appt.code} (thử nghiệm)` : "Đến khám trực tiếp";
  $("cf-clinic").textContent = q.queueName;
  $("cf-room").textContent = q.room;
  $("cf-waiting").textContent = $("cf-wait").textContent = "…";
  $("msg").replaceChildren(); $("msg").className = "notice";
  showStep("confirm");
  $("take").focus();
  try {
    summary = await api(`/queues/${q.queueId}`);
    $("cf-waiting").textContent = `${summary.waitingCount} người`;
    $("cf-wait").textContent = summary.waitingCount ? minutesText(summary.estimatedWaitMinutesForNewTicket) : "Không phải chờ";
  } catch (e) {
    $("cf-waiting").textContent = $("cf-wait").textContent = "Không tải được";
  }
}

$("backFromConfirm").onclick = () => {
  if (mode === "appt") { showStep("mode"); return; }
  showStep("clinic"); loadClinics();
};
document.querySelectorAll("[data-back]").forEach((b) => { b.onclick = () => showStep(b.dataset.back); });

$("take").onclick = async () => {
  if (!selected || busy) return;          // chặn bấm liên tục
  const rawPhone = $("phone").value.replace(/[\s.\-()]+/g, "").trim();
  if (rawPhone && !VN_PHONE_RE.test(rawPhone)) {
    notice("msg", "err", "Số điện thoại Việt Nam không hợp lệ (ví dụ: 0912345678 hoặc +84912345678).");
    $("phone").focus();
    return;
  }
  const rawEmail = $("email").value.trim().toLowerCase();
  if (rawEmail && !EMAIL_RE.test(rawEmail)) {
    notice("msg", "err", "Địa chỉ email không hợp lệ (ví dụ: tenban@gmail.com).");
    $("email").focus();
    return;
  }
  busy = true;
  $("take").disabled = true; $("backFromConfirm").disabled = true;
  $("take").classList.add("loading");
  $("take").lastChild.textContent = "Đang lấy số";
  notice("msg", "info", "Đang gửi yêu cầu tới hệ thống…");
  // 1 requestId cho cả lần bấm. Lỗi mạng -> gửi lại cùng requestId, server trả lại phiếu cũ, không cấp số mới.
  const payload = { requestId: crypto.randomUUID(), notify: $("notify").checked };
  if (rawPhone) payload.phoneNumber = rawPhone;
  if (rawEmail) payload.email = rawEmail;
  const body = JSON.stringify(payload);
  let t, error;
  for (let attempt = 1; attempt <= 2 && !t; attempt++) {
    try {
      t = await api(`/queues/${selected.queueId}/tickets`, { method: "POST", body });
    } catch (e) {
      error = e;
      if (!(e instanceof TypeError)) break;   // lỗi từ server (400/404/409/500): báo ngay, không thử lại
    }
  }
  busy = false;
  $("take").disabled = false; $("backFromConfirm").disabled = false;
  $("take").classList.remove("loading");
  $("take").lastChild.textContent = "Lấy số";
  if (t) { showTicket(t); return; }
  const paused = /tạm|đóng|ngừng/i.test(error.message);
  notice("msg", paused ? "warn" : "err",
         `Lấy số không thành công: ${error.message}. ` + (paused ? "Vui lòng chọn chuyên khoa khác." : "Vui lòng thử lại hoặc liên hệ quầy hướng dẫn."));
};

// ---------- Bước 4: phiếu khám điện tử ----------
function showTicket(t) {
  $("okmsg").textContent = `Lấy số thành công. Số của bạn là ${t.displayNumber}.`;
  $("r-clinic").textContent = t.queueName;
  $("r-room").textContent = $("r-room2").textContent = selected.room;
  $("r-number").textContent = t.displayNumber;
  $("r-code").textContent = t.ticketId;
  $("r-vcode-wrap").hidden = !t.accessCode;
  if (t.accessCode) $("r-vcode").textContent = t.accessCode;
  $("r-time").textContent = new Date(t.createdAt).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit", day: "2-digit", month: "2-digit", year: "numeric" });
  $("r-pos").textContent = `Thứ ${t.peopleAhead + 1}`;
  $("r-ahead").textContent = `${t.peopleAhead} người`;
  $("r-wait").textContent = t.peopleAhead ? minutesText(t.estimatedWaitMinutes) : "Bạn là người kế tiếp";
  $("r-current").textContent = t.currentDisplay || "Chưa gọi";
  const hasEmail = Boolean(t.emailMasked);
  for (const id of ["r-email-l", "r-email"]) $(id).hidden = !hasEmail;
  if (hasEmail) {
    if (t.emailStatus === "PENDING_CONFIRMATION") {
      $("r-email").textContent = `${t.emailMasked} – mở Gmail bấm "Confirm subscription" để nhận thông báo`;
    } else if (t.emailStatus === "CONFIRMED") {
      $("r-email").textContent = `${t.emailMasked} – đã xác nhận trước đó, sẽ tự nhận thông báo khi còn ≤ 3 lượt`;
    } else {
      $("r-email").textContent = `${t.emailMasked} (${t.emailStatus || "–"})`;
    }
  }
  const hasPhone = Boolean(t.phoneMasked);
  for (const id of ["r-phone-l", "r-phone"]) $(id).hidden = !hasPhone;
  if (hasPhone) $("r-phone").textContent = `${t.phoneMasked} (${t.smsStatus || "PENDING"})`;
  for (const id of ["r-appt-l", "r-appt"]) $(id).hidden = mode !== "appt";
  if (mode === "appt") $("r-appt").textContent = `${appt.code} · ${appt.slot}`;
  const codeQ = t.accessCode ? `&code=${encodeURIComponent(t.accessCode)}` : "";
  $("r-link").href = `ticket.html?id=${encodeURIComponent(t.ticketId)}${codeQ}`;
  showStep("done");
  const slip = $("slip");
  slip.classList.remove("printing"); void slip.offsetWidth; slip.classList.add("printing");
  $("again").focus();
}

$("print").onclick = () => window.print();   // trình duyệt cho chọn "Lưu dưới dạng PDF"
$("again").onclick = () => {
  mode = appt = selected = summary = null;
  $("notify").checked = false;
  $("phone").value = "";
  $("email").value = "";
  $("apptForm").hidden = true; $("apptCode").value = ""; $("apptMsg").replaceChildren(); $("apptMsg").className = "notice";
  document.querySelectorAll(".choice").forEach((c) => c.setAttribute("aria-pressed", "false"));
  showStep("mode");
};

showStep("mode");
