// Shared navigation, footer and the live numbers on the home page.
(function () {
  const pages = [
    ["index.html", "Home"], ["map.html", "Live map"], ["results.html", "Results"],
    ["method.html", "Method & data"], ["about.html", "About"],
  ];
  const here = location.pathname.split("/").pop() || "index.html";

  const nav = document.getElementById("site-nav");
  if (nav) {
    nav.innerHTML = `<div class="wrap">
      <a class="brand" href="index.html">Winter Navigation <span>· Gulf of Bothnia</span></a>
      <ul>${pages.map(([href, label]) =>
        `<li><a class="link" href="${href}"${href === here ? ' aria-current="page"' : ""}>${label}</a></li>`).join("")}</ul>
    </div>`;
  }
  const foot = document.getElementById("site-footer");
  if (foot) {
    foot.innerHTML = `<div class="wrap">
      Built by Rabiul Islam ·
      <a href="https://www.linkedin.com/in/rabiul-islam24/">LinkedIn</a> ·
      <a href="https://github.com/rislam21/winter-navigation-ice">Source code on GitHub</a><br>
      Data: Fintraffic / digitraffic.fi (CC 4.0 BY), FMI ice charts via Copernicus Marine Service,
      EMODnet Human Activities (CC BY 4.0), HELCOM, Arctia. Not for navigation.
    </div>`;
  }

  // Live numbers (home page only)
  const box = document.getElementById("live-stats");
  if (!box) return;
  const url = "https://raw.githubusercontent.com/rislam21/winter-navigation-ice/live/latest.json";
  const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  const mean = a => a.length ? (a.reduce((x, y) => x + y, 0) / a.length).toFixed(1) : "–";
  fetch(`${url}?t=${Math.floor(Date.now() / 60000)}`, { cache: "no-store" })
    .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(d => {
      const ships = d.ships || [];
      const moving = ships.filter(s => (s.sog ?? 0) >= 1);
      const big = moving.filter(s => s.category === "cargo" || s.category === "tanker");
      set("ls-ships", ships.length);
      set("ls-moving", moving.length);
      set("ls-ib", ships.filter(s => s.category === "icebreaker").length);
      set("ls-bay", mean(big.filter(s => s.lat >= 63.5).map(s => s.sog)));
      set("ls-sea", mean(big.filter(s => s.lat < 63.5).map(s => s.sog)));
      const mins = Math.round((Date.now() - new Date(d.updated)) / 60000);
      set("ls-updated", mins < 1 ? "updated just now" : `updated ${mins} min ago`);
    })
    .catch(() => set("ls-updated", "live numbers unavailable right now"));
})();
