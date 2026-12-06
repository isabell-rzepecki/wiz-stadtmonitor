// Teilen der aktuellen Seite (Entscheidungen des Auftraggebers 06.12.2026): Link kopieren, per E-Mail senden und, wo das
// Gerät es anbietet, das Teilen-Menü des Geräts. Die Bausteine (.teilen) setzt pipeline/site.py (teilen_einsetzen) in
// die Textseiten ein, die Karte hat einen eigenen im Menü „Teilen“. Ohne Skript bleibt der E-Mail-Link; Kopieren und
// das Teilen-Menü erscheinen nur mit Skript. Keine fremden Dienste: Erst ein Klick öffnet das Mailprogramm oder die App.
(() => {
  const kanonisch = document.querySelector('link[rel="canonical"]');
  const mailto = (titel, url) =>
    `mailto:?subject=${encodeURIComponent(titel)}&body=${encodeURIComponent(`${titel}\r\n${url}`)}`;

  async function kopiere(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    const feld = document.createElement("textarea");
    feld.value = text;
    feld.setAttribute("readonly", "");
    feld.style.position = "fixed";
    feld.style.opacity = "0";
    document.body.appendChild(feld);
    feld.select();
    const ok = document.execCommand("copy");
    feld.remove();
    if (!ok) throw new Error("kopieren");
  }

  // E-Mail-Links folgen der Adresse: bei jedem Klick (auch beim Öffnen des Menüs) neu gesetzt
  const setzer = [];
  document.addEventListener("click", () => setzer.forEach((f) => f()), true);

  document.querySelectorAll(".teilen").forEach((box) => {
    // data-ansicht (Karte): die Ansicht mit Ausschnitt, Ebenen und gewähltem Vorgang, also die Adresse im Moment des
    // Klicks; sonst die kanonische Adresse der Seite
    const url = () => (box.hasAttribute("data-ansicht") ? location.href
      : box.dataset.url || (kanonisch && kanonisch.href) || location.href.split("#")[0]);
    // Titel im Moment des Klicks: die Karte setzt ihn je Gebiet
    const titel = () => box.dataset.titel || document.title;
    const status = box.querySelector(".teilen-status");
    let uhr;
    const melde = (text) => {
      if (!status) return;
      status.textContent = text;
      clearTimeout(uhr);
      uhr = setTimeout(() => { status.textContent = ""; }, 5000);
    };

    const mail = box.querySelector(".teilen-mail");
    if (mail) {
      const setze = () => { mail.href = mailto(titel(), url()); };
      setze();
      setzer.push(setze);
      mail.addEventListener("pointerdown", setze);
      mail.addEventListener("focus", setze);
      mail.addEventListener("click", setze);
    }

    const knopf = box.querySelector(".teilen-kopieren");
    if (knopf) {
      knopf.hidden = false;
      knopf.addEventListener("click", async () => {
        try {
          await kopiere(url());
          melde("Link kopiert.");
        } catch {
          melde("Kopieren war nicht möglich. Bitte die Adresse aus der Adresszeile kopieren.");
        }
      });
    }

    const apps = box.querySelector(".teilen-apps");
    if (apps && typeof navigator.share === "function") {
      apps.hidden = false;
      apps.addEventListener("click", () => { navigator.share({ title: titel(), url: url() }).catch(() => {}); });
    }
  });

  // Aufklappmenü im Seitenkopf: schließt bei Klick daneben und mit Escape
  const menues = [...document.querySelectorAll("details.teilen-menue")];
  // Feld rechtsbündig unter dem Knopf; steht der Knopf weit links (Leiste auf dem Handy), linksbündig
  menues.forEach((d) => d.addEventListener("toggle", () => {
    const feld = d.querySelector(".teilen-feld");
    if (!d.open || !feld) return;
    feld.classList.remove("links");
    if (feld.getBoundingClientRect().left < 8) feld.classList.add("links");
  }));
  document.addEventListener("click", (ev) => {
    menues.forEach((d) => { if (d.open && !d.contains(ev.target)) d.open = false; });
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key !== "Escape") return;
    menues.forEach((d) => {
      if (d.open) { d.open = false; d.querySelector("summary").focus(); }
    });
  });
})();
