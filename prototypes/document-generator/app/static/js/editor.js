// Collects the editor form into the same JSON shape as data/state.json,
// POSTs it to the Flask backend, and reloads the preview iframe from
// whatever the server rendered. The backend (merge/render.py) is the only
// place that decides what a document actually says — this file just moves
// form data around, tracks which recipient/document-type is active, and
// re-points the iframe and download links.
(function () {
  "use strict";

  var $ = function (id) { return document.getElementById(id); };
  var fieldIds = [
    "church", "churchfr", "addr", "pobox", "phone", "email", "verse",
    "pastors", "board", "counselors", "deacons",
    "occasion", "dateline", "themeen", "themefr", "ref", "start", "nightend",
    "nighttime", "climaxtime", "closing", "preacher", "sig1", "sig2"
  ];
  var TITLE_WORDS = ["Rev.", "Bishop", "Dr.", "Doctor", "Pastor", "Sister", "Brother",
    "Deacon", "Diacr", "Maestro", "Reverend"];

  var state = window.INITIAL_STATE;
  state.recipients.forEach(function (r) { if (r.address === undefined) r.address = ""; });
  var active = 0;
  var docType = "letter"; // "letter" | "envelope"
  var saveTimer = null;

  function collectState() {
    return {
      church: {
        name: $("f-church").value,
        name_fr: $("f-churchfr").value,
        address: $("f-addr").value,
        pobox: $("f-pobox").value,
        phone: $("f-phone").value,
        email: $("f-email").value,
        verse: $("f-verse").value
      },
      roster: {
        pastors: $("f-pastors").value,
        board: $("f-board").value,
        counselors: $("f-counselors").value,
        deacons: $("f-deacons").value
      },
      event: {
        occasion: $("f-occasion").value,
        dateline: $("f-dateline").value,
        theme_en: $("f-themeen").value,
        theme_fr: $("f-themefr").value,
        ref: $("f-ref").value,
        start: $("f-start").value,
        nightend: $("f-nightend").value,
        night_hours: $("f-nighttime").value,
        climax_time: $("f-climaxtime").value,
        closing: $("f-closing").value,
        preacher: $("f-preacher").value,
        sig1: $("f-sig1").value,
        sig2: $("f-sig2").value
      },
      recipients: state.recipients
    };
  }

  function saveState(onDone) {
    var flag = $("save-flag");
    flag.textContent = "Saving…";
    flag.classList.add("dirty");
    fetch("/api/state", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(collectState())
    }).then(function (r) {
      if (!r.ok) throw new Error("save failed");
      flag.textContent = "Saved";
      flag.classList.remove("dirty");
      reloadPreview();
      if (onDone) onDone();
    }).catch(function () {
      flag.textContent = "Save failed — check the server log";
    });
  }

  function scheduleSave() {
    if (saveTimer) clearTimeout(saveTimer);
    saveTimer = setTimeout(function () { saveState(); }, 350);
  }

  function reloadPreview() {
    var base = docType === "envelope" ? "/envelopes" : "/letters";
    $("preview").src = base + "/preview/" + active + "?t=" + Date.now();
    $("print-one").href = base + "/preview/" + active + "?autoprint=1";
    $("print-one").textContent = docType === "envelope" ? "Print this envelope" : "Print this letter";
    $("print-all").href = base + "/print-all?autoprint=1";
    var docxLink = $("dl-docx");
    if (docType === "envelope") {
      docxLink.style.display = "none";
    } else {
      docxLink.style.display = "";
      docxLink.href = "/letters/docx/" + active;
    }
  }

  function renderRecipients() {
    var list = $("recip-list");
    list.innerHTML = state.recipients.map(function (r, i) {
      var isActive = i === active;
      return (
        '<div class="recip' + (isActive ? " active" : "") + '" data-i="' + i + '" tabindex="0">' +
          '<div class="recip-top"><span class="recip-name"></span><span class="lang-pill ' + r.lang + '">' + r.lang.toUpperCase() + "</span></div>" +
          '<div class="recip-sal"></div>' +
          '<div class="recip-edit">' +
            '<div class="field"><label>Name</label><input type="text" class="rf-name"></div>' +
            '<div class="row2">' +
              '<div class="field"><label>Language</label><select class="rf-lang"><option value="en">English</option><option value="fr">French</option></select></div>' +
              '<div class="field"><label>Salutation</label><input type="text" class="rf-sal"></div>' +
            "</div>" +
            '<div class="field"><label>Mailing address (for envelopes)</label><textarea class="rf-addr" rows="3"></textarea></div>' +
            '<button class="recip-remove" type="button">Remove</button>' +
          "</div>" +
        "</div>"
      );
    }).join("");

    Array.prototype.forEach.call(list.children, function (node, i) {
      var r = state.recipients[i];
      node.querySelector(".recip-name").textContent = r.name;
      node.querySelector(".recip-sal").textContent = r.salutation;
      var nameInput = node.querySelector(".rf-name");
      var langSelect = node.querySelector(".rf-lang");
      var salInput = node.querySelector(".rf-sal");
      var addrInput = node.querySelector(".rf-addr");
      nameInput.value = r.name;
      salInput.value = r.salutation;
      langSelect.value = r.lang;
      addrInput.value = r.address || "";

      node.addEventListener("click", function (e) {
        if (e.target.closest(".recip-edit")) return;
        active = i;
        renderRecipients();
        updateNav();
      });
      nameInput.addEventListener("input", function () {
        r.name = nameInput.value;
        node.querySelector(".recip-name").textContent = r.name;
        scheduleSave();
      });
      salInput.addEventListener("input", function () {
        r.salutation = salInput.value;
        node.querySelector(".recip-sal").textContent = r.salutation;
        scheduleSave();
      });
      addrInput.addEventListener("input", function () {
        r.address = addrInput.value;
        scheduleSave();
      });
      langSelect.addEventListener("change", function () {
        r.lang = langSelect.value;
        renderRecipients();
        scheduleSave();
      });
      node.querySelector(".recip-remove").addEventListener("click", function (e) {
        e.stopPropagation();
        if (state.recipients.length <= 1) return;
        state.recipients.splice(i, 1);
        if (active >= state.recipients.length) active = state.recipients.length - 1;
        renderRecipients();
        updateNav();
        scheduleSave();
      });
    });

    $("recip-count").textContent = " (" + state.recipients.length + ")";
    $("print-all-n").textContent = state.recipients.length;
  }

  function updateNav() {
    $("nav-count").textContent = (active + 1) + " of " + state.recipients.length;
    reloadPreview();
  }

  fieldIds.forEach(function (id) {
    var el = $("f-" + id);
    el.addEventListener("input", scheduleSave);
    el.addEventListener("change", scheduleSave);
  });

  Array.prototype.forEach.call(document.querySelectorAll(".doctype-tab"), function (btn) {
    btn.addEventListener("click", function () {
      docType = btn.getAttribute("data-type");
      Array.prototype.forEach.call(document.querySelectorAll(".doctype-tab"), function (b) {
        b.classList.toggle("active", b === btn);
      });
      reloadPreview();
    });
  });

  $("prev").addEventListener("click", function () {
    active = (active - 1 + state.recipients.length) % state.recipients.length;
    renderRecipients();
    updateNav();
  });
  $("next").addEventListener("click", function () {
    active = (active + 1) % state.recipients.length;
    renderRecipients();
    updateNav();
  });
  $("add-recip").addEventListener("click", function () {
    state.recipients.push({ name: "Rev. New Recipient", salutation: "Dear Rev. Recipient,", lang: "en", address: "" });
    active = state.recipients.length - 1;
    renderRecipients();
    updateNav();
    scheduleSave();
  });

  // --- Bulk add: parse pasted names/filenames into recipients -----------
  function parseRecipientLine(raw) {
    var line = raw.trim();
    if (!line) return null;

    // Strip a path (keep the filename) and a trailing extension.
    line = line.replace(/^["']|["']$/g, "");
    line = line.split(/[\\/]/).pop();
    line = line.replace(/\.(pdf|pub|docx?|txt)$/i, "");

    // Language: default English; French only if the line spells it out.
    var lang = "en";
    if (/\bfrench\b/i.test(line)) { lang = "fr"; line = line.replace(/\bfrench\b/i, "").trim(); }
    if (/\benglish\b/i.test(line)) { lang = "en"; line = line.replace(/\benglish\b/i, "").trim(); }

    // Strip a common leading label like "invitation letter for 15 anniversary - "
    // or "invitation letter 2025 moisson (3) " down to the name itself.
    var dashParts = line.split(" - ");
    if (dashParts.length > 1) {
      line = dashParts[dashParts.length - 1].trim();
    } else {
      var m = line.match(/\)\s*(.+)$/);
      if (m) line = m[1].trim();
    }
    // A leftover "for" is common after stripping a marker like "French for X".
    line = line.replace(/^for\s+/i, "").trim();
    line = line.replace(/\.+$/, "").trim(); // stray trailing periods, e.g. "Elza A.."
    if (!line) return null;

    var hasTitle = TITLE_WORDS.some(function (t) { return line.indexOf(t) === 0; });
    var salutation = lang === "fr"
      ? (hasTitle ? "Cher " + line + "," : "Cher/Chère " + line + ",")
      : "Dear " + line + ",";

    return { name: line, salutation: salutation, lang: lang, address: "" };
  }

  $("bulk-add").addEventListener("click", function () {
    var lines = $("bulk-input").value.split("\n");
    var added = 0;
    lines.forEach(function (line) {
      var r = parseRecipientLine(line);
      if (r) { state.recipients.push(r); added++; }
    });
    if (added > 0) {
      $("bulk-input").value = "";
      active = state.recipients.length - 1;
      renderRecipients();
      updateNav();
      scheduleSave();
    }
  });

  // Print/download links open in a new tab or navigate directly; make sure
  // the server has the latest edits first instead of racing a debounce.
  function guardedClick(e) {
    if (!saveTimer) return; // nothing pending — let the link navigate normally
    e.preventDefault();
    var url = e.currentTarget.href;
    var target = e.currentTarget.target || "_self";
    clearTimeout(saveTimer);
    saveState(function () { window.open(url, target, "noopener"); });
  }
  $("print-one").addEventListener("click", guardedClick);
  $("print-all").addEventListener("click", guardedClick);
  $("dl-docx").addEventListener("click", guardedClick);

  // --- Draft switcher -----------------------------------------------
  var docSwitch = $("doc-switch");
  if (docSwitch) {
    docSwitch.addEventListener("change", function () {
      window.location.href = "/?doc=" + encodeURIComponent(docSwitch.value);
    });
  }
  var newDocBtn = $("new-doc");
  if (newDocBtn) {
    newDocBtn.addEventListener("click", function () {
      var name = window.prompt("Name this draft:", "Untitled draft");
      if (name === null) return;
      fetch("/documents/new", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name }),
      })
        .then(function (r) { return r.json(); })
        .then(function (r) { window.location.href = "/?doc=" + r.id; });
    });
  }

  renderRecipients();
  updateNav();
})();
