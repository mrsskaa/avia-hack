(() => {
  const { nodes, sources, events, simulator } = globalThis.krasnoyarskCatalog;
  const { routes, segments, simulate, findWindows } = simulator;
  const geometry = globalThis.krasnoyarskGeometry;
  const $ = id => document.getElementById(id);
  const colors = { pass: "#4be7a4", review: "#ffcd73", stop: "#ff8883", pending: "#82949b" };
  const markerColors = { port: "#51d2f3", hub: "#e7faff", gauge: "#97ed99", sea: "#bcafff" };
  const fmt = new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short", timeZone: "UTC" });
  const day = value => fmt.format(new Date(value));
  const point = id => nodes[id].slice(1, 3);
  const outline = [[55.3, 32], [78.5, 116]];
  const major = new Set(["murmansk", "dikson", "dudinka", "khatanga", "krasnoyarsk", "tura"]);
  let view;
  let overlays;
  let animation;
  const markers = {};
  const lines = {};

  function sourceLink(id) {
    const link = document.createElement("a");
    const [title, url] = sources[id];
    link.textContent = title;
    link.href = url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    return link;
  }

  function inspect(title, note, source) {
    const block = document.createElement("div");
    const heading = document.createElement("strong");
    heading.textContent = title;
    const description = document.createElement("p");
    description.textContent = note;
    block.append(heading, description, sourceLink(source));
    return block;
  }

  function stroke(id, coords, kind) {
    const marine = kind === "sea";
    const style = {
      color: marine ? markerColors.sea : markerColors.port,
      dashArray: marine ? "7 7" : null,
      weight: kind === "context" ? 2 : 3.5,
      opacity: kind === "context" ? .55 : .86,
    };
    lines[id] = { path: L.polyline(coords, style).addTo(view), style, coords };
    if (segments[id]) {
      const { name, km, estimated, source } = segments[id];
      lines[id].path.bindPopup(inspect(name, estimated ? `Около ${km} км в модели. Морская линия схематична.` : `${km} км по опубликованной таблице.`, source));
    }
  }

  function mapSetup() {
    if (!window.L) {
      $("map").textContent = "Картографическая библиотека недоступна. Сценарии, история событий и справочник работают в панели.";
      document.querySelectorAll(".layers button").forEach(button => { button.disabled = true; });
      return;
    }
    view = L.map("map", { zoomSnap: 0.25, minZoom: 2 }).fitBounds(outline);
    view.createPane("land");
    view.getPane("land").style.zIndex = "190";
    L.polygon(globalThis.krasnoyarskLand, {
      pane: "land", interactive: false, stroke: true, color: "#49636a", weight: 1,
      fillColor: "#2a4b4d", fillOpacity: 1,
    }).addTo(view);
    const tiles = "https://server.arcgisonline.com/ArcGIS/rest/services/";
    const topo = L.tileLayer(tiles + "World_Topo_Map/MapServer/tile/{z}/{y}/{x}", { attribution: "Esri · Русла: Natural Earth" }).addTo(view);
    const sat = L.tileLayer(tiles + "World_Imagery/MapServer/tile/{z}/{y}/{x}", { attribution: "Esri, Maxar, Earthstar Geographics · Русла: Natural Earth" });
    const gaugeGroup = L.layerGroup();
    const risks = L.layerGroup().addTo(view);
    overlays = L.layerGroup().addTo(view);
    Object.entries(geometry).forEach(([id, points]) =>
      stroke(id, id === "dudinka-karaul" ? points.toReversed() : points, segments[id] ? "river" : "context"));
    stroke("murmansk-kara", [point("murmansk"), [69.55,34], [71.15,44], [71.15,51], [70.55,56.9], [70.6,58.4], point("northKara")], "sea");
    stroke("kara-dikson", [point("northKara"), [73.60,72.0], [73.82,78.4], point("dikson")], "sea");
    stroke("dikson-estuary", [point("dikson"), [72.96,80.39], [72.29,80.35], [71.35,82.42], [70.53,83.37], point("karaul")], "sea");
    stroke("khatanga-sea", [[74.3,113.1], [73.8,111.3], [73.4,109.0], [73.15,107.0], geometry["khatanga-river"].at(-1)], "sea");

    for (const [id, [name, lat, lng, type, note, source]] of Object.entries(nodes)) {
      if (lat === null || lng === null) continue;
      const layer = type === "gauge" ? gaugeGroup : view;
      const marker = L.circleMarker([lat, lng], {
        radius: type === "port" ? 6 : 4, color: "#122938", weight: 1.4,
        fillColor: markerColors[type], fillOpacity: 1,
      }).bindTooltip(name, {
        permanent: major.has(id), direction: id === "khatanga" || id === "tura" ? "left" : "right",
        className: major.has(id) ? "place-label" : "",
      }).bindPopup(inspect(name, note, source)).addTo(layer);
      markers[id] = marker;
    }

    const highlights = [
      ["Дудинка · паводок и лёд", "dudinka", "dudinka"],
      ["Диксон · режим портового участка", "dikson", "dikson"],
      ["Хатанга · ледостав", "khatanga", "khatanga"],
      ["Большой Порог · опорный пост и судовой ход", "bigPost", "plan"],
      ["Тура · перебои в августе 2026", "tura", "tura"],
      ["Байкит · экспедиционная доставка", "baykit", "upper"],
    ];
    for (const [title, id, source] of highlights) {
      L.circleMarker(point(id), { radius: 11, color: colors.stop, fill: false, weight: 3 })
        .bindTooltip(title).bindPopup(inspect(title, nodes[id][4], source)).addTo(risks);
    }
    function toggle(id, layer, alternate) {
      $(id).onclick = () => {
        const active = !view.hasLayer(layer);
        if (active) layer.addTo(view);
        else view.removeLayer(layer);
        if (alternate) {
          if (active) view.removeLayer(alternate);
          else alternate.addTo(view);
        }
        $(id).setAttribute("aria-pressed", active);
      };
    }
    toggle("satellite", sat, topo);
    toggle("gauges", gaugeGroup);
    toggle("risks", risks);
    $("whole").onclick = () => view.fitBounds(outline);
  }

  function option(value, label) { return new Option(label, value); }
  function input() {
    const values = {};
    for (const key of ["route", "origin", "depart", "deadline", "ice", "port"]) values[key] = $(key).value;
    for (const key of ["speed", "draft", "branchDraft", "depthChange", "clearance", "wait"]) values[key] = Number($(key).value);
    return values;
  }
  function fields() {
    const route = $("route").value;
    $("draft-field").hidden = route !== "river";
    $("branch-field").hidden = route !== "tura";
    $("depth-field").hidden = route !== "tura";
    $("clearance-field").hidden = route === "sea";
    $("ice-field").hidden = route !== "sea";
    $("wait-field").hidden = route !== "sea" || $("ice").value !== "escort";
    $("port-field").hidden = route === "tura";
  }
  function loadRoute() {
    const route = routes[$("route").value];
    $("origin").replaceChildren(...route.starts.map(id => option(id, nodes[id][0])));
    $("depart").value = route.date;
    fields();
  }
  function paint(steps) {
    Object.values(lines).forEach(({ path, style }) => path.setStyle(style));
    for (const step of steps) {
      const line = lines[step.id];
      if (line) line.path.setStyle({ color: colors[step.level], weight: 5, opacity: .97 }).bringToFront();
    }
  }
  function render() {
    clearInterval(animation);
    overlays?.clearLayers();
    $("window-results").hidden = true;
    if (!$("form").checkValidity()) {
      $("summary").textContent = "Проверьте даты и диапазоны значений.";
      $("steps").replaceChildren();
      paint([]);
      return null;
    }
    const values = input();
    const result = simulate(values);
    if (!result) return null;
    const firstStop = result.steps.find(step => step.level === "stop");
    $("summary").dataset.state = firstStop || !result.onTime ? "stop" : result.review ? "review" : "pass";
    $("summary").textContent = firstStop
      ? `Стоп: ${firstStop.name} (${day(firstStop.from)}). ${firstStop.reason}`
      : `${routes[values.route].end}: ориентировочно ${day(result.end)}, ${result.days.toFixed(1)} суток и ≈ ${result.km.toLocaleString("ru-RU")} км. ${result.onTime ? "В срок по сценарию." : "Позже заданного срока."} ${result.review ? "Условия отдельных участков требуют проверки." : ""}`;
    $("steps").replaceChildren(...result.steps.map(step => {
      const li = document.createElement("li");
      li.dataset.level = step.level;
      const title = document.createElement(lines[step.id] ? "button" : "strong");
      title.textContent = step.from ? `${step.name} · ${day(step.from)} – ${day(step.to)}` : step.name;
      if (lines[step.id]) title.onclick = () => view.fitBounds(lines[step.id].path.getBounds().pad(.15), { maxZoom: 8 });
      const details = document.createElement("div");
      details.textContent = step.reason;
      li.append(title, details, sourceLink(step.source));
      return li;
    }));
    paint(result.steps);
    return result;
  }
  function reveal(id) {
    const marker = markers[id];
    if (!marker) return;
    if (!view.hasLayer(marker)) $("gauges").click();
    view.setView(marker.getLatLng(), 7);
    marker.openPopup();
  }
  function card(container, title, note, source, node) {
    const detail = document.createElement("details");
    const summary = document.createElement("summary");
    const p = document.createElement("p");
    summary.textContent = title;
    p.textContent = note;
    detail.append(summary, p, sourceLink(source));
    if (markers[node]) {
      const button = document.createElement("button");
      button.textContent = "На карте";
      button.onclick = () => reveal(node);
      detail.append(button);
    }
    container.append(detail);
  }

  mapSetup();
  events.forEach(event => card($("events"), `${event.place} · ${event.type} · ${event.date}`, event.note, event.source, event.node));
  Object.entries(nodes).forEach(([id, [name, , , type, note, source]]) =>
    card($("nodes"), type === "gauge" ? `${name} · наблюдения` : name, note, source, id));
  $("route").replaceChildren(...Object.entries(routes).map(([id, route]) => option(id, route.label)));
  $("route").onchange = () => { loadRoute(); render(); };
  $("form").oninput = event => {
    if (event.target.id === "route") return;
    fields();
    render();
  };
  $("reset").onclick = () => { $("form").reset(); loadRoute(); render(); };
  $("windows").onclick = () => {
    if (!render()) return;
    const box = $("window-results");
    const ranges = findWindows(input());
    box.hidden = false;
    box.textContent = ranges.length
      ? "Подходящие даты выхода при тех же допущениях: " + ranges.map(([a, b]) => a === b ? day(a) : `${day(a)} – ${day(b)}`).join("; ")
      : "При заданных условиях подходящих дат в 2026 году не найдено.";
  };
  $("play").onclick = () => {
    const result = render();
    if (!view || !result) return;
    const steps = result.steps.filter(step => lines[step.id] && step.level !== "pending");
    if (!steps.length) return;
    const ship = L.circleMarker(lines[steps[0].id].coords[0], {
      radius: 8, color: "#12374a", weight: 2, fillColor: "white", fillOpacity: 1,
    }).addTo(overlays);
    const points = steps.flatMap(step => {
      const coords = lines[step.id].coords;
      return step.level === "stop" ? coords.slice(0, 1) : coords;
    });
    view.fitBounds(L.latLngBounds(points).pad(.12));
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      ship.setLatLng(points.at(-1));
      return;
    }
    let frame = 0;
    animation = setInterval(() => {
      ship.setLatLng(points[Math.round((points.length - 1) * frame / 120)]);
      if (++frame > 120) clearInterval(animation);
    }, 30);
  };
  loadRoute();
  render();
})();
