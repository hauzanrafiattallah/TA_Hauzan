// Tutup menu saat pengguna mulai menggulir, termasuk lewat trackpad.
const halaman = window.parent.document;
const tombol = '.st-key-navigasi [data-testid="stPopoverButton"]';
const menu = '[data-testid="stPopoverBody"] [class*="st-key-pilih_"]';
const aksi = ["wheel", "touchmove", "scroll"];

let menutup = false;

function tutupMenu(event) {
  if (event.type === "scroll" && !event.target.matches?.('[data-testid="stMain"]')) return;
  if (event.type === "wheel" && !event.deltaY) return;
  if (menutup || !halaman.querySelector(menu)) return;
  menutup = true;
  setTimeout(() => { menutup = false; }, 250);
  const utama = halaman.querySelector('[data-testid="stMain"]');
  const posisi = utama?.scrollTop;
  halaman.querySelector(tombol)?.click();

  // Beberapa peramban menahan guliran pertama selama popover terbuka.
  if (utama && event.type === "wheel" && !event.ctrlKey) {
    const unit = [1, 16, utama.clientHeight][event.deltaMode] || 1;
    requestAnimationFrame(() => {
      if (utama.scrollTop === posisi) utama.scrollTop += event.deltaY * unit;
    });
  }
}

for (const jenis of aksi) {
  halaman.addEventListener(jenis, tutupMenu, {capture: true, passive: true});
}
window.addEventListener("pagehide", () => {
  for (const jenis of aksi) halaman.removeEventListener(jenis, tutupMenu, true);
});
