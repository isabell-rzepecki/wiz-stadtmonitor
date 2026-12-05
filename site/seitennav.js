// Navigation „Auf dieser Seite“ auf den Seiten je Ortsteil und je Gremium (pipeline/ortsteilseiten.py; Übernahme aus
// dem Ratsatlas, Entscheidungen des Auftraggebers 05.12.2026): Filter über alle Vorgänge bzw. Tagesordnungspunkte der
// Seite und Hervorhebung des Monats im Blick. Ohne Skript bleibt die Navigation eine Liste von Sprungzielen; das
// Filterfeld erscheint nur mit Skript.
(() => {
  const nav = document.querySelector(".seiten-nav");
  if (!nav) return;
  const feld = nav.querySelector(".sn-filter");
  const eingabe = nav.querySelector("#sn-suche");
  const treffer = nav.querySelector(".sn-treffer");
  // Einträge: Vorgänge als kompakte Zeilen (Ortsteil; die Tagesordnungen der nächsten Sitzungen bleiben stehen) oder,
  // ohne solche Zeilen, die Tagesordnungspunkte in den Sitzungen (Gremium)
  const vl = [...document.querySelectorAll("main li.vl")];
  const zeilen = vl.length ? vl : [...document.querySelectorAll("main .tops > li")];
  // ß wie ss, Umlaute wie ihr Grundbuchstabe, ohne Groß- und Kleinschreibung
  const norm = (t) => t.toLowerCase().replace(/ß/g, "ss").normalize("NFD").replace(/[̀-ͯ]/g, "");
  const texte = zeilen.map((li) => {
    const sitzung = li.closest("details.sitzung");
    return norm(li.textContent + " " + (sitzung ? sitzung.querySelector("summary").textContent : ""));
  });
  // Gruppen, die ohne sichtbaren Eintrag verschwinden: Monate und Sitzungen
  const gruppen = [...document.querySelectorAll(vl.length ? "main .vl-monat" : "main .vl-monat, main details.sitzung")];
  if (feld && eingabe && zeilen.length) {
    feld.hidden = false;
    let geoeffnet = [];
    eingabe.addEventListener("input", () => {
      const q = norm(eingabe.value.trim());
      geoeffnet.forEach((d) => { d.open = false; });
      geoeffnet = [];
      let n = 0;
      zeilen.forEach((li, i) => {
        const ja = !q || texte[i].includes(q);
        li.hidden = !ja;
        if (ja) n++;
        if (ja && q) {
          for (let d = li.closest("details"); d; d = d.parentElement.closest("details")) {
            if (!d.open) { d.open = true; geoeffnet.push(d); }
          }
        }
      });
      gruppen.forEach((g) => {
        const eintraege = g.querySelectorAll(vl.length ? "li.vl" : ".tops > li");
        g.hidden = Boolean(q) && eintraege.length > 0 && [...eintraege].every((li) => li.hidden);
      });
      treffer.textContent = q ? `${n} von ${zeilen.length}` : "";
    });
  }
  const links = new Map([...nav.querySelectorAll(".sn-liste a")].map((a) => [a.getAttribute("href").slice(1), a]));
  const ziele = [...links.keys()].map((k) => document.getElementById(k)).filter(Boolean);
  if (!ziele.length) return;
  // aktiv ist der letzte Abschnitt, dessen Überschrift oberhalb eines Drittels der Fensterhöhe steht
  let geplant = false;
  const markiere = () => {
    geplant = false;
    const grenze = window.innerHeight / 3;
    let aktiv = null;
    for (const z of ziele) { if (z.getBoundingClientRect().top <= grenze) aktiv = z.id; }
    links.forEach((a, k) => {
      const ja = k === aktiv;
      a.classList.toggle("akt", ja);
      if (ja) a.setAttribute("aria-current", "location"); else a.removeAttribute("aria-current");
    });
  };
  window.addEventListener("scroll", () => { if (!geplant) { geplant = true; requestAnimationFrame(markiere); } }, { passive: true });
  markiere();
})();
