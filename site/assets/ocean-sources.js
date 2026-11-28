// Source atlas: filters the list that scripts/sync_ocean_sources.py renders into the page.
(() => {
  const $ = id => document.getElementById(id);
  const sections = [...document.querySelectorAll(".sources-lane")];
  const laneNames = new Map(sections.map(s => [s.id, s.querySelector("h2").firstChild.textContent.trim()]));
  // Search the same fields as the MCP search_sources tool: name, operator, region, description, lanes, access and
  // licence. The card's labels, tags and link-check text stay out, so words like "licence" or "api" do not match
  // every card.
  const searchText = el => [
    ...[...el.querySelectorAll("h3, .meta, .desc, dd[data-s]")].map(node => node.textContent),
    ...el.dataset.lanes.split(" ").map(id => laneNames.get(id) || ""),
  ].join(" ").toLowerCase();
  const entries = [...document.querySelectorAll("article.source")].map(el => ({
    ...el.dataset, el, section: el.closest(".sources-lane"), text: searchText(el),
  }));
  if (!entries.length) return;
  const total = new Set(entries.map(e => e.id)).size;  // an entry listed under several lanes counts once
  let lane = "";

  function render() {
    const q = $("q").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const kind = $("kind").value, licence = $("licence").value, signup = $("signup").value, status = $("status").value;
    const shown = new Set();
    entries.forEach(e => {
      const visible = (!lane || e.section.id === lane) && (!kind || e.kind === kind) && (!licence || e.licence === licence)
        && (!signup || e.signup === signup) && (!status || e.status === status) && q.every(word => e.text.includes(word));
      e.el.hidden = !visible;
      if (visible) shown.add(e.id);
    });
    sections.forEach(s => (s.hidden = !s.querySelector("article.source:not([hidden])")));
    $("count").textContent = shown.size.toLocaleString("en") + " of " + total.toLocaleString("en") + " sources shown";
    $("empty").hidden = shown.size > 0;
  }

  function options(id, pairs) {
    pairs.forEach(([value, label]) => {
      const o = document.createElement("option");
      o.value = value;
      o.textContent = label;
      $(id).appendChild(o);
    });
  }
  const unique = key => [...new Map(entries.map(e => [e[key], e])).values()];
  options("kind", unique("kind").map(e => [e.kind, e.kind]).sort());
  options("licence", ["Open", "Share-alike", "Non-commercial or restricted", "Unclear"]
    .filter(v => entries.some(e => e.licence === v)).map(v => [v, v]));
  options("status", unique("status").map(e => [e.status, e.statusLabel]));

  const chips = [["", "All lanes", total],
    ...sections.map(s => [s.id, laneNames.get(s.id), s.querySelectorAll("article.source").length])
      .sort((a, b) => b[2] - a[2])];
  chips.forEach(([id, name, n]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.setAttribute("aria-pressed", String(id === lane));
    button.append(name + " ");
    const small = document.createElement("small");
    small.textContent = n;
    button.append(small);
    button.addEventListener("click", () => {
      lane = id;
      $("lanes").querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", String(b === button)));
      render();
    });
    $("lanes").appendChild(button);
  });
  ["q", "kind", "licence", "signup", "status"].forEach(id => $(id).addEventListener("input", render));
  const bar = document.querySelector(".sources-filters");
  bar.hidden = false;
  render();

  // On wide screens the filter bar sticks to the top, so keep anchored lane headings (#lane links from the model
  // workspace and the MCP tool) below it. Its height changes with the width because the lane buttons wrap.
  const sticky = window.matchMedia("(min-width: 801px)");
  const pad = () => {
    document.documentElement.style.scrollPaddingTop = sticky.matches ? bar.offsetHeight + 16 + "px" : "";
  };
  pad();
  if ("ResizeObserver" in window) new ResizeObserver(pad).observe(bar);
  else window.addEventListener("resize", pad);
  sticky.addEventListener("change", pad);
  // The browser may have scrolled to the fragment before the bar appeared, so scroll to it again.
  const target = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (target) target.scrollIntoView();
})();
