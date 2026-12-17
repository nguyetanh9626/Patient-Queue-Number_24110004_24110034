// Dùng chung cho các trang người bệnh: nút "Chữ lớn", "Tương phản cao" (lưu trong localStorage của máy kiosk).
for (const [id, key] of [["t-big", "big"], ["t-hc", "hc"]]) {
  const b = document.getElementById(id);
  if (!b) continue;
  const sync = () => b.setAttribute("aria-pressed", String(document.documentElement.classList.contains(key)));
  b.onclick = () => {
    const on = document.documentElement.classList.toggle(key);
    localStorage.setItem("pqs-" + key, on ? "1" : "0");
    sync();
  };
  sync();
}
if (document.getElementById("clock")) startClock(document.getElementById("clock"));
