/* Briques communes des cartes interactives : fond de carte qui marche hors ligne,
   formats français, légende, recherche, tiroir mobile. */
const Ash = (() => {
  const fr = (x, n = 1) => x.toLocaleString("fr-FR", { minimumFractionDigits: n, maximumFractionDigits: n });

  // Socle vectoriel (départements) sous les tuiles : sans réseau, la France reste dessinée.
  // Avec réseau, le fond Esri le recouvre et ses noms de lieux passent au-dessus des données.
  function carte(id, contours, attribution) {
    const c = L.map(id, { preferCanvas: true, zoomControl: false, minZoom: innerWidth > 820 ? 5 : 4, maxZoom: 14,
      zoomSnap: 0.25 });
    L.control.zoom({ position: "topright", zoomInTitle: "Zoomer", zoomOutTitle: "Dézoomer" }).addTo(c);
    c.createPane("socle").style.zIndex = 150;
    c.createPane("etiquettes").style.zIndex = 640;
    c.getPane("etiquettes").classList.add("leaflet-etiquettes-pane");
    L.geoJSON(contours, { pane: "socle", interactive: false,
      style: { color: "#C3CBD6", weight: 0.8, fillColor: "#F6F6F2", fillOpacity: 1 } }).addTo(c);
    const opt = { maxNativeZoom: 16, maxZoom: 19 };
    L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
      { ...opt, attribution: "&copy; Esri, HERE, Garmin, &copy; OpenStreetMap · " + attribution }).addTo(c);
    L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
      { ...opt, pane: "etiquettes" }).addTo(c);
    c.vueFrance = () => c.fitBounds([[41.4, -4.9], [51.1, 9.6]], { padding: [14, 14] });
    c.vueFrance();
    // Bouton « vue d'ensemble » sous le zoom
    const Retour = L.Control.extend({ options: { position: "topright" }, onAdd() {
      const div = L.DomUtil.create("div", "leaflet-bar"), a = L.DomUtil.create("a", "recentrer", div);
      a.href = "#"; a.title = "Revenir à la France entière"; a.setAttribute("role", "button");
      a.innerHTML = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#14213A" stroke-width="1.8" stroke-linecap="round"><path d="M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4"/></svg>';
      L.DomEvent.on(a, "click", e => { L.DomEvent.preventDefault(e); c.vueFrance(); });
      L.DomEvent.disableClickPropagation(div); return div; } });
    new Retour().addTo(c);
    new ResizeObserver(() => c.invalidateSize()).observe(document.getElementById(id));
    return c;
  }

  // Légende : rampe de couleurs, seuils entre classes (n couleurs, n-1 seuils), unité et sens de lecture.
  function legende(el, { couleurs, graduations, unite, poles, aucune }) {
    el.innerHTML = `<div class="unite">${unite}</div>
      <div class="rampe">${couleurs.map(x => `<span style="background:${x}"></span>`).join("")}</div>
      <div class="graduation">${graduations.map((x, i) => `<span style="left:${100 * (i + 1) / couleurs.length}%">${x}</span>`).join("")}</div>
      ${poles ? `<div class="poles"><span>${poles[0]}</span><span>${poles[1]}</span></div>` : ""}
      ${aucune ? `<div class="aucune"><i></i>${aucune}</div>` : ""}`;
  }

  // Recherche avec suggestions au clavier. elements : [{nom, detail, cle}], choisir(element).
  function recherche(input, boite, elements, choisir) {
    const norm = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[-']/g, " ");
    const index = elements.map(e => [norm(e.nom), e]);
    let trouves = [], k = 0;
    const afficher = () => {
      boite.innerHTML = trouves.map((e, i) =>
        `<button data-i="${i}" class="${i === k ? "choisi" : ""}">${e.nom}<span>${e.detail}</span></button>`).join("");
      boite.classList.toggle("ouvert", trouves.length > 0);
      boite.querySelectorAll("button").forEach(b => b.onmousedown = ev => { ev.preventDefault(); valider(trouves[+b.dataset.i]); });
    };
    const valider = e => { if (!e) return; input.value = e.nom; trouves = []; afficher(); input.blur(); choisir(e); };
    input.oninput = () => {
      const q = norm(input.value.trim());
      trouves = q.length < 2 ? [] : index.filter(([n]) => n.startsWith(q))
        .concat(index.filter(([n]) => !n.startsWith(q) && n.includes(q))).slice(0, 7).map(([, e]) => e);
      k = 0; afficher();
    };
    input.onkeydown = ev => {
      if (ev.key === "ArrowDown") { k = Math.min(k + 1, trouves.length - 1); afficher(); ev.preventDefault(); }
      else if (ev.key === "ArrowUp") { k = Math.max(k - 1, 0); afficher(); ev.preventDefault(); }
      else if (ev.key === "Enter") valider(trouves[k]);
      else if (ev.key === "Escape") { trouves = []; afficher(); }
    };
    input.onblur = () => setTimeout(() => { trouves = []; afficher(); }, 120);
  }

  // Zoom sur une emprise sans marge particulière (la carte n'est plus recouverte par aucun panneau).
  const aller = (c, bornes) => c.flyToBounds(bornes, { duration: 0.8, padding: [30, 30], maxZoom: 11 });

  // Groupe de boutons à choix unique.
  function choix(id, rappel) {
    const bs = document.querySelectorAll(`#${id} button`);
    bs.forEach(b => b.onclick = () => { bs.forEach(x => x.classList.toggle("actif", x === b));
      b.setAttribute("aria-pressed", "true"); rappel(b.dataset.v); });
  }

  return { fr, carte, legende, recherche, choix, aller };
})();
