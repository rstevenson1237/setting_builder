/* The referee's tools: notes on each location, the campaign log and the party's character sheets.
   Everything is one campaign, kept in this browser's localStorage under one key per setting. OSR VTT
   shares the clock and the party there (its src/lib/book.ts), so a change to the shape of either is a
   change to both. The campaign can be kept in the cloud instead, in a room that the players and the
   table open too; a backup is an exported file. Pages mark where each tool goes:
     section.ref-notes[data-location]   a location's notes (location pages)
     a.location-row[data-location]      a count of its notes (region pages)
     #referee-app[data-view]            "referee" (the campaign log), "party" (the character sheets
                                        and the screen that creates each character),
                                        "party-treasure" (what the party took, shared out onto the sheets) or
                                        "hirelings" (who was sought, who was hired and what they are owed) or
                                        "player" (one player's own sheets, in the room its address names)
   app.js fires "cite-shown" when a citation's box shows an entry; a treasure's or key's gains a
   Take button, lore a Found button and a creature a Vanquished button. Every save fires
   "records-changed"; time.js keeps the campaign's time here through window.refereeRecords. */
(function () {
  "use strict";

  var body = document.body;
  var SETTING = body.getAttribute("data-setting") || "setting";
  // A player's page keeps its own characters apart from any referee's in the same browser.
  var PLAYER = !!document.querySelector('#referee-app[data-view="player"]');
  var ROOM = PLAYER ? new URLSearchParams(location.search).get("room") || "" : "";
  var KEY = PLAYER ? "player:" + SETTING + ":" + ROOM : "referee:" + SETTING;
  var ROOT = (body.getAttribute("data-cites") || "cites.json").replace(/cites\.json$/, "");
  var DICE = ["d4", "d6", "d8", "d10", "d12"];
  var POOLS = [["combat", "Combat"], ["skill", "Skill"], ["magic", "Magic"]];
  var WORN = 5, CARRIED = 10;       // the wt a character may wear and carry

  // -------------------------------------------------------------------------
  // The store
  // -------------------------------------------------------------------------

  function blank() { return { version: 1, day: 1, notes: {}, log: [], party: [], drafts: {}, marks: {}, treasure: [], split: { mode: "even", out: {}, amounts: {} },
    hirelings: [], repute: {}, time: null }; }

  function load() {
    var data = blank();
    try {
      var saved = JSON.parse(localStorage.getItem(KEY) || "null");
      if (saved && typeof saved === "object") { Object.keys(data).forEach(function (k) { if (k in saved) { data[k] = saved[k]; } }); }
    } catch (e) { /* unreadable or unavailable: start empty */ }
    return data;
  }

  var store = load();

  function keep() {
    try {
      localStorage.setItem(KEY, JSON.stringify(store));
    } catch (e) {
      notice("Not saved: this browser's storage is full or turned off. Export a backup now.");
    }
  }
  function save() {
    keep();
    sendSoon();
    document.dispatchEvent(new CustomEvent("records-changed"));
  }

  // Ids sort in the order they were made, which is how a list from the cloud is put in order.
  var lastId = 0;
  function uid() { lastId = Math.max(lastId + 1, Date.now()); return lastId.toString(36) + Math.random().toString(36).slice(2, 7); }
  // Where the campaign is kept, for the pages' hints.
  function kept() { return link ? "Kept in the cloud" : "Kept in this browser"; }
  // Time that goes by burns the table's torches down, as it does there (pass() in its store.svelte.ts).
  function burn(minutes) {
    var ended = [];
    ((store.time || {}).timers || []).forEach(function (t) {
      if (minutes <= 0 || t.left <= 0) { return; }
      t.left -= minutes / 10;
      if (t.left <= 0) { ended.push(t.name + (t.table ? ": roll for it at the table." : ": time is up.")); t.left = t.every ? t.every - (-t.left % t.every) : 0; }
    });
    if (ended.length) { notice(ended.join(" ")); }
  }
  function today() { return new Date().toISOString().slice(0, 10); }

  // -------------------------------------------------------------------------
  // Drawing helpers
  // -------------------------------------------------------------------------

  // h("p", {class: "hint"}, "text", child...) - an element; on* attributes are listeners.
  function h(tag, attrs) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      var v = attrs[k];
      if (v === null || v === undefined || v === false) { return; }
      if (k.slice(0, 2) === "on") { node.addEventListener(k.slice(2), v); }
      else if (k === "value") { node.value = v; }
      else if (k === "checked") { node.checked = !!v; }
      else { node.setAttribute(k, v === true ? "" : v); }
    });
    for (var i = 2; i < arguments.length; i++) { append(node, arguments[i]); }
    return node;
  }

  function append(node, child) {
    if (child === null || child === undefined || child === false) { return; }
    if (Array.isArray(child)) { child.forEach(function (c) { append(node, c); }); return; }
    node.appendChild(typeof child === "object" ? child : document.createTextNode(String(child)));
  }

  function button(label, onclick, cls) {
    return h("button", { type: "button", class: cls || "ref-btn", onclick: onclick }, label);
  }

  // A button that asks once more before it acts: the first press arms it, the second acts.
  // `ask` may be a function; where it returns nothing, the first press acts.
  function guarded(label, ask, act, cls) {
    var b = button(label, function () {
      var question = typeof ask === "function" ? ask() : ask;
      if (!question || b.getAttribute("data-armed")) { act(); return; }
      b.setAttribute("data-armed", "1");
      b.textContent = question;
      setTimeout(function () { b.removeAttribute("data-armed"); b.textContent = label; }, 4000);
    }, (cls || "ref-btn") + " ref-danger");
    return b;
  }

  function notice(text) {
    var n = h("div", { class: "ref-notice", role: "status" }, text);
    body.appendChild(n);
    setTimeout(function () { n.remove(); }, 4000);
  }

  function download(name, data) {
    var url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 1)], { type: "application/json" }));
    var a = h("a", { href: url, download: name });
    body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  function readFile(input, then) {
    var file = input.files && input.files[0];
    if (!file) { return; }
    file.text().then(function (text) {
      var data;
      try { data = JSON.parse(text); } catch (e) { notice("That file is not a backup or a character."); return; }
      then(data);
    });
    input.value = "";
  }

  function locationHref(code) {
    var parts = code.split(".");
    return ROOT + "region/" + parts[0] + "/" + parts[1] + ".html";
  }

  // Location names, read from the site's search index.
  var names = null;
  function locationNames() {
    if (!names) {
      names = fetch(ROOT + "search-index.json").then(function (r) { return r.json(); }).then(function (entries) {
        var out = {};
        entries.forEach(function (e) {
          if (e.type === "Location") { out[e.title.split(" ")[0]] = e.title; }
        });
        return out;
      }).catch(function () { return {}; });
    }
    return names;
  }

  // -------------------------------------------------------------------------
  // Tooltips: one box, shown beside what is hovered, focused or tapped
  // -------------------------------------------------------------------------

  var tipBox = null, touched = false;      // a tap's tooltip stays until the next tap or scroll
  document.addEventListener("pointerdown", function (e) { touched = e.pointerType === "touch"; hideTip(); }, true);
  function hideTip() { if (tipBox) { tipBox.hidden = true; } }

  function showTip(node, title, words) {
    if (!tipBox) {
      tipBox = h("div", { class: "ref-tip", role: "tooltip", hidden: true });
      body.appendChild(tipBox);
      document.addEventListener("keydown", function (e) { if (e.key === "Escape") { hideTip(); } });
      window.addEventListener("scroll", hideTip, { passive: true });
    }
    tipBox.replaceChildren(h("strong", {}, title), h("div", {}, words));
    tipBox.hidden = false;
    var at = node.getBoundingClientRect(), box = tipBox.getBoundingClientRect();
    var left = Math.max(8, Math.min(at.left, document.documentElement.clientWidth - box.width - 8));
    var above = at.bottom + box.height + 14 > window.innerHeight && at.top > box.height + 14;
    tipBox.style.left = left + "px";
    tipBox.style.top = (above ? at.top - box.height - 6 : at.bottom + 6) + "px";
  }

  // Gives a node a tooltip; a node with no words to show is left as it is.
  function tip(node, title, words) {
    if (!words) { return node; }
    function show() { showTip(node, title, words); }
    node.addEventListener("mouseenter", show);
    node.addEventListener("mouseleave", function () { if (!touched) { hideTip(); } });
    node.addEventListener("focusin", show);
    node.addEventListener("focusout", hideTip);
    node.addEventListener("click", show);
    var control = node.matches("button, input") ? node : node.querySelector("input");
    if (control) { control.setAttribute("aria-description", words); }
    return node;
  }

  // A word of the rules, underlined where a tooltip explains it.
  function term(label, words, title) {
    return words ? tip(h("button", { type: "button", class: "ref-term" }, label), title || label, words) : h("span", {}, label);
  }

  // What a feature's kind means: "Talent — Prayer" is a Talent.
  function kindTip(kind) { return rules.tips[{ Skill: "Skills" }[kind] || kind.split(" ")[0]]; }

  // -------------------------------------------------------------------------
  // Notes: a location's, and the campaign log's, each stamped with the in-game day
  // -------------------------------------------------------------------------

  function noteList(notes, onchange) {
    if (!notes.length) { return h("p", { class: "hint" }, "No notes yet."); }
    return h("ul", { class: "ref-note-list" }, notes.slice().reverse().map(function (note) {
      var text = h("div", { class: "ref-note-text" }, note.text);
      return h("li", { class: "ref-note" },
        h("div", { class: "ref-note-head" },
          h("span", { class: "ref-note-day" }, "Day " + note.day),
          h("span", { class: "hint" }, " · " + note.at),
          h("span", { class: "ref-note-actions" },
            button("Edit", function () {
              var area = h("textarea", { class: "ref-text", rows: 3, value: note.text, "data-hold": true });
              text.replaceWith(h("div", {}, area, button("Save", function () {
                note.text = area.value.trim() || note.text;
                save(); onchange();
              })));
              area.focus();
            }),
            guarded("Delete", "Delete?", function () {
              notes.splice(notes.indexOf(note), 1);
              save(); onchange();
            }))),
        text);
    }));
  }

  function noteForm(placeholder, add) {
    var area = h("textarea", { class: "ref-text", rows: 3, placeholder: placeholder });
    var day = h("input", { type: "number", min: 1, class: "ref-num", value: store.day, "aria-label": "In-game day" });
    return h("div", { class: "ref-note-form" }, area,
      h("div", { class: "ref-row" },
        h("label", {}, "Day ", day),
        button("Add note", function () {
          var text = area.value.trim();
          if (!text) { area.focus(); return; }
          area.value = "";
          add({ id: uid(), day: parseInt(day.value, 10) || store.day, at: today(), text: text });
          save();
        }, "ref-btn ref-primary")));
  }

  function drawLocationNotes(section) {
    var code = section.getAttribute("data-location");
    var byHand = h("details", { class: "ref-by-hand" }, h("summary", {}, "Add treasure found here"), findForm(code));
    function draw() {
      var notes = store.notes[code] || [];
      var typed = section.querySelector(".ref-note-form > .ref-text");      // kept across a redraw
      section.replaceChildren(
        h("h2", {}, "Referee notes"),
        h("p", { class: "hint" }, "What the party did here and what it changed. " + kept() + "; back it up from the ",
          h("a", { href: ROOT + "referee.html" }, "Campaign Log"), "."),
        noteList(notes, function () { if (!notes.length) { delete store.notes[code]; save(); } draw(); }),
        noteForm("What happened at " + code + "?", function (note) {
          (store.notes[code] = store.notes[code] || []).push(note);
          draw();
        }), byHand);
      if (typed) { section.querySelector(".ref-note-form > .ref-text").value = typed.value; }
    }
    section.hidden = false;
    draw();
    return draw;
  }

  function markLocationRows() {
    document.querySelectorAll("a.location-row[data-location]").forEach(function (row) {
      var old = row.querySelector(".ref-count");
      if (old) { old.remove(); }
      var n = (store.notes[row.getAttribute("data-location")] || []).length;
      if (n) {
        row.querySelector(".loc-name").appendChild(
          h("span", { class: "badge ref-count", title: n + " referee note" + (n > 1 ? "s" : "") }, "✎ " + n));
      }
    });
  }

  // -------------------------------------------------------------------------
  // The campaign log: the day, the log, every location's notes, and the backup
  // -------------------------------------------------------------------------

  // The in-game day with its buttons, and whose wages have run out by it.
  function dayRow(onchange) {
    var dayOut = h("strong", { class: "ref-day" }), due = h("p", {});
    function show() {
      var owed = store.hirelings.filter(function (w) { return w.status === "hired" && w.as === "hireling" && !isPaid(w); });
      dayOut.textContent = store.day;
      due.replaceChildren(owed.length ? h("span", { class: "ref-warn" }, "⚠ Not paid for today: " + owed.map(calledHand).join(", ") + ". ") : "",
        owed.length && !document.querySelector('#referee-app[data-view="hirelings"]') ? h("a", { href: ROOT + "hirelings.html" }, "Pay them") : "");
      due.hidden = !owed.length;
    }
    function setDay(d) {
      var before = store.day;
      store.day = Math.max(1, d);
      burn((store.day - before) * 1440);
      if (store.time) { store.time.past = []; }
      save(); show(); onchange();
    }
    show();
    if (atTable()) { return h("div", {}, h("p", {}, "Day ", dayOut, ". The day moves at the table."), due); }
    return h("div", {}, h("div", { class: "ref-row" },
      button("−", function () { setDay(store.day - 1); }), h("span", {}, "Day "), dayOut,
      button("+", function () { setDay(store.day + 1); })), due);
  }

  function drawReferee(app) {
    var log = h("div");
    function drawLog() {
      var typed = app.querySelector(".ref-note-form > .ref-text");      // kept across a redraw
      log.replaceChildren(
        noteForm("What happened this session?", function (note) { store.log.push(note); drawLog(); }),
        noteList(store.log, drawLog));
      if (typed) { log.querySelector(".ref-text").value = typed.value; }
    }
    drawLog();

    var places = h("div");
    function drawPlaces() {
      var codes = Object.keys(store.notes).filter(function (c) { return store.notes[c].length; });
      if (!codes.length) {
        places.replaceChildren(h("p", { class: "hint" }, "No location has notes yet. Add them at the foot of a location's page."));
        return;
      }
      var latest = function (c) { return store.notes[c].reduce(function (m, n) { return Math.max(m, n.day); }, 0); };
      codes.sort(function (a, b) { return latest(b) - latest(a) || a.localeCompare(b); });
      locationNames().then(function (title) {
        places.replaceChildren(h("div", {}, codes.map(function (code) {
          return h("div", { class: "ref-place" },
            h("h3", {}, h("a", { href: locationHref(code) }, title[code] || code)),
            noteList(store.notes[code], function () {
              if (!store.notes[code].length) { delete store.notes[code]; save(); }
              drawPlaces();
            }));
        })));
      });
    }
    drawPlaces();

    var file = h("input", { type: "file", accept: ".json,application/json", hidden: true, onchange: function () {
      readFile(file, function (data) {
        if (!data || !Array.isArray(data.party) || typeof data.notes !== "object") {
          notice("That file is not a referee backup.");
          return;
        }
        store = blank();
        Object.keys(store).forEach(function (k) { if (k in data) { store[k] = data[k]; } });
        save();
        drawReferee(app);
        notice("Backup restored.");
      });
    } });

    app.replaceChildren(
      h("p", { class: "hint" }, "Everything on this page, the notes on each location and the ",
        h("a", { href: ROOT + "party.html" }, "Party"), "'s sheets, ",
        h("a", { href: ROOT + "party-treasure.html" }, "Treasure"), " and ",
        h("a", { href: ROOT + "hirelings.html" }, "Hirelings"), link ? " are kept in the cloud. Export a backup to keep a copy of your own."
          : " are kept in this browser only. Export a backup to keep them safe, or share the sheets with players from the Party page."),
      h("section", { class: "doc-section" }, h("h2", {}, "The table"), drawTable()),
      h("section", { class: "doc-section" },
        h("h2", {}, "In-game day"),
        dayRow(drawLog),
        h("p", { class: "hint" }, "New notes are stamped with this day.")),
      h("section", { class: "doc-section" }, h("h2", {}, "Log"), log),
      h("section", { class: "doc-section" }, h("h2", {}, "Location notes"), places),
      h("section", { class: "doc-section" },
        h("h2", {}, "Backup"),
        h("div", { class: "ref-row" },
          button("⬇ Export backup", function () {
            download("referee-" + (body.getAttribute("data-setting") || "setting") + "-" + today() + ".json", store);
          }, "ref-btn ref-primary"),
          button("Restore a backup…", function () { file.click(); }), file,
          guarded("Erase everything", link ? "Erase all notes and sheets, in the cloud too?" : "Erase all notes and sheets?", function () {
            store = blank(); save(); drawReferee(app);
          })),
        h("p", { class: "hint" }, "Restoring replaces everything here" + (link ? " and in the cloud" : "") + " with the file's contents.")));
  }

  // -------------------------------------------------------------------------
  // Treasure: taken from a citation, a table or by hand, noted where it was found, and kept until it
  // is shared out. A find is { id, take, cite, where, from, item, value, wt, note, secret, tell, to,
  // day, done }: `take` joins what was taken together to its note, `cite` strikes its citation
  // through, `to` is a character's id or "coin", and `done` says who had it once shared out.
  // -------------------------------------------------------------------------

  var COIN = "coin";
  // This page's path from the site's root.
  var PAGE = location.pathname.slice(new URL(ROOT || "./", location.href).pathname.length);
  var openBoxes = [];
  var citesLoad = null;
  function loadFinds() {
    citesLoad = citesLoad || fetch(ROOT + "cites.json").then(function (r) { return r.json(); }).then(function (data) { return data.finds || {}; });
    return citesLoad;
  }

  function number(v) { var n = parseFloat(v); return n > 0 ? n : 0; }
  function cn(n) { return Math.round(n).toLocaleString() + " cn"; }
  function isCoin(item) {      // coin alone, not coin mixed with plate or bars
    var thing = item.split(",")[0];
    return /\b(coins?|gold pieces|cn)\b/i.test(thing) && !/\band\b/i.test(thing);
  }

  function notesAt(where) { return where ? store.notes[where] || [] : store.log; }
  function takenText(take) {
    var finds = store.treasure.filter(function (f) { return f.take === take; });
    if (!finds.length) { return ""; }
    var from = finds[0].from, itself = from === from.split(":")[0] + ": " + finds[0].item;      // "Key: The Scale Seal"
    return (itself ? from.split(":")[0] + " taken" : "Treasure taken" + (from ? " (" + from + ")" : "")) + ": " + finds.map(function (f) {
      return f.item + (f.value === null && !f.wt ? "" : " (" + (f.value === null ? "value unknown" : cn(f.value)) + ", " + f.wt + " wt)");
    }).join("; ");
  }

  // Changes finds taken together, and their note with them unless the referee has rewritten it.
  function changeTake(find, change) {
    var before = takenText(find.take);
    change();
    var after = takenText(find.take), notes = notesAt(find.where);
    notes.slice().forEach(function (n) {
      if (n.id !== find.take || n.text !== before) { return; }
      if (after) { n.text = after; } else { notes.splice(notes.indexOf(n), 1); }
    });
    if (find.where && !notes.length) { delete store.notes[find.where]; }
    save();
  }

  function takeFinds(finds, from, where, cite) {
    var take = uid();
    finds.forEach(function (f) {
      store.treasure.push({ id: uid(), take: take, cite: cite || "", where: where || "", from: from,
        item: f.item[0].toUpperCase() + f.item.slice(1), value: f.value, wt: f.wt, note: f.note || "", secret: !!f.secret, tell: !f.secret,
        to: isCoin(f.item) ? COIN : "", day: store.day, done: "" });
    });
    var note = { id: take, day: store.day, at: today(), text: takenText(take) };
    if (where) { (store.notes[where] = store.notes[where] || []).push(note); } else { store.log.push(note); }
    save();
    redrawAll();
  }

  function putBack(finds) {
    finds.forEach(function (f) {
      changeTake(f, function () { store.treasure.splice(store.treasure.indexOf(f), 1); });
    });
    redrawAll();
  }

  // Where a citation stands: its page's location, or the location that opens its line on a region's
  // page. The same treasure cited on both has one key, so taking it strikes it through on both.
  function citeOf(link) {
    var section = document.querySelector("section.ref-notes[data-location]");
    var line = link.closest("li, td, p, tr"), scope = document;
    var where = section ? section.getAttribute("data-location") : "";
    if (!where && line) {
      where = (line.textContent.trim().match(/^[A-Z]+\.\d+\b/) || [""])[0];
      if (where) { scope = line; }
    }
    var what = [link.getAttribute("data-table"), link.getAttribute("data-title")].filter(Boolean).join(": ");
    if ((MARKED[link.getAttribute("data-table")] || {}).once) { return { where: where, key: what }; }
    var alike = Array.prototype.filter.call(scope.querySelectorAll("a.cite"), function (a) {
      return !a.closest(".cite-box") && a.getAttribute("data-table") === link.getAttribute("data-table") && a.getAttribute("data-title") === link.getAttribute("data-title");
    });
    return { where: where, key: [where || PAGE, what, Math.max(0, alike.indexOf(link))].join("|") };
  }
  function takenFrom(key) { return store.treasure.filter(function (f) { return f.cite === key; }); }

  // What a click marks besides treasure. A `once` entry is one thing wherever it is cited, so its
  // mark strikes every citation and its own entry; a Bestiary creature's strikes the one citation.
  var MARKED = {
    "Keys": { once: true, take: "Take key" },      // taken as treasure is, and still cited at its door
    "Lore": { once: true, act: "Mark as found", done: "Found", note: "Lore found" },
    "Named Creatures": { once: true, act: "Mark as vanquished", done: "Vanquished", note: "Vanquished" },
    "Inhabitants": { once: true, act: "Mark as vanquished", done: "Vanquished", note: "Vanquished" },
    "Bestiary": { act: "Mark as vanquished", done: "Vanquished", note: "Vanquished" }
  };
  // The button that marks an entry, or once marked its day and an undo.
  // What lore says goes into its note, read from the box or card the button stands in.
  function drawMark(bar, kind, at, text) {
    var says = Array.prototype.filter.call(bar.parentNode.querySelectorAll("th"), function (th) { return th.textContent === "Text"; })[0];
    if (says) { text += "\n" + says.nextElementSibling.textContent; }
    var mark = store.marks[at.key];
    if (!mark) {
      bar.replaceChildren(button(kind.act, function () {
        var note = { id: uid(), day: store.day, at: today(), text: kind.note + ": " + text };
        store.marks[at.key] = { note: note.id, where: at.where, text: note.text, day: note.day };
        if (at.where) { (store.notes[at.where] = store.notes[at.where] || []).push(note); } else { store.log.push(note); }
        save(); redrawAll();
        notice(kind.done + ": added to the " + (at.where ? "notes at " + at.where : "Campaign Log") + ".");
      }, "ref-btn ref-primary"));
      return;
    }
    bar.replaceChildren(h("div", { class: "ref-row" }, h("strong", {}, kind.done + " on day " + mark.day), button("Undo", function () {
      var notes = notesAt(mark.where);
      var note = notes.filter(function (n) { return n.id === mark.note && n.text === mark.text; })[0];
      if (note) { notes.splice(notes.indexOf(note), 1); }      // a note the referee rewrote stays
      if (mark.where && !notes.length) { delete store.notes[mark.where]; }
      delete store.marks[at.key];
      save(); redrawAll();
    })));
  }

  // An entry's own card, on the page of its table.
  document.querySelectorAll(".registry-card[data-table]").forEach(function (card) {
    var kind = MARKED[card.getAttribute("data-table")], title = card.getAttribute("data-title");
    if (!kind || !kind.once) { return; }
    if (kind.take) {
      loadFinds().then(function (tables) {
        openBoxes.push(takeBar(card, card.getAttribute("data-table"), title, { where: "", key: card.getAttribute("data-table") + ": " + title }));
        openBoxes[openBoxes.length - 1].offer(tables[card.getAttribute("data-table")][title], false);
      }).catch(function () { /* no data: the card stays a plain entry */ });
      return;
    }
    var bar = h("div", { class: "ref-take" }), at = { where: "", key: card.getAttribute("data-table") + ": " + title };
    card.appendChild(bar);
    openBoxes.push({ draw: function () {
      card.querySelector("h3").classList.toggle("ref-taken", !!store.marks[at.key]);
      drawMark(bar, kind, at, title);
    } });
  });

  function markTaken() {
    var keys = Object.assign({}, store.marks);
    store.treasure.forEach(function (f) { if (f.cite) { keys[f.cite] = f; } });
    document.querySelectorAll("a.cite, button.who[data-table]").forEach(function (a) {
      if (a.closest(".cite-box")) { return; }
      // A key is struck through where it was found; at its door, the citation says who has it.
      var at = citeOf(a), by = keys[at.key], node = a.closest(".notation") || a;
      var held = !!by && a.getAttribute("data-table") === "Keys" && at.where !== by.where;
      node.classList.toggle("ref-taken", !!by && !held);
      node.classList.toggle("ref-held", held);
      if (held) { node.setAttribute("data-held", (by.done || "the party") + " has it"); }
    });
    openBoxes.forEach(function (b) { b.draw(); });
  }

  document.addEventListener("cite-shown", function (e) {
    var d = e.detail, kind = MARKED[d.table];
    if (kind && !kind.take) {
      var at = citeOf(d.link), bar = d.box.querySelector(".ref-take") || d.box.appendChild(h("div", { class: "ref-take" }));
      openBoxes = openBoxes.filter(function (b) { return b.box !== d.box; });
      var drawn = { box: d.box, draw: function () { drawMark(bar, kind, at, d.key + (d.count > 1 ? " x" + d.count : "")); } };
      openBoxes.push(drawn);
      drawn.draw();
      return;
    }
    loadFinds().then(function (tables) {
      var finds = (tables[d.table] || {})[d.key];
      if (!finds) { return; }
      var open = openBoxes.filter(function (b) { return b.box === d.box; })[0];
      if (!open) {
        var at = citeOf(d.link);
        if (d.link.closest(".cite-box")) { at.key = ""; }      // cited within a box: nothing on the page to strike
        open = takeBar(d.box, d.table, d.key, at);
        openBoxes.push(open);
      }
      open.key = d.key;
      open.offer(finds, d.link.getAttribute("data-cite") === "roll");
    }).catch(function () { /* no data: the box stays a plain citation */ });
  });

  // The foot of a box or card that offers its finds to be taken or, once taken, says so and offers
  // them back. A find that names its own place (a key's `at`) is noted there, wherever it is taken from.
  function takeBar(box, table, key, at) {
    var bar = box.appendChild(h("div", { class: "ref-take" })), finds = [], from = "";
    var isKey = !!(MARKED[table] || {}).take;
    var self = { box: box, key: key, offer: function (offered, rolled) {
      finds = offered;
      from = rolled ? table + ", rolled " + self.key : table.replace(/s$/, "") + ": " + self.key;
      self.draw();
    }, draw: function () {
      var taken = at.key ? takenFrom(at.key) : [];
      var waiting = taken.filter(function (f) { return !f.done; });
      box.classList.toggle("ref-took", taken.length > 0 && !isKey);      // a key's box still says what it opens
      if (box.matches(".registry-card")) { box.querySelector("h3").classList.toggle("ref-taken", taken.length > 0); }
      if (!taken.length) {
        bar.replaceChildren(button(isKey ? MARKED[table].take : "Take treasure", function () {
          takeFinds(finds, from, isKey ? finds[0].at : at.where, at.key);
          notice("Added to the Treasure page.");
        }, "ref-btn ref-primary"));
        return;
      }
      bar.replaceChildren(
        h("div", {}, "Taken on day " + taken[0].day + " (" + taken[0].from + "):"),
        h("ul", {}, taken.map(function (f) { return h("li", {}, f.item, f.done ? h("span", { class: "hint" }, " · to " + f.done) : null); })),
        h("div", { class: "ref-row" },
          h("a", { class: "ref-btn", href: ROOT + "party-treasure.html" }, "Share it out"),
          waiting.length ? guarded("Put it back", "Put it back?", function () { putBack(waiting); })
            : button("Clear the mark", function () { taken.forEach(function (f) { f.cite = ""; }); save(); redrawAll(); })));
    } };
    return self;
  }

  function findForm(where) {
    var item = h("input", { class: "ref-input", placeholder: "What was found", "aria-label": "Treasure", "data-hold": true });
    var value = h("input", { type: "number", min: 0, class: "ref-num", placeholder: "Value", "aria-label": "Value in cn" });
    var wt = h("input", { type: "number", min: 0, step: "any", class: "ref-num", placeholder: "Weight", "aria-label": "Weight in wt" });
    return h("form", { class: "ref-row", onsubmit: function (e) {
      e.preventDefault();
      var name = item.value.trim();
      if (!name) { item.focus(); return; }
      var coins = Math.round(number(value.value));
      takeFinds([{ item: name, value: coins, wt: wt.value === "" && isCoin(name) ? Math.floor(coins / 100) : number(wt.value) }], "", where);
      item.value = value.value = wt.value = "";
      notice("Added to the Treasure page.");
    } }, item, h("label", {}, value, " cn"), h("label", {}, wt, " wt"), h("button", { type: "submit", class: "ref-btn ref-primary" }, "Add treasure"));
  }

  // What each character in the split gets of `pot` coins, in whole coins. Coins left by the rounding
  // go one each from the top of the list; fixed amounts may leave coins over.
  function splitCoins(pot) {
    var split = store.split, sharing = store.party.filter(function (c) { return !split.out[c.id]; }), got = {};
    if (split.mode === "amounts") {
      sharing.forEach(function (c) { got[c.id] = Math.floor(number(split.amounts[c.id])); });
      return got;
    }
    var share = function (c) { return split.mode === "even" ? 1 : shareOf(c); };
    sharing = sharing.filter(function (c) { return share(c) > 0; });
    var total = sharing.reduce(function (n, c) { return n + share(c); }, 0), left = pot;
    sharing.forEach(function (c) { got[c.id] = Math.floor(pot * share(c) / total); left -= got[c.id]; });
    sharing.forEach(function (c) { if (left > 0) { got[c.id]++; left--; } });
    return got;
  }
  // A character's share of coin is kept on their sheet: 1 unless it says otherwise.
  function shareOf(c) { return c.share === undefined ? 1 : number(c.share); }

  function drawTreasure(app) {
    var split = store.split;
    var waiting = store.treasure.filter(function (f) { return !f.done; });
    var shared = store.treasure.filter(function (f) { return f.done; });
    var known = {};
    store.party.forEach(function (c) { known[c.id] = c; });
    waiting.forEach(function (f) { if (f.to !== COIN && !known[f.to]) { f.to = ""; } });
    function redraw() { save(); drawTreasure(app); }
    function called(c) { return c.name || "Unnamed " + c.class; }

    // What sharing out as now set would do: the coins, and each character's load after it.
    function plan() {
      var pot = waiting.reduce(function (n, f) { return n + (f.to === COIN ? f.value || 0 : 0); }, 0);
      var got = splitCoins(pot);
      var given = store.party.reduce(function (n, c) { return n + (got[c.id] || 0); }, 0);
      return { pot: pot, given: given, each: store.party.map(function (c) {
        var items = waiting.filter(function (f) { return f.to === c.id; }), coins = got[c.id] || 0;
        var after = carriedBy(c, weightOf(items), coins);
        return { c: c, items: items, coins: coins, now: carriedBy(c), after: after, over: after > CARRIED && (items.length > 0 || coins > 0) };
      }) };
    }

    var cells = {}, summary = h("p", { class: "ref-totals", role: "status" });
    function tally() {
      var p = plan();
      p.each.forEach(function (x) {
        cells[x.c.id].coins.textContent = cn(x.coins);
        cells[x.c.id].items.textContent = x.items.length || "–";
        cells[x.c.id].load.replaceChildren(x.now + " → " + x.after + " / " + CARRIED + " wt",
          x.over ? h("div", { class: "ref-warn" }, "⚠ Over by " + tidy(x.after - CARRIED) + " wt: Encumbered") : "");
      });
      summary.replaceChildren("Coin to share: " + cn(p.pot),
        p.given > p.pot ? h("span", { class: "ref-warn" }, " · the amounts come to " + cn(p.given - p.pot) + " more than that")
          : p.pot > p.given ? h("span", { class: "hint" }, " · " + cn(p.pot - p.given) + " stays here") : "");
      return p;
    }

    var rows = waiting.map(function (f) {
      function edit(key, attrs, read) {
        return h("input", Object.assign({ class: "ref-input", value: f[key] === null ? "" : f[key], onchange: function (e) {
          changeTake(f, function () { f[key] = read(e.target.value); });
          tally();
        } }, attrs));
      }
      var goes = h("select", { class: "ref-input", "aria-label": "Goes to", onchange: function (e) {
        f.to = e.target.value;
        save();
        var over = tally().each.filter(function (x) { return x.c.id === f.to && x.over; })[0];
        if (over) { notice("⚠ That is more than " + called(over.c) + " can carry: " + over.after + " of " + CARRIED + " wt."); }
      } },
        h("option", { value: "" }, "Not assigned"),
        h("option", { value: COIN }, isCoin(f.item) ? "Shared as coin" : "Sold, shared as coin"),
        store.party.map(function (c) { return h("option", { value: c.id }, called(c)); }));
      goes.value = f.to;
      return h("tr", {},
        h("td", {}, edit("item", { "aria-label": "Treasure" }, function (v) { return v.trim() || f.item; }),
          h("div", { class: "hint" }, f.where ? [h("a", { href: locationHref(f.where) }, f.where), " · "] : null, (f.from ? f.from + " · " : "") + "day " + f.day),
          f.note ? h("div", { class: "ref-find-note" }, f.note, " ",
            h("label", { class: "ref-check" }, h("input", { type: "checkbox", checked: f.tell, onchange: function (e) { f.tell = e.target.checked; save(); } }), " write this on the sheet")) : null),
        h("td", {}, edit("value", { type: "number", min: 0, placeholder: "?", "aria-label": "Value in cn" }, function (v) { return v === "" ? null : Math.round(number(v)); })),
        h("td", {}, edit("wt", { type: "number", min: 0, step: "any", "aria-label": "Weight in wt" }, number)),
        h("td", {}, goes),
        h("td", {}, guarded("✕", "Put back?", function () { putBack([f]); })));
    });

    var asked = split.mode === "shares" ? "Shares" : split.mode === "amounts" ? "Amount" : "";
    var people = store.party.map(function (c) {
      var cell = cells[c.id] = { coins: h("td"), items: h("td"), load: h("td") };
      return h("tr", {},
        h("td", {}, h("a", { href: ROOT + "party.html#c=" + c.id }, called(c))),
        h("td", {}, h("input", { type: "checkbox", checked: !split.out[c.id], "aria-label": called(c) + " shares the coin", onchange: function (e) {
          if (e.target.checked) { delete split.out[c.id]; } else { split.out[c.id] = true; }
          redraw();
        } })),
        asked ? h("td", {}, h("input", { type: "number", min: 0, step: split.mode === "shares" ? "any" : 1, class: "ref-num", disabled: !!split.out[c.id],
          value: split.mode === "shares" ? shareOf(c) : split.amounts[c.id] || 0, "aria-label": asked + " for " + called(c),
          oninput: function (e) {
            if (split.mode === "shares") { c.share = number(e.target.value); } else { split.amounts[c.id] = Math.floor(number(e.target.value)); }
            save(); tally();
          } })) : null,
        cell.coins, cell.items, cell.load);
    });

    var mode = h("select", { class: "ref-input", "aria-label": "How coin is shared", onchange: function (e) { split.mode = e.target.value; redraw(); } },
      [["even", "Evenly"], ["shares", "By fixed shares"], ["amounts", "By fixed amounts"]].map(function (m) { return h("option", { value: m[0] }, m[1]); }));
    mode.value = split.mode;

    var shareOut = guarded("Share out onto the sheets", function () {
      var over = plan().each.filter(function (x) { return x.over; }).map(function (x) { return called(x.c); });
      return over.length ? "⚠ Over capacity: " + over.join(", ") + ". Share out anyway?" : "";
    }, function () {
      var p = plan();
      var unpriced = waiting.filter(function (f) { return f.to === COIN && f.value === null; })[0];
      if (unpriced) { notice("Set what " + unpriced.item + " sold for first."); return; }
      if (p.given > p.pot) { notice("The fixed amounts come to more than the coin there is."); return; }
      if (!p.given && !p.each.some(function (x) { return x.items.length; })) { notice("Nothing is assigned yet."); return; }
      p.each.forEach(function (x) {
        x.items.forEach(function (f) {
          var line = { qty: "1", item: f.item + (f.value ? " (" + cn(f.value) + ")" : ""), wt: f.wt ? String(f.wt) : "" };
          (f.wt ? x.c.carried : x.c.free).push(line);
          if (f.note && f.tell) { x.c.notes.push({ ref: f.where || "", text: f.item + ": " + f.note }); }
          f.done = called(x.c);
        });
        x.c.coins = (x.c.coins || 0) + x.coins;
      });
      if (p.given) {
        var paid = p.each.filter(function (x) { return x.coins; }).map(function (x) { return called(x.c) + " " + cn(x.coins); }).join(", ");
        waiting.forEach(function (f) { if (f.to === COIN) { f.done = paid; } });
        if (p.pot > p.given) {
          var rest = p.pot - p.given;
          store.treasure.push({ id: uid(), take: "", cite: "", where: "", from: "left from the last share", item: "Coin", value: rest,
            wt: Math.floor(rest / 100), note: "", secret: false, tell: false, to: COIN, day: store.day, done: "" });
        }
        split.amounts = {};
      }
      redraw();
      notice("Shared out onto the party's sheets.");
    }, "ref-btn ref-primary");

    // -- Rolling on a treasure table that no page cites
    var table = h("select", { class: "ref-input", "aria-label": "Table" });
    var roller = h("div", { class: "ref-row", hidden: true }, table, button("Roll", function () {
      loadFinds().then(function (tables) {
        var keys = Object.keys(tables[table.value]), key = keys[Math.floor(Math.random() * keys.length)];
        takeFinds(tables[table.value][key], table.value + ", rolled " + key);
        notice("Rolled " + key + ": " + tables[table.value][key][0].item + ".");
      });
    }));
    loadFinds().then(function (tables) {
      var rolled = Object.keys(tables).filter(function (t) { return /^\d+$/.test(Object.keys(tables[t])[0]); });
      append(table, rolled.map(function (t) { return h("option", { value: t }, t); }));
      roller.hidden = !rolled.length;
    }).catch(function () { /* no data: treasure can still be added by hand */ });

    app.replaceChildren(
      h("p", { class: "hint" }, "Treasure the party has taken and not yet shared out. To take a treasure, open its citation on any page and press Take treasure: ",
        "the citation is struck through and the find is noted at its location."),
      h("section", { class: "doc-section" },
        h("h2", {}, "To share out"),
        rows.length ? h("div", { class: "table-scroll" }, h("table", { class: "ref-table ref-finds" },
          h("tr", {}, h("th", {}, "Treasure"), h("th", {}, "Value (cn)"), h("th", {}, "wt"), h("th", {}, "Goes to"), h("th", {})), rows))
          : h("p", { class: "hint" }, "Nothing is waiting."),
        h("h3", {}, "Add treasure"), roller, findForm("")),
      h("section", { class: "doc-section" },
        h("h2", {}, "The party"),
        store.party.length ? [
          h("div", { class: "ref-line" }, h("span", { class: "ref-label" }, "Share coin"), h("div", {}, mode)),
          summary,
          h("div", { class: "table-scroll" }, h("table", { class: "ref-table ref-split" },
            h("tr", {}, h("th", {}, "Character"), h("th", {}, "In"), asked ? h("th", {}, asked) : null, h("th", {}, "Coin"), h("th", {}, "Items"), h("th", {}, "Carried")), people)),
          h("div", { class: "ref-row" }, shareOut)
        ] : h("p", { class: "hint" }, "No characters yet. Make them on the ", h("a", { href: ROOT + "party.html" }, "Party"), " page.")),
      shared.length ? h("section", { class: "doc-section" },
        h("h2", {}, "Shared out"),
        h("ul", {}, shared.slice().reverse().map(function (f) {
          return h("li", {}, f.item + (f.value ? " (" + cn(f.value) + ")" : ""), h("span", { class: "hint" }, " · to " + f.done + (f.where ? " · from " + f.where : "")));
        }))) : "");
    if (store.party.length) { tally(); }
  }

  // -------------------------------------------------------------------------
  // Hirelings and recruits: sought with the Recruitment move, then hired. Each is { id, status, as,
  // name, note, from, day } with status "found", "hired" or "gone". A hireling (as "hireling") adds
  // { job, fee, per, danger, paidTo }: the fee is for a "day", a "month" or a "task", and paidTo is
  // the last day paid for. A recruit (as "recruit") adds { class, share, sheet }: once their sheet is
  // made, their share is kept on it.
  // -------------------------------------------------------------------------

  var MONTH = 30;           // the days a month's wage covers
  var DANGER = 10;          // how many times the fee a hireling asks to step into danger
  var UNPAID = 0;           // a paidTo before the first day
  var hiring = { wages: [], regions: [], classes: [] };
  var hireNode = document.getElementById("hire-data");
  if (hireNode) { hiring = JSON.parse(hireNode.textContent); }

  function calledHand(w) { return w.name || (w.as === "hireling" && w.job ? "Unnamed " + w.job.toLowerCase() : "Unnamed"); }
  function sheetOf(w) { return store.party.filter(function (c) { return c.id === w.sheet; })[0]; }
  function isRecruit(c) { return store.hirelings.some(function (w) { return w.sheet === c.id && w.status === "hired"; }); }
  function isPaid(w) { return w.per === "task" ? w.paidTo > UNPAID : w.paidTo >= store.day; }
  function price(w) { return w.fee * (w.danger ? DANGER : 1); }

  // Puts an agreed share on a sheet. An even split would ignore it, so coin is then split by shares.
  function agreeShare(c, share) {
    c.share = share;
    if (share !== 1 && store.split.mode === "even") { store.split.mode = "shares"; }
  }

  function logged(text) { store.log.push({ id: uid(), day: store.day, at: today(), text: text }); }

  function wageOf(job) {      // the first figure of the job's wage, or null
    var found = hiring.wages.filter(function (w) { return w.job.toLowerCase() === job.trim().toLowerCase(); })[0];
    return found ? parseInt(found.wage.replace(/,/g, ""), 10) || null : null;
  }

  // Who pays: a character, whose sheet the coin leaves, or nobody whose coin is tracked here.
  function payerSelect(chosen, set) {
    var select = h("select", { class: "ref-input", "aria-label": "Paid by", onchange: function (e) { set(e.target.value); } },
      store.party.map(function (c) { return h("option", { value: c.id }, (c.name || "Unnamed " + c.class) + " (" + cn(c.coins || 0) + ")"); }),
      h("option", { value: "" }, "Coin not on a sheet"));
    select.value = chosen;
    return select;
  }

  // Takes coin from the payer's sheet, or says why it can't.
  function spend(payer, sum) {
    var c = store.party.filter(function (x) { return x.id === payer; })[0];
    if (!c) { return true; }
    if ((c.coins || 0) < sum) { notice((c.name || "Unnamed") + " has only " + cn(c.coins || 0) + " of the " + cn(sum) + "."); return false; }
    c.coins -= sum;
    return true;
  }

  var hirePayer = null, seek = { region: 0, coin: 100, rolled: "" };      // as last set on this page

  function drawHirelings(app) {
    function redraw() { save(); drawHirelings(app); }
    if (hirePayer === null || (hirePayer && !store.party.some(function (c) { return c.id === hirePayer; }))) {
      hirePayer = store.party.length ? store.party[0].id : "";
    }
    function paidBy() { return h("label", {}, "Paid by ", payerSelect(hirePayer, function (v) { hirePayer = v; redraw(); })); }
    function those(status, as) { return store.hirelings.filter(function (w) { return w.status === status && (!as || w.as === as); }); }

    function add(from) {
      store.hirelings.push({ id: uid(), status: "found", as: "hireling", name: "", note: "", from: from, day: store.day,
        job: "", fee: 0, per: "day", danger: false, paidTo: UNPAID, class: hiring.classes[0] || "", share: 1, sheet: "" });
    }

    // -- Recruitment: a die for each 100 cn, each success finding one person
    function search() {
      var region = hiring.regions[seek.region], sides = +region.die.slice(1), dice = Math.floor(number(seek.coin) / 100);
      if (!dice) { notice("Recruitment rolls one die for each 100 cn spent."); return; }
      var rolls = (seek.rolled.match(/\d+/g) || []).map(Number);
      if (rolls.length && (rolls.length !== dice || rolls.some(function (r) { return r < 1 || r > sides; }))) {
        notice(cn(dice * 100) + " rolls " + dice + " " + region.die + ": type that many results, or none to roll here.");
        return;
      }
      if (!spend(hirePayer, dice * 100)) { return; }
      while (rolls.length < dice) { rolls.push(1 + Math.floor(Math.random() * sides)); }
      var found = rolls.filter(function (r) { return r >= 4; }).length;
      var failed = !found && rolls.indexOf(1) >= 0;
      for (var i = 0; i < found; i++) { add(region.name); }
      if (failed) { store.repute[region.code] = store.day + 6; }
      var said = "Recruitment in " + region.name + ": " + cn(dice * 100) + ", rolled " + rolls.join(", ") + " on " + region.die + ". " +
        (found ? found + " found." : failed ? "Nobody found, and a bad reputation until day " + (store.day + 6) + "." : "Nobody suitable found.");
      logged(said);
      seek.rolled = "";
      redraw();
      notice(said);
    }
    function shunned() {
      var region = hiring.regions[seek.region];
      return region && store.repute[region.code] >= store.day ? store.repute[region.code] : 0;
    }
    var region = h("select", { class: "ref-input", "aria-label": "Region", onchange: function (e) { seek.region = +e.target.value; redraw(); } },
      hiring.regions.map(function (r, i) { return h("option", { value: i }, r.name + " (" + r.die + ")"); }));
    region.value = seek.region;
    var seeking = hiring.regions.length ? h("div", { class: "ref-seek" },
      h("div", { class: "ref-row" }, h("label", {}, "In ", region),
        h("label", {}, h("input", { type: "number", min: 100, step: 100, class: "ref-num", value: seek.coin, "aria-label": "Coin spent", oninput: function (e) { seek.coin = e.target.value; } }), " cn"),
        paidBy()),
      h("div", { class: "ref-row" },
        h("input", { class: "ref-input", value: seek.rolled, placeholder: "Rolled at the table? Type the dice: 5, 2", "aria-label": "Dice rolled at the table", oninput: function (e) { seek.rolled = e.target.value; } }),
        guarded("Seek", function () { return shunned() ? "Bad reputation until day " + shunned() + ". Seek anyway?" : ""; }, search, "ref-btn ref-primary")),
      shunned() ? h("p", { class: "ref-warn" }, "⚠ A bad reputation here until day " + shunned() + ".") : null) : null;

    // -- The fields each card is made of
    function typed(w, key, label, attrs) {
      return h("input", Object.assign({ class: "ref-input", value: w[key], placeholder: label, "aria-label": label,
        oninput: function (e) { w[key] = e.target.value; save(); } }, attrs));
    }
    function job(w) {
      return typed(w, "job", "Hired as", { list: "ref-jobs", onchange: function () {
        var wage = wageOf(w.job);
        if (wage !== null) { w.fee = w.per === "month" ? wage * MONTH : wage; }
        redraw();
      } });
    }
    function fee(w) {
      var per = h("select", { class: "ref-input", "aria-label": "Paid by the", onchange: function (e) {
        if (e.target.value === "month") { w.fee *= MONTH; } else if (w.per === "month") { w.fee = Math.round(w.fee / MONTH); }
        if (e.target.value === "task" || w.per === "task") { w.paidTo = UNPAID; }
        w.per = e.target.value;
        redraw();
      } }, ["day", "month", "task"].map(function (p) { return h("option", { value: p }, "a " + p); }));
      per.value = w.per;
      return h("span", { class: "ref-row" }, h("input", { type: "number", min: 0, class: "ref-num", value: w.fee, "aria-label": "Fee in cn", onchange: function (e) {
        w.fee = Math.round(number(e.target.value)); redraw();
      } }), "cn", per);
    }
    function share(w) {
      var c = sheetOf(w);
      return h("label", {}, "Shares of treasure ", h("input", { type: "number", min: 0, step: "any", class: "ref-num", value: c ? shareOf(c) : w.share, onchange: function (e) {
        w.share = number(e.target.value);
        if (c) { agreeShare(c, w.share); }
        redraw();
      } }));
    }
    function leave(w, label, ask) {
      return guarded(label, ask, function () {
        if (w.status === "found") { store.hirelings.splice(store.hirelings.indexOf(w), 1); }
        else {
          w.status = "gone";
          w.left = store.day;
          if (sheetOf(w)) { store.split.out[w.sheet] = true; }
          logged(handLine(w) + " left the party's service.");
        }
        delete store.drafts["recruit:" + w.id];
        redraw();
      });
    }
    function handLine(w) {
      var c = w.as === "recruit" && sheetOf(w);
      return (c && c.name || calledHand(w)) + " (" + (w.as === "recruit" ? "recruit, " + (c ? c.class : w.class) : w.job || "hireling") + ")";
    }

    // -- Found, and not yet hired
    function foundCard(w) {
      var as = h("select", { class: "ref-input", "aria-label": "Joins as", onchange: function (e) { w.as = e.target.value; redraw(); } },
        h("option", { value: "hireling" }, "Hireling, for a wage"), h("option", { value: "recruit" }, "Recruit, for a share"));
      as.value = w.as;
      var klass = h("select", { class: "ref-input", "aria-label": "Class", onchange: function (e) { w.class = e.target.value; save(); } },
        hiring.classes.map(function (k) { return h("option", { value: k }, k); }));
      klass.value = w.class;
      return h("div", { class: "ref-hand" },
        h("div", { class: "ref-row" }, typed(w, "name", "Name"), as),
        h("div", { class: "ref-row" }, w.as === "hireling" ? [job(w), fee(w)] : [klass, share(w)]),
        typed(w, "note", "Notes"),
        h("div", { class: "ref-row" },
          button("Hire", function () {
            w.status = "hired";
            w.day = store.day;
            logged("Hired " + handLine(w) + (w.as === "hireling" ? " at " + cn(w.fee) + " a " + w.per : " for " + w.share + (w.share === 1 ? " share" : " shares") + " of treasure") + ".");
            redraw();
          }, "ref-btn ref-primary"),
          leave(w, "Turn away", "Turn away?"),
          h("span", { class: "hint" }, w.from ? "Found in " + w.from + ", day " + w.day : "Added on day " + w.day)));
    }

    // -- Hirelings, paid in advance
    function pay(w, count) {
      if (w.per === "task") { w.paidTo = store.day; return; }
      w.paidTo = Math.max(store.day - 1, w.paidTo) + count * (w.per === "month" ? MONTH : 1);
    }
    function hirelingCard(w) {
      var count = h("input", { type: "number", min: 1, class: "ref-num", value: 1, "aria-label": "How many " + w.per + "s to pay", oninput: function () { label(); } });
      function many() { return w.per === "task" ? 1 : Math.max(1, Math.floor(number(count.value))); }
      var go = button("", function () {
        if (!spend(hirePayer, price(w) * many())) { return; }
        pay(w, many());
        redraw();
      }, "ref-btn" + (isPaid(w) ? "" : " ref-primary"));
      function label() { go.textContent = "Pay " + cn(price(w) * many()); }
      label();
      var state = isPaid(w) ? h("span", {}, w.per === "task" ? "Paid for the task" : "Paid through day " + w.paidTo)
        : h("span", { class: "ref-warn" }, w.paidTo > UNPAID ? "⚠ Pay ran out after day " + w.paidTo : "⚠ Not paid yet");
      return h("div", { class: "ref-hand" },
        h("div", { class: "ref-row" }, typed(w, "name", "Name"), job(w)),
        h("div", { class: "ref-row" }, fee(w),
          h("label", { class: "ref-check" }, h("input", { type: "checkbox", checked: w.danger, onchange: function (e) { w.danger = e.target.checked; redraw(); } }), " into danger, ×" + DANGER)),
        h("div", { class: "ref-row" }, state,
          w.per === "task" && isPaid(w) ? null : h("span", { class: "ref-row ref-pay" }, w.per === "task" ? null : h("label", {}, count, " " + w.per + "s"), go)),
        typed(w, "note", "Notes: their task, their mood, what they carry"),
        h("div", { class: "ref-row" }, leave(w, w.per === "task" ? "Task done" : "Let go", "Leaves the party?"), h("span", { class: "hint" }, "Hired on day " + w.day)));
    }
    var hands = those("hired", "hireling"), owed = hands.filter(function (w) { return !isPaid(w); });
    var bill = owed.reduce(function (n, w) { return n + price(w); }, 0);

    // -- Recruits, on sheets of their own
    function recruitCard(w) {
      var c = sheetOf(w);
      return h("div", { class: "ref-hand" },
        h("div", { class: "ref-row" }, c ? h("strong", {}, h("a", { href: ROOT + "party.html#c=" + c.id }, c.name || "Unnamed")) : typed(w, "name", "Name"),
          h("span", {}, c ? c.class + " · level " + c.level : w.class), share(w)),
        c ? null : h("p", {}, h("a", { class: "ref-btn ref-primary", href: ROOT + "party.html#new=" + encodeURIComponent(w.class) + "&for=" + w.id }, store.drafts["recruit:" + w.id] ? "Finish their sheet" : "Make their sheet")),
        typed(w, "note", "Notes: what was promised, what they want"),
        h("div", { class: "ref-row" }, leave(w, "Let go", "Leaves the party?"), h("span", { class: "hint" }, "Hired on day " + w.day)));
    }
    var recruits = those("hired", "recruit"), found = those("found"), gone = those("gone");

    app.replaceChildren(
      h("p", { class: "hint" }, "Hirelings are paid for a task and recruits adventure for a share. " + kept() + ", and in the ",
        h("a", { href: ROOT + "referee.html" }, "Campaign Log"), "'s backup."),
      h("datalist", { id: "ref-jobs" }, hiring.wages.map(function (w) { return h("option", { value: w.job }, w.wage + " a day"); })),
      h("section", { class: "doc-section" }, h("h2", {}, "In-game day"), dayRow(function () { drawHirelings(app); })),
      h("section", { class: "doc-section" },
        h("h2", {}, "Recruitment"),
        h("p", { class: "hint" }, "One die for each 100 cn, and each success finds one person. With no success, a 1 brings a bad reputation for the week."),
        seeking,
        found.map(foundCard),
        h("div", { class: "ref-row" }, button("Add someone without a roll", function () { add(""); redraw(); }))),
      h("section", { class: "doc-section" },
        h("h2", {}, "Hirelings"),
        hands.length ? h("div", { class: "ref-row ref-seek" }, paidBy(), owed.length > 1 ? button("Pay everyone due: " + cn(bill), function () {
          if (!spend(hirePayer, bill)) { return; }
          owed.forEach(function (w) { pay(w, 1); });
          redraw();
        }, "ref-btn ref-primary") : null) : h("p", { class: "hint" }, "Nobody is hired for a wage."),
        hands.map(hirelingCard)),
      h("section", { class: "doc-section" },
        h("h2", {}, "Recruits"),
        recruits.length ? h("p", { class: "hint" }, "The ", h("a", { href: ROOT + "party-treasure.html" }, "Treasure"), " page pays these shares when coin is shared by fixed shares.")
          : h("p", { class: "hint" }, "Nobody is recruited for a share."),
        recruits.map(recruitCard)),
      gone.length ? h("section", { class: "doc-section" },
        h("h2", {}, "Moved on"),
        h("ul", { class: "ref-plain" }, gone.slice().reverse().map(function (w) {
          return h("li", { class: "ref-row" }, h("span", {}, handLine(w), h("span", { class: "hint" }, " · left on day " + w.left + (w.note ? " · " + w.note : ""))),
            button("Take back", function () {
              w.status = "hired";
              w.day = store.day;
              if (sheetOf(w)) { delete store.split.out[w.sheet]; }
              logged("Took back " + handLine(w) + ".");
              redraw();
            }),
            guarded("✕", "Forget them?", function () { store.hirelings.splice(store.hirelings.indexOf(w), 1); redraw(); }));
        }))) : "");
  }

  // -------------------------------------------------------------------------
  // The party: a list of characters, and each one's sheet
  // -------------------------------------------------------------------------

  var classes = [], rules = {};
  var dataNode = document.getElementById("class-data");
  if (dataNode) { var given = JSON.parse(dataNode.textContent); classes = given.classes; rules = given.rules; }
  function classOf(c) { return classes.filter(function (k) { return k.class === c.class; })[0] || null; }

  // `still` leaves the page where it was scrolled.
  function drawParty(app, still) {
    var m = location.hash.match(/^#(new|c)=([^&]+)(?:&for=(.+))?$/);
    var recruit = m && m[3] && store.hirelings.filter(function (w) { return w.id === m[3] && !sheetOf(w); })[0];
    var k = m && m[1] === "new" && classOf({ class: decodeURIComponent(m[2]) });
    var c = m && m[1] === "c" && store.party.filter(function (x) { return x.id === m[2]; })[0];
    hideTip();
    document.querySelector("#content > h1").hidden = !!k;      // the creation screen has its class's title
    if (k) { drawCreator(app, k, recruit); } else if (c) { drawSheet(app, c); } else if (PLAYER) { drawSeats(app); } else { drawRoster(app); }
    if (!still) { window.scrollTo(0, 0); }
  }

  function drawRoster(app) {
    var file = h("input", { type: "file", accept: ".json,application/json", hidden: true, onchange: function () {
      readFile(file, function (data) {
        if (!data || data.kind !== "character" || !data.character) { notice("That file is not a character."); return; }
        var c = data.character;
        c.id = uid();
        store.party.push(c);
        save();
        drawRoster(app);
        notice("Added " + (c.name || "the character") + ".");
      });
    } });
    var list = store.party.length ? h("div", { class: "ref-roster" }, store.party.map(function (c) {
      var k = classOf(c);
      return h("a", { class: "ref-card", href: "#c=" + c.id },
        h("strong", {}, c.name || "Unnamed"),
        h("span", {}, [k ? k.class : c.class, "level " + c.level, c.title, isRecruit(c) && "recruit"].filter(Boolean).join(" · ")),
        h("span", { class: "hint" }, "Wounds " + c.wounds + " · Madness " + c.madness + " · Luck used " + c.luck + " of " + c.level));
    })) : h("p", { class: "hint" }, "No characters yet.");
    app.replaceChildren(drawCloud(), list, newCharacter(button("Add from a file…", function () { file.click(); }), file));
  }

  function newCharacter() {
    var pick = h("select", { class: "ref-input", "aria-label": "Class" },
      classes.map(function (k) { return h("option", { value: k.class }, k.class); }));
    var drafts = classes.filter(function (k) { return store.drafts[k.class]; });
    return h("section", { class: "doc-section" },
        h("h2", {}, "New character"),
        drafts.length ? h("p", {}, "Unfinished: ", drafts.map(function (k, i) {
          return [i ? ", " : "", h("a", { href: "#new=" + k.class }, (store.drafts[k.class].details.name || "a new character") + " (" + k.class + ")")];
        })) : null,
        h("div", { class: "ref-row" }, pick, button("Make", function () {
          location.hash = "#new=" + pick.value;
        }, "ref-btn ref-primary"), Array.prototype.slice.call(arguments)));
  }

  // A row of tick-boxes 1..n: pressing one sets the count to it, pressing the count clears it.
  // Boxes past `max` are drawn as beyond the limit.
  function pips(n, value, max, set, label) {
    var row = h("span", { class: "ref-pips", role: "group", "aria-label": label });
    for (var i = 1; i <= n; i++) {
      (function (i) {
        row.appendChild(h("button", {
          type: "button", class: "ref-pip" + (i <= value ? " on" : "") + (max && i > max ? " past" : ""),
          "aria-pressed": i <= value ? "true" : "false", "aria-label": label + " " + i,
          onclick: function () { set(i === value ? i - 1 : i); }
        }, i));
      })(i);
    }
    return row;
  }

  function field(label, input, words) {
    return h("label", { class: "ref-field" }, tip(h("span", {}, label), label, words), input);
  }

  function text(c, key, opts) {
    return h("input", Object.assign({ class: "ref-input", value: c[key] || "", oninput: function (e) { c[key] = e.target.value; save(); } }, opts || {}));
  }

  function datalist(id, options) {
    return h("datalist", { id: id }, options.map(function (o) { return h("option", { value: o }); }));
  }

  // -------------------------------------------------------------------------
  // Creating a character: the class playbook's choices, in its order. What is chosen is kept as
  // a draft until it is made into a sheet, one draft a class and one for each recruit.
  // -------------------------------------------------------------------------

  function drawCreator(app, k, recruit) {
    var draft = recruit ? "recruit:" + recruit.id : k.class;
    var d = store.drafts[draft] || { details: recruit ? { name: recruit.name } : {}, dice: k.dice, features: {}, own: {}, looks: {}, blanks: {}, background: "", gear: {} };
    var open = h("p", { class: "hint", role: "status" });

    function changed() {
      store.drafts[draft] = d;
      save();
      drawOpen();
    }

    function drawOpen() {
      var left = [];
      if (!d.details.name) { left.push("name"); }
      k.features.forEach(function (f) {
        if (f.pick && (d.features[f.name] || []).length < f.pick) { left.push(f.name.toLowerCase()); }
        if (f.write && !d.features[f.name]) { left.push(f.name.toLowerCase()); }
        if (f.own && !d.own.name) { left.push("your first feature"); }
      });
      k.looks.forEach(function (l) { if (!d.looks[l.name]) { left.push(l.name.toLowerCase()); } });
      if (!d.background) { left.push("background"); }
      k.gear.forEach(function (g) { if ((d.gear[g.name] || []).length < g.check) { left.push(g.name.toLowerCase()); } });
      open.textContent = left.length ? "Still open: " + left.join(", ") + "." : "Every choice is made.";
    }

    function detail(key, label, opts) {
      return field(label, h("input", Object.assign({ class: "ref-input", value: d.details[key] || "",
        oninput: function (e) { d.details[key] = e.target.value; changed(); } }, opts || {})));
    }

    // A list to tick: `max` of its options, each {name, text, title, tip}. A name ending in a blank is written into.
    function ticks(label, options, max, chosen, set) {
      var group = uid();
      var boxes = [];
      function limit() {
        if (max > 1) { boxes.forEach(function (b) { b.disabled = !b.checked && chosen.length >= max; }); }
      }
      var list = h("div", { class: "ref-ticks", role: max > 1 ? "group" : "radiogroup", "aria-label": label }, options.map(function (o) {
        var blank = / ?___$/.test(o.name);
        var box = h("input", { type: max > 1 ? "checkbox" : "radio", name: group, checked: chosen.indexOf(o.name) >= 0, onchange: function () {
          if (max === 1) { chosen = [o.name]; }
          else if (box.checked) { chosen = chosen.concat(o.name); }
          else { chosen = chosen.filter(function (n) { return n !== o.name; }); }
          limit();
          set(chosen);
          changed();
        } });
        boxes.push(box);
        return tip(h("label", { class: "ref-tick" }, box, h("span", {}, o.text ? h("b", {}, o.name) : o.name.replace(/ ?___$/, ""), o.text ? ": " + o.text : null,
          blank ? h("input", { class: "ref-blank", value: d.blanks[label] || "", "aria-label": o.name.replace(/ ?___$/, ""), oninput: function (e) {
            d.blanks[label] = e.target.value;
            if (!box.checked) { box.click(); } else { changed(); }
          } }) : null)), o.title || o.name, o.tip);
      }));
      limit();
      return list;
    }

    // -- Action Dice: one of each size, or as the class lets them be swapped
    var diceNames = { combat: "Combat", skill: "Skill", magic: "Magic" };
    var orders = [["d6", "d6", "d6"], ["d8", "d6", "d4"], ["d8", "d4", "d6"], ["d6", "d8", "d4"], ["d4", "d8", "d6"], ["d6", "d4", "d8"], ["d4", "d6", "d8"]];
    function die(p) { return term(p[1] + " " + d.dice[p[0]], rules.tips[p[1]], p[1]); }
    var diceLine = h("p", { class: "ref-inline" });
    function drawDice() { diceLine.replaceChildren.apply(diceLine, POOLS.map(die)); }
    drawDice();
    var swap = k.swap ? h("select", { class: "ref-input ref-swap", "aria-label": "Swap Action Dice", onchange: function (e) {
      var o = orders[e.target.value];
      d.dice = { combat: o[0], skill: o[1], magic: o[2] };
      drawDice(); changed();
    } }, orders.map(function (o, i) {
      return h("option", { value: i, selected: POOLS.every(function (p, n) { return d.dice[p[0]] === o[n]; }) },
        POOLS.map(function (p, n) { return p[1] + " " + o[n]; }).join(", "));
    })) : null;

    // -- Features, with what each asks its player to settle
    var features = k.features.map(function (f) {
      var ask = null;
      if (f.pick) {
        ask = ticks(f.name, f.from.map(function (o) {
          return { name: o, tip: rules.cantrips[o] || rules.cantrips[o.replace(/s$/, "")] };
        }), f.pick, d.features[f.name] || [], function (v) { d.features[f.name] = v; });
        ask.classList.add("ref-many");
      } else if (f.write) {
        var id = "ref-" + f.write.replace(/\W/g, "-");
        var offered = f.write === "creature type" ? Object.keys(rules.creatures) : f.write === "weapon" ? weaponsOf(k) : [];
        ask = [h("input", { class: "ref-input", value: d.features[f.name] || "", list: offered.length ? id : null,
          placeholder: "Which " + f.write + "?", "aria-label": f.name + ": " + f.write,
          oninput: function (e) { d.features[f.name] = e.target.value; changed(); } }), datalist(id, offered)];
      } else if (f.own) {
        ask = [h("input", { class: "ref-input", value: d.own.name || "", placeholder: "Name your first feature", "aria-label": "Your first feature",
          oninput: function (e) { d.own.name = e.target.value; changed(); } }),
          h("textarea", { class: "ref-text ref-small", rows: 2, value: d.own.text || "", placeholder: "What it does", "aria-label": "What your first feature does",
            oninput: function (e) { d.own.text = e.target.value; changed(); } })];
      }
      return h("div", { class: "ref-feature" },
        h("div", {}, h("b", {}, term(f.name, f.text)), " ", h("em", {}, term(f.kind, kindTip(f.kind)))), ask);
    });

    // -- The sheet of choices
    function part(title, words) {
      return h("section", { class: "ref-choice" }, h("h3", {}, term(title, words)), Array.prototype.slice.call(arguments, 2));
    }
    var looks = part("Physical Characteristics", null, k.looks.map(function (l) {
      return [h("h4", {}, l.name), ticks(l.name, l.options.map(function (o) { return { name: o }; }), 1,
        d.looks[l.name] ? [d.looks[l.name]] : [], function (v) { d.looks[l.name] = v[0]; })];
    }));
    var languages = part("Languages", null, k.languages.map(function (l) {
      return / ?___$/.test(l) ? detail("language", l.replace(/: ?___$/, "")) : h("p", {}, "✓ " + l);
    }));
    var backgrounds = part("Background", rules.tips.Background, h("p", {}, k.backgroundPrompt),
      ticks("Background", k.backgrounds.map(function (b) {
        return { name: b.name, text: b.text, title: "Start with", tip: b.trinket };
      }), 1, d.background ? [d.background] : [], function (v) { d.background = v[0]; }));

    hideTip();
    drawOpen();
    app.replaceChildren(
      h("p", { class: "breadcrumb" }, h("a", { href: "#" }, PLAYER ? "Characters" : "Party"), " / New " + k.class),
      h("div", { class: "ref-booklet" },
        h("h1", {}, k.title),
        h("p", {}, h("em", {}, k.tagline)),
        h("p", { class: "ref-inline" }, term("About " + k.title.replace(/^The/, "the"), k.intro.join("\n\n")),
          k.page && !PLAYER ? h("a", { href: ROOT + k.page }, "Playbook") : null),
        h("h2", {}, "Creating Your Character"),
        h("div", { class: "ref-two" },
          part("Starting Action Dice", rules.tips["Action Dice"], h("p", { class: "hint" }, "One of each"), diceLine, swap),
          part("Starting Status", null, h("p", { class: "ref-inline" },
            ["Wounds", "Madness", "Luck"].map(function (s) { return term(s + (s === "Luck" ? " used" : "") + " 0 of 1", rules.tips[s], s); }),
            term("Level 1", rules.tips.Level, "Level"), h("span", {}, "XP 0")))),
        part("Character Details", null, h("div", { class: "ref-two" },
          ["name", "title", "ancestry", "trait"].map(function (key) {
            return detail(key, key, { placeholder: rules.details[key] });
          }))),
        part("Class Features", rules.tips.Features, h("div", { class: "ref-two" }, features),
          k.rolled.length ? h("p", { class: "ref-inline ref-later" }, h("em", {}, "Rolled for at each level gained:"),
            k.rolled.map(function (f) { return term(f.name, f.text); })) : null),
        h("div", { class: "ref-two" }, h("div", {}, languages, looks), backgrounds),
        part("Starting Equipment", rules.tips.Equipment, h("p", { class: "ref-inline" }, h("em", {}, "Everyone starts with:"),
          rules.start.items.map(function (s) { return term(s.name, s.note); }), h("span", {}, rules.start.coins + " silver pieces"))),
        h("div", { class: "ref-two" }, k.gear.map(function (g) {
          return part(g.name + " (check " + ["one", "two", "three"][g.check - 1] + ")", null,
            ticks(g.name, g.options.map(function (o) {
              return { name: o.name, tip: o.marks.map(function (m) { return rules.tips[m]; }).join("\n") };
            }), g.check, d.gear[g.name] || [], function (v) { d.gear[g.name] = v; }));
        })),
        h("div", { class: "ref-row ref-done" },
          button("Create character", function () {
            var c = createCharacter(k, d);
            delete store.drafts[draft];
            store.party.push(c);
            if (recruit) { recruit.sheet = c.id; agreeShare(c, recruit.share); }
            save();
            history.replaceState(null, "", "#c=" + c.id);
            drawParty(app);
          }, "ref-btn ref-primary"),
          guarded("Start over", "Clear every choice?", function () {
            delete store.drafts[draft]; save(); drawCreator(app, k, recruit);
          }), open)));
  }

  function weaponsOf(k) {
    return [].concat.apply([], k.gear.map(function (g) {
      return [].concat.apply([], g.options.map(function (o) { return o.weapons; }));
    })).filter(function (w, i, all) { return all.indexOf(w) === i; });
  }

  // The sheet a draft makes: every choice in its place, and every item in the equipment.
  function createCharacter(k, d) {
    var details = d.details;
    function said(l) {      // a look as chosen, its blank filled
      return (d.looks[l.name] || "").replace(/ ?___$/, function () { return d.blanks[l.name] ? " " + d.blanks[l.name].trim() : ""; });
    }
    var background = k.backgrounds.filter(function (b) { return b.name === d.background; })[0];
    var options = [].concat.apply([], k.gear.map(function (g) {
      return g.options.filter(function (o) { return (d.gear[g.name] || []).indexOf(o.name) >= 0; });
    }));
    var c = {
      id: uid(), class: k.class, name: details.name || "", title: details.title || "", ancestry: details.ancestry || "",
      trait: details.trait || "",
      languages: k.languages.map(function (l) { return /___$/.test(l) ? (details.language || "").trim() : l.replace(/ \(.*/, ""); }).filter(Boolean).join(", "),
      build: said(k.looks[0]), mark: said(k.looks[1]),
      background: background ? background.name + ": " + background.text : "", trinket: background ? background.trinket : "",
      level: 1, xp: 0, dice: {}, weapons: [], armor: "", armorType: { L: false, H: false, S: false },
      wounds: 0, madness: 0, luck: 0,
      features: k.features.map(function (f) {
        var chose = d.features[f.name];
        var first = f.pick && chose && chose.length ? "Chosen: " + chose.join(", ") + "\n"
          : f.write && chose ? f.write[0].toUpperCase() + f.write.slice(1) + ": " + chose + "\n" : "";
        return { name: f.name + (f.kind ? " (" + f.kind + ")" : ""), text: first + f.text };
      }),
      conditions: [], worn: [], carried: [], free: [], coins: rules.start.coins, notes: []
    };
    if (d.own.name || d.own.text) { c.features.push({ name: d.own.name || "", text: d.own.text || "" }); }
    POOLS.forEach(function (p) { c.dice[p[0]] = { size: d.dice[p[0]], pool: 1, ready: 1 }; });

    options.forEach(function (o) {
      c.weapons = c.weapons.concat(o.weapons);
      c.armor = [c.armor, o.armor].filter(Boolean).join(", ");
      o.marks.forEach(function (m) { c.armorType[m] = true; });
    });
    while (c.weapons.length < 3) { c.weapons.push(""); }

    // Armor is worn, then arms while the worn limit holds them; the rest is carried.
    var room = WORN;
    var armored = options.filter(function (o) { return o.armor; });
    var packed = armored.concat(options.filter(function (o) { return !o.armor; })).concat([{ items: k.given }, background || { items: [] }], rules.start.items);
    packed.forEach(function (from) {
      from.items.forEach(function (it) {
        var line = { qty: String(it.qty), item: it.item, wt: it.wt ? String(it.wt) : "" };
        if (!it.wt) { c.free.push(line); }
        else if (it.wear && it.wt <= room) { room -= it.wt; c.worn.push(line); }
        else { c.carried.push(line); }
      });
    });
    return c;
  }

  // The wt a character carries: their carried items, and 1 for every 100 coins.
  function weightOf(list) { return list.reduce(function (n, it) { return n + (parseFloat(it.wt) || 0); }, 0); }
  function carriedBy(c, wt, coins) { return tidy(weightOf(c.carried) + (wt || 0) + Math.floor(((c.coins || 0) + (coins || 0)) / 100)); }
  function tidy(n) { return Math.round(n * 100) / 100; }

  function drawSheet(app, c) {
    hideTip();
    var k = classOf(c) || { class: c.class, title: c.class, features: [], rolled: [], backgrounds: [], gear: [] };
    function redraw() { save(); drawSheet(app, c); }
    var nextXp = rules.xp[c.level];         // the XP the next level asks
    var canLevel = c.level < 9 && nextXp !== undefined && c.xp >= nextXp;
    var gearOptions = [].concat.apply([], k.gear.map(function (g) {
      return [].concat.apply([], g.options.map(function (o) { return o.items.map(function (it) { return it.item; }); }));
    }));

    // -- Record
    var record = h("section", { class: "ref-sheet-part" },
      h("h2", {}, "Character Record"),
      h("div", { class: "ref-grid" },
        field("Name", text(c, "name")),
        field("Title", text(c, "title")),
        field("Ancestry", text(c, "ancestry"), rules.tips.Ancestry),
        field("Trait", text(c, "trait"), rules.details.trait),
        field("Languages", text(c, "languages")),
        field("Background", text(c, "background", { list: "ref-backgrounds" }), rules.tips.Background),
        field("Trinket", text(c, "trinket")),
        field("Build", text(c, "build")),
        field("Distinguishing feature", text(c, "mark"))),
      datalist("ref-backgrounds", k.backgrounds.map(function (b) { return b.name + ": " + b.text; })),
      h("div", { class: "ref-line" }, h("span", { class: "ref-label" }, term("Level", rules.tips.Level)),
        pips(9, c.level, 0, function (v) { c.level = Math.max(1, v); redraw(); }, "Level")),
      h("div", { class: "ref-line" }, h("span", { class: "ref-label" }, "XP"),
        h("input", { type: "number", min: 0, class: "ref-num ref-wide", value: c.xp, "aria-label": "XP", onchange: function (e) {
          c.xp = Math.max(0, parseInt(e.target.value, 10) || 0); redraw();
        } }),
        h("span", { class: "hint" }, nextXp !== undefined && c.level < 9 ? " / " + nextXp.toLocaleString() + " for level " + (c.level + 1) : ""),
        canLevel ? button("Advance to level " + (c.level + 1), function () { advance(c, k); redraw(); }, "ref-btn ref-primary") : null));

    // -- Action dice: the pool's size, how many are ready, and the die
    var pool = POOLS.reduce(function (n, p) { return n + c.dice[p[0]].pool; }, 0);
    var dice = h("section", { class: "ref-sheet-part" },
      h("h2", {}, term("Action Dice", rules.tips["Action Dice"])),
      POOLS.map(function (p) {
        var d = c.dice[p[0]];
        return h("div", { class: "ref-line" },
          h("span", { class: "ref-label" }, term(p[1], rules.tips[p[1]])),
          pips(6, d.ready, d.pool, function (v) { d.ready = Math.min(v, d.pool); redraw(); }, p[1] + " dice ready"),
          h("span", { class: "hint" }, d.ready + " of " + d.pool + " ready "),
          button("+ die", function () { if (d.pool < 6) { d.pool++; d.ready++; redraw(); } }),
          button("− die", function () { if (d.pool > 1) { d.pool--; d.ready = Math.min(d.ready, d.pool); redraw(); } }),
          h("select", { class: "ref-input ref-die", "aria-label": p[1] + " die", onchange: function (e) { d.size = e.target.value; save(); } },
            DICE.map(function (s) { return h("option", { value: s, selected: s === d.size }, s); })));
      }),
      h("div", { class: "ref-row" },
        button("Rest: ready every die", function () { POOLS.forEach(function (p) { c.dice[p[0]].ready = c.dice[p[0]].pool; }); redraw(); }),
        c.level + 2 > pool ? h("span", { class: "ref-warn" }, "Add " + (c.level + 2 - pool) + " Action Die of your choice for your level.") : null));

    // -- Armament
    var armament = h("section", { class: "ref-sheet-part" },
      h("h2", {}, "Armament"),
      datalist("ref-gear", gearOptions),
      h("div", { class: "ref-grid" },
        c.weapons.map(function (w, i) {
          return field("Weapon", h("input", { class: "ref-input", list: "ref-gear", value: w, "aria-label": "Weapon " + (i + 1),
            oninput: function (e) { c.weapons[i] = e.target.value; save(); } }));
        }),
        field("Armor", text(c, "armor", { list: "ref-gear" }))),
      h("div", { class: "ref-line" }, h("span", { class: "ref-label" }, "Armor type"),
        [["L", "Light 4+"], ["H", "Heavy 6+"], ["S", "Shield"]].map(function (t) {
          return tip(h("label", { class: "ref-check" }, h("input", { type: "checkbox", checked: c.armorType[t[0]], onchange: function (e) {
            c.armorType[t[0]] = e.target.checked; save();
          } }), " " + t[1]), t[1], rules.tips[t[0]]);
        })));

    // -- Status: each measured against the level
    var status = h("section", { class: "ref-sheet-part" },
      h("h2", {}, "Status"),
      [["wounds", "Wounds"], ["madness", "Madness"], ["luck", "Luck used"]].map(function (s) {
        return h("div", { class: "ref-line" },
          h("span", { class: "ref-label" }, term(s[1], rules.tips[s[1].split(" ")[0]])),
          pips(9, c[s[0]], c.level, function (v) { c[s[0]] = v; redraw(); }, s[1]),
          h("span", { class: c[s[0]] > c.level ? "ref-warn" : "hint" }, c[s[0]] + " of " + c.level + " maximum"));
      }));

    // -- Features and conditions
    var taken = c.features.map(function (f) { return f.name; });
    var left = k.rolled.filter(function (f) { return !taken.some(function (t) { return t.indexOf(f.name) === 0; }); });
    var features = h("section", { class: "ref-sheet-part ref-two" },
      h("div", {},
        h("h2", {}, "Features"),
        h("ol", { class: "ref-features" }, c.features.map(function (f, i) {
          return h("li", {},
            h("div", { class: "ref-row" },
              h("input", { class: "ref-input", value: f.name, "aria-label": "Feature " + (i + 1), oninput: function (e) { f.name = e.target.value; save(); } }),
              guarded("✕", "Remove?", function () { c.features.splice(i, 1); redraw(); })),
            h("textarea", { class: "ref-text ref-small", rows: Math.max(2, Math.ceil(f.text.length / 70)), value: f.text, placeholder: "What it does",
              oninput: function (e) { f.text = e.target.value; save(); } }));
        })),
        h("div", { class: "ref-row" },
          button("Add a feature", function () { c.features.push({ name: "", text: "" }); redraw(); }),
          left.length ? button("Roll a class feature", function () {
            var f = left[Math.floor(Math.random() * left.length)];
            c.features.push({ name: f.name + " (" + f.kind + ")", text: f.text });
            redraw();
            notice("Rolled " + f.name + ".");
          }) : null)),
      h("div", {},
        h("h2", {}, "Conditions"),
        h("ul", { class: "ref-plain" }, c.conditions.map(function (t, i) {
          return h("li", { class: "ref-row" },
            h("input", { class: "ref-input", value: t, placeholder: "Name, effect and how long", "aria-label": "Condition " + (i + 1),
              oninput: function (e) { c.conditions[i] = e.target.value; save(); } }),
            button("✕", function () { c.conditions.splice(i, 1); redraw(); }));
        })),
        button("Add a condition", function () { c.conditions.push(""); redraw(); })));

    // -- Equipment: what is worn (5 wt) and carried (10 wt, coins at 1 wt a hundred), and what weighs nothing
    var totals = h("p", { class: "ref-totals" });
    function weigh() {
      var worn = weightOf(c.worn), carried = carriedBy(c);
      var over = worn > WORN || carried > CARRIED;
      totals.replaceChildren("Worn " + worn + " / " + WORN + " wt · Carried " + carried + " / " + CARRIED + " wt",
        over ? h("span", { class: "ref-warn" }, " · Encumbered") : "");
    }
    function items(list, label, hasWt) {
      return h("div", { class: "ref-items" },
        h("h3", {}, label),
        h("table", { class: "ref-table" },
          list.length ? h("tr", {}, h("th", {}, "Qty"), h("th", {}, "Item"), hasWt ? h("th", {}, "wt") : null, h("th", {})) : null,
          list.map(function (it, i) {
            return h("tr", {},
              h("td", {}, h("input", { class: "ref-input ref-qty", value: it.qty, "aria-label": "Quantity", oninput: function (e) { it.qty = e.target.value; save(); } })),
              h("td", {}, h("input", { class: "ref-input", list: "ref-gear", value: it.item, "aria-label": label + " item", oninput: function (e) { it.item = e.target.value; save(); } })),
              hasWt ? h("td", {}, h("input", { class: "ref-input ref-qty", type: "number", min: 0, step: "any", value: it.wt, "aria-label": "Weight",
                oninput: function (e) { it.wt = e.target.value; save(); weigh(); } })) : null,
              h("td", {}, button("✕", function () { list.splice(i, 1); redraw(); })));
          })),
        button("Add", function () { list.push({ qty: "1", item: "", wt: hasWt ? "1" : "" }); redraw(); }));
    }
    var equipment = h("section", { class: "ref-sheet-part" },
      h("h2", {}, term("Equipment", rules.tips.Equipment)),
      h("div", { class: "ref-two" }, items(c.worn, "Worn", true), items(c.carried, "Carried", true)),
      items(c.free, "Non-encumbering", false),
      h("div", { class: "ref-line" }, h("span", { class: "ref-label" }, "Coins"),
        h("input", { type: "number", min: 0, class: "ref-num ref-wide", value: c.coins, "aria-label": "Coins", oninput: function (e) {
          c.coins = Math.max(0, parseInt(e.target.value, 10) || 0); save(); weigh();
        } }),
        h("span", { class: "hint" }, "cn · 1 wt per 100 carried")),
      totals);
    weigh();

    // -- Notes
    var notes = h("section", { class: "ref-sheet-part" },
      h("h2", {}, "Notes"),
      h("table", { class: "ref-table" },
        c.notes.length ? h("tr", {}, h("th", {}, "Ref"), h("th", {}, "Notes"), h("th", {})) : null,
        c.notes.map(function (n, i) {
          return h("tr", {},
            h("td", {}, h("input", { class: "ref-input ref-ref", value: n.ref, "aria-label": "Ref", oninput: function (e) { n.ref = e.target.value; save(); } })),
            h("td", {}, h("input", { class: "ref-input", value: n.text, "aria-label": "Note", oninput: function (e) { n.text = e.target.value; save(); } })),
            h("td", {}, button("✕", function () { c.notes.splice(i, 1); redraw(); })));
        })),
      button("Add a note", function () { c.notes.push({ ref: "", text: "" }); redraw(); }));

    app.replaceChildren(
      h("p", { class: "breadcrumb" }, h("a", { href: "#" }, PLAYER ? "Characters" : "Party"), " / " + (c.name || "Unnamed")),
      h("div", { class: "ref-sheet-head" },
        h("div", {}, h("strong", {}, k.title), k.page && !PLAYER ? [" · ", h("a", { href: ROOT + k.page }, "Playbook")] : null),
        h("div", { class: "ref-row" },
          k.pdf ? h("a", { class: "ref-btn", href: ROOT + k.pdf, download: true }, "⬇ Playbook (PDF)") : null,
          button("Export character", function () {
            download((c.name || c.class).replace(/[^\w-]+/g, "-") + ".json", { kind: "character", character: c });
          }),
          PLAYER ? null : guarded("Delete", "Delete " + (c.name || "this character") + "?", function () {
            store.party.splice(store.party.indexOf(c), 1);
            save();
            location.hash = "";
          }))),
      record, dice, armament, status, features, equipment, notes);
  }

  // Advancing a level: the status maximums rise to it, Luck Used resets, and a class feature is rolled.
  function advance(c, k) {
    c.level += 1;
    c.luck = 0;
    var taken = c.features.map(function (f) { return f.name; });
    var left = k.rolled.filter(function (f) { return !taken.some(function (t) { return t.indexOf(f.name) === 0; }); });
    if (left.length) {
      var f = left[Math.floor(Math.random() * left.length)];
      c.features.push({ name: f.name + " (" + f.kind + ")", text: f.text });
      notice("Level " + c.level + ": rolled " + f.name + ". Add one Action Die of your choice.");
    } else {
      notice("Level " + c.level + ": add one Action Die of your choice.");
    }
  }

  // -------------------------------------------------------------------------
  // The cloud: the campaign kept in a room of OSR VTT's, where each player opens their own sheet and the
  // table shows the same characters and clock. osr-cloud.mjs, built there, does the talking and is
  // fetched only here. `link` is { room, name, base, time, records }: the last three hold the campaign
  // as the room last had it, so that what changed here since is known, and is sent even after the page
  // was closed too soon. Unfinished characters stay in this browser.
  // -------------------------------------------------------------------------

  var CLOUD_KEY = KEY + ":cloud", link = null;
  try { link = JSON.parse(localStorage.getItem(CLOUD_KEY) || "null"); } catch (e) { /* kept in this browser */ }
  var cloud = null, live = null, seats = [], sendTimer = 0, cloudLoad = null;
  var heard = null, typedAt = 0;                  // what arrived while a field was being typed in
  var statusLine = h("p", { class: "hint ref-cloud-status", role: "status", hidden: true });

  function clone(v) { return JSON.parse(JSON.stringify(v)); }
  function keepLink() {
    try { if (link) { localStorage.setItem(CLOUD_KEY, JSON.stringify(link)); } else { localStorage.removeItem(CLOUD_KEY); } } catch (e) { /* storage is off */ }
  }
  function loadCloud() {
    cloudLoad = cloudLoad || import(new URL(ROOT + "assets/osr-cloud.mjs", location.href).href).then(function (m) { return (cloud = m); });
    cloudLoad.catch(function () { cloudLoad = null; });
    return cloudLoad;
  }
  function say(words, warn) {
    statusLine.hidden = !words;
    statusLine.classList.toggle("ref-warn", !!warn);
    statusLine.textContent = words || "";
  }
  function whatWentWrong(e) { return e instanceof Error && !("code" in e) ? e.message : "The cloud could not be reached. Check the connection and try again."; }

  // Makes one value say what another does, keeping the objects that are still there: what is drawn holds on to them.
  function become(a, b) {
    if (Array.isArray(a)) { a.length = b.length; } else { Object.keys(a).forEach(function (k) { if (!(k in b)) { delete a[k]; } }); }
    Object.keys(b).forEach(function (k) {
      if (a[k] && b[k] && typeof a[k] === "object" && typeof b[k] === "object" && Array.isArray(a[k]) === Array.isArray(b[k])) { become(a[k], b[k]); } else { a[k] = b[k]; }
    });
  }

  // The referee's records as the cloud keeps them: a list is held by its entries' ids, so that two
  // devices can add to it at once.
  var LISTS = ["log", "treasure", "hirelings"], MAPS = ["marks", "repute", "split"];
  function byId(list) { var out = {}; list.forEach(function (x) { x.id = x.id || uid(); out[x.id] = x; }); return out; }
  function listOf(map) { return Object.keys(map).sort().map(function (id) { return map[id]; }).filter(function (x) { return x.id; }); }
  function records() {
    var out = { notes: {} };
    Object.keys(store.notes).forEach(function (code) { if (store.notes[code].length) { out.notes[code] = byId(store.notes[code]); } });
    LISTS.forEach(function (k) { out[k] = byId(store[k]); });
    MAPS.forEach(function (k) { out[k] = store[k]; });
    return clone(out);
  }
  function filled(r) {
    var out = { notes: {} };
    LISTS.concat(MAPS, "notes").forEach(function (k) { out[k] = (r || {})[k] || {}; });
    return out;
  }
  function putRecords(r) {
    var now = Object.assign({}, store, { notes: {} });
    Object.keys(r.notes).forEach(function (code) { var list = listOf(r.notes[code]); if (list.length) { now.notes[code] = list; } });
    LISTS.forEach(function (k) { now[k] = listOf(r[k]); });
    MAPS.forEach(function (k) { now[k] = r[k]; });
    now.split = Object.assign(blank().split, now.split);
    become(store, clone(now));
  }
  function time(was) { return clone(cloud.sharedTime(store, SETTING, was)); }
  function putTime(t) { var now = clone(cloud.bookTime(t, SETTING)); store.day = now.day; store.time = now.time; }
  function begun() { return store.day > 1 || !!store.time; }

  // What changed here and has not been sent.
  function unsent() {
    var now = {}, out = { characters: [] };
    store.party.forEach(function (c) {
      now[c.id] = true;
      if (!link.base[c.id]) { out.characters.push({ now: clone(c) }); }
      else if (cloud.patchOf(link.base[c.id], c).length) { out.characters.push({ was: link.base[c.id], now: clone(c) }); }
    });
    Object.keys(link.base).forEach(function (id) { if (!now[id]) { out.characters.push({ was: link.base[id] }); } });
    if (!PLAYER) {
      out.records = cloud.patchOf(filled(link.records), records());
      if (cloud.patchOf(link.time || {}, time(link.time)).length) { out.time = time(link.time); }
    }
    out.any = out.characters.length > 0 || (out.records || []).length > 0 || !!out.time;
    return out;
  }
  function sendSoon() {
    if (!live) { return; }
    clearTimeout(sendTimer);
    sendTimer = setTimeout(sendNow, 300);
  }
  function sendNow() {
    clearTimeout(sendTimer);
    if (!live) { return Promise.resolve(); }
    var changes = unsent();
    if (!changes.any) { return Promise.resolve(); }
    var sent = live.send(changes);
    // Kept in the browser only once the room has it all: see hear().
    changes.characters.forEach(function (x) { if (x.now) { link.base[x.now.id] = x.now; } else { delete link.base[x.was.id]; } });
    if (!PLAYER) { link.records = records(); link.time = changes.time || link.time; }
    return sent;
  }

  // The campaign as the room has it now, with what was changed here since laid over it.
  function hear(all, settled) {
    var there = {}, changed = !link.table !== !all.table;
    seats = all.seats;
    link.table = !!all.table;
    seats.forEach(function (s) { if (!PLAYER || s.owner === live.uid) { there[s.id] = s.character; } });
    Object.keys(there).forEach(function (id) {
      var c = store.party.filter(function (x) { return x.id === id; })[0], base = link.base[id];
      if (!c && base) { return; }                 // deleted here, and still to be sent
      var now = c && base ? cloud.withPatch(there[id], cloud.patchOf(base, c)) : clone(there[id]);
      if (!c) { store.party.push(now); changed = true; }
      else if (cloud.patchOf(c, now).length) { become(c, now); changed = true; }
      link.base[id] = there[id];
    });
    store.party.slice().forEach(function (c) {
      if (there[c.id] || !link.base[c.id]) { return; }
      store.party.splice(store.party.indexOf(c), 1);
      delete link.base[c.id];
      changed = true;
    });
    if (PLAYER && all.day && all.day !== store.day) { store.day = all.day; changed = true; }
    if (!PLAYER) {
      var mine = records(), theirs = filled(all.records), merged = cloud.withPatch(theirs, cloud.patchOf(filled(link.records), mine));
      if (cloud.patchOf(mine, merged).length) { putRecords(merged); changed = true; }
      link.records = theirs;
      if (all.time) {
        var was = time(link.time || all.time);
        // A campaign from before its clock was in the cloud: time only goes forward, so the later clock is right.
        var at = link.time ? cloud.withPatch(all.time, cloud.patchOf(link.time, was)) : begun() && was.clock > all.time.clock ? was : all.time;
        if (cloud.patchOf(was, at).length) { putTime(at); changed = true; }
        link.time = all.time;
      }
    }
    keep();
    if (settled && !unsent().any) { keepLink(); }
    sendSoon();
    return changed;
  }
  // A field being typed in is not drawn over: what arrives waits until it is left, or left alone for a while.
  function typing() {
    // What is typed in a field marked data-hold is kept nowhere until a button is pressed, so it is waited for longer.
    var held = Array.prototype.some.call(document.querySelectorAll("#content [data-hold]"), function (f) { return f.value; });
    if (held && Date.now() - typedAt < 120000) { return true; }
    var at = document.activeElement;
    return !!at && !!at.closest("#content") && at.matches("textarea, select, input:not([type=checkbox], [type=radio])") && Date.now() - typedAt < 6000;
  }
  ["input", "focusin"].forEach(function (kind) { document.addEventListener(kind, function () { typedAt = Date.now(); }); });
  document.addEventListener("focusout", function () { setTimeout(function () { take(); redrawWaiting(); }, 300); });      // after the press that left the field
  function take() {
    if (!heard || !live) { return; }
    if (typing()) { setTimeout(take, 1000); return; }
    var got = heard, before = JSON.stringify(seats.map(function (s) { return [s.id, s.owner, s.player]; }));
    heard = null;
    var changed = hear(got[0], got[1]);
    if (changed || before !== JSON.stringify(seats.map(function (s) { return [s.id, s.owner, s.player]; }))) { drawShared(); }
  }
  function drawShared() {
    drawHeader();
    document.dispatchEvent(new CustomEvent("records-changed"));
    if (view === "party" || view === "player") {
      if (/^#new=/.test(location.hash)) { return; }
      drawParty(app, true);
    } else { redrawAll(); }
  }
  // The same for what another tab or the table wrote in this browser: the store has it at once, the page a little later.
  var waiting = false;
  function redrawSoon() { waiting = true; redrawWaiting(); }
  function redrawWaiting() {
    if (!waiting) { return; }
    if (typing()) { setTimeout(redrawWaiting, 1000); return; }
    waiting = false;
    drawShared();
  }

  // Opens the room this browser's campaign is kept in.
  function connect(as) {
    return loadCloud().then(function () {
      return cloud.Party.open(link.room, as, {
        changed: function (all, settled) { var none = !heard; heard = [all, settled]; if (live && none) { take(); } },
        status: function (now, why) { say(now === "saving" ? "Saving…" : now === "saved" ? "Saved in the cloud" : why, now === "failed"); },
        closed: gone
      });
    }).then(function (party) {
      live = party;
      link.name = party.info.name;
      say("Saved in the cloud");
      take();
      return party;
    });
  }
  function gone() {
    live = null; link = null; seats = []; keepLink();
    drawShared();
    say(PLAYER ? "The referee has deleted this room." : "That campaign was deleted from the cloud, so it is kept in this browser only.", true);
  }
  function disconnect() {
    return sendNow().then(function () { live.leave(); live = null; link = null; seats = []; keepLink(); say(""); drawHeader(); });
  }

  function pageLink(page) { return new URL(ROOT + page, location.href).href.replace(/#.*$/, ""); }
  // Everybody plays with two tabs, and the button at the top of one goes to the other where it is open. osr-vtt names its tabs the
  // same way in src/lib/tabs.ts.
  function atTable() { return !!(link && link.table); }
  function tableUrl() { return "/osr-vtt/?" + (link ? "room=" + encodeURIComponent(link.room) : "book=" + SETTING + "&name=" + encodeURIComponent(brand()) + "&maps=" + encodeURIComponent(mapList())); }
  function openTable(e) {
    if (e) { e.preventDefault(); }
    var tab = window.open("", "table-" + SETTING), stays = false;
    try { stays = !!tab.location.host && (link ? new URLSearchParams(tab.location.search).get("room") === link.room : !/room=/.test(tab.location.search)); } catch (x) { /* it has gone to another site */ }
    if (!tab) { location.href = tableUrl(); return; }
    if (!stays) { tab.location.href = tableUrl(); }
    tab.focus();
  }
  function tableLink() { return h("a", { class: "ref-btn", href: tableUrl(), onclick: openTable }, "Open the table"); }
  // The header: the way to the table, and with players there the day in place of dice and time, which go on at the table.
  function drawHeader() {
    var to = document.querySelector(".table-button"), dayOut = document.querySelector(".site-day"), pill = document.querySelector(".dice-pill");
    if (!to || !dayOut) { return; }
    var there = atTable(), offered = /^https?:$/.test(location.protocol) && (PLAYER ? there : !link || there);
    to.hidden = !offered;
    if (offered) { to.href = tableUrl(); to.onclick = openTable; }
    if (pill && pill.hidden !== there) { pill.hidden = there; document.dispatchEvent(new Event("records-changed")); }
    dayOut.hidden = !there;
    dayOut.textContent = "Day " + store.day;
    if (window.fitPill) { window.fitPill(); }
  }
  function brand() { return document.querySelector(".brand").textContent.trim(); }

  // A part to unfold, which stays unfolded when the page is drawn again.
  var unfolded = {};
  function folded(title) {
    return h("details", { open: unfolded[title], ontoggle: function (e) { unfolded[title] = e.target.open; } }, h("summary", {}, title), Array.prototype.slice.call(arguments, 1));
  }

  // Where the table finds the book's maps (build_site.py, build_tabletop).
  function mapList() { return new URL(ROOT + "tabletop/index.json", location.href).pathname; }
  // -- The table, on the Campaign Log: this browser's own, or one set up with the players

  function drawTable() {
    var box = h("div"), wrong = function (e) { notice(whatWentWrong(e)); };
    function put(on) { return live.setTable(on ? mapList() : "").catch(wrong); }
    if (link && link.table) {
      append(box, [
        h("p", {}, "The table is set up with your players. It shares their sheets and the clock, and has every map of this book. Players join by one link: it opens their sheet, and the button at its top goes to the table."),
        h("div", { class: "ref-row" }, tableLink()),
        live ? playersLink() : null,
        live ? folded("Stop using the table with players",
          h("p", {}, "Players keep their sheets. What is on the table is kept, for when you set it up again."),
          h("div", { class: "ref-row" }, button("Stop using it", function () { put(false); }))) : null]);
      return box;
    }
    append(box, [
      h("p", {}, "The table is a map with tokens, dice and fights. Every map of this book is there."),
      link ? null : h("h3", {}, "For you alone"),
      link ? null : h("p", { class: "hint" }, "Kept in this browser, with this browser's party and clock."),
      link ? null : h("div", { class: "ref-row" }, tableLink()),
      link ? null : h("h3", {}, "With your players"),
      h("p", { class: "hint" }, link ? "Your players' sheets are already shared. This adds the table to them, by the same link."
        : "Everybody sees the same map, and each player has their own sheet. What is on your table comes along. You sign in with Google; they need no account."),
      h("div", { class: "ref-row" }, !link ? button("Set up the table with players…", function () { drawJoin(box, true); }, "ref-btn ref-primary")
        : live ? button("Set up the table with players", function () { put(true); }, "ref-btn ref-primary") : h("span", { class: "hint" }, "Opening “" + link.name + "” in the cloud…"))]);
    return box;
  }

  // The link that players join by, with its code for a phone.
  function playersLink() {
    var address = pageLink("player.html") + "?room=" + encodeURIComponent(link.room), code = h("div", { class: "ref-qr" });
    code.innerHTML = cloud.qr(address);
    return h("div", {}, h("div", { class: "ref-row" },
      h("input", { class: "ref-input", readonly: true, value: address, "aria-label": "Link for the players", onfocus: function (e) { e.target.select(); } }),
      button("Copy the players' link", function () {
        navigator.clipboard.writeText(address).then(function () { notice("Copied."); }, function () { notice("Not copied. Select the link and copy it."); });
      })), folded("QR code for the players", code));
  }

  // -- The players' sheets, at the head of the Party page

  function drawCloud() {
    var box = h("section", { class: "ref-cloud" });
    if (!link) {
      box.append(h("p", { class: "hint" }, "This campaign is kept in this browser only."),
        h("div", { class: "ref-row" }, button("Share the sheets with players…", function () { drawJoin(box); }, "ref-btn ref-primary")),
        h("p", { class: "hint" }, "Each player opens their own sheet on their own device, and you can open the campaign on any of yours. You sign in with Google; they need no account. To play on a shared map too, set up the table in the ",
          h("a", { href: ROOT + "referee.html" }, "Campaign Log"), "."));
      return box;
    }
    if (!live) { box.append(h("p", { class: "hint" }, "Opening “" + link.name + "” in the cloud…")); return box; }
    var played = seats.filter(function (s) { return s.owner; });
    append(box, [
      h("p", {}, h("strong", {}, link.name), " is kept in the cloud, with its sheets shared."),
      playersLink(),
      h("p", { class: "hint" }, link.table ? "The same link leads them to the table." : "To play on a shared map too, set up the table in the ", link.table ? "" : h("a", { href: ROOT + "referee.html" }, "Campaign Log"), link.table ? "" : "."),
      played.length ? h("ul", { class: "ref-plain" }, played.map(function (s) {
        return h("li", { class: "ref-row" }, h("span", {}, (s.character.name || "Unnamed") + " is played by " + (s.player || "somebody")),
          tip(button("Release", function () { live.release(s.id); }), "Release", "The character can be picked again, by the same player on another device or by somebody else. Nothing on the sheet is lost."));
      })) : null,
      folded("Keep in this browser instead",
        h("p", {}, "The whole campaign comes back to this browser: the characters, the clock, your records" + (link.table ? " and the table with all that is on it" : "") + ". It leaves the cloud, and your players can no longer open it."),
        h("div", { class: "ref-row" }, guarded("Move it to this browser", "Take it out of the cloud?", function () { bringHome(); })))]);
    return box;
  }

  // Moves the campaign out of the cloud whole. The table in the room is the table's to fetch (comeHome in its store.svelte.ts), and the
  // room is deleted once it says that it has it.
  function bringHome() {
    var room = link.room;
    function leave() {
      disconnect().then(function () { return cloud.deleteRoom(room); }).then(function () { notice("The campaign is kept in this browser."); }, function (e) { notice(whatWentWrong(e)); })
        .then(function () { draw(); });
    }
    if (!link.table) { leave(); return; }
    var tab = window.open("/osr-vtt/?room=" + encodeURIComponent(room) + "&home=1", "table-" + SETTING);
    if (!tab) { notice("This browser did not open the table. Allow this site to open tabs, and try again."); return; }
    say("The table is coming back to this browser…");
    window.addEventListener("storage", function home(e) {
      if (e.key !== "solo-vtt:home" || !e.newValue || JSON.parse(e.newValue).room !== room) { return; }
      window.removeEventListener("storage", home);
      leave();
    });
  }

  // Signing in, then a new room or one of the referee's own, with a table if asked.
  function drawJoin(box, table) {
    box.replaceChildren(h("p", { class: "hint" }, "One moment…"));
    function wrong(e) { box.replaceChildren(h("p", { class: "ref-warn", role: "alert" }, whatWentWrong(e)), button("Try again", function () { drawJoin(box, table); })); }
    loadCloud().then(function () { return cloud.signedIn(); }).then(function (signed) {
      if (signed) { return choose(); }
      box.replaceChildren(h("p", {}, "The referee signs in. Players will not need to."), h("div", { class: "ref-row" },
        // The window opens straight from the press, or the browser blocks it.
        button("Sign in with Google", function () { cloud.signIn().then(choose).catch(wrong); }, "ref-btn ref-primary"),
        button("Not now", function () { draw(); })));
    }).catch(wrong);

    function choose() {
      return cloud.myRooms().then(function (rooms) {
        rooms = rooms.filter(function (r) { return r.book === SETTING; });
        var title = brand();
        var name = h("input", { class: "ref-input", value: title, "aria-label": "Name of the campaign", maxlength: 80 });
        box.replaceChildren(
          h("div", { class: "ref-row" }, name, button("Start a new campaign", function () {
            busy();
            cloud.makeRoom(name.value.trim() || title, cloud.myName() || "Referee", SETTING).then(function (id) { return start(id, {}); }).catch(wrong);
          }, "ref-btn ref-primary"), button("Not now", function () { draw(); })),
          rooms.length ? h("div", {}, h("h3", {}, "Or one you have"), h("ul", { class: "ref-plain" }, rooms.map(function (r) {
            return h("li", { class: "ref-row" }, button(r.name, function () { busy(); compare(r.id).catch(wrong); }),
              h("span", { class: "hint" }, "made " + new Date(r.made).toLocaleDateString()));
          }))) : "");
      });
    }
    function busy() { box.replaceChildren(h("p", { class: "hint" }, "One moment…")); }

    // What both have, and not alike: the referee says once which to keep. What only one has is kept.
    function compare(id) {
      return cloud.differing(id, store.party).then(function (said) {
        var names = said.differ.map(function (c) { return c.name || "Unnamed"; }), mine = records(), theirs = filled(said.records);
        var both = cloud.withPatch(mine, cloud.patchOf({}, theirs));
        if (said.time && begun() && time(said.time).clock !== said.time.clock) { names.push("the clock"); }
        if (cloud.patchOf(mine, both).some(function (p) { return p.path[0] !== "split" && p.path.reduce(function (at, k) { return at && at[k]; }, mine) !== undefined; })) { names.push("your notes and records"); }
        function campaign() {
          busy();
          said.differ.forEach(function (c) { become(store.party.filter(function (x) { return x.id === c.id; })[0], clone(c)); });
          putRecords(both);
          if (said.time) { putTime(said.time); }
          return start(id, said);
        }
        if (!names.length) { return said.time && !begun() ? campaign() : start(id, said); }
        box.replaceChildren(h("p", {}, "The campaign and this browser do not say the same of: ", h("strong", {}, names.join(", ")), ". Which is right?"),
          h("div", { class: "ref-row" },
            button("The campaign", function () { campaign().catch(wrong); }),
            button("This browser", function () { busy(); start(id, said).catch(wrong); }),
            button("Not now", function () { draw(); })));
      });
    }
    // What the room has of what is here is where changes are counted from.
    function start(id, said) {
      link = { room: id, name: "", base: {}, time: said.time, records: only(filled(said.records), records()) };
      (said.inRoom || []).forEach(function (c) { if (store.party.some(function (x) { return x.id === c.id; })) { link.base[c.id] = c; } });
      keep(); keepLink();
      return connect(cloud.myName() || "Referee").then(function (party) { return table ? party.setTable(mapList()) : null; }).then(redrawAll, function (e) { link = null; keepLink(); throw e; });
    }
  }
  // The part of the room's records that this browser has too: the rest is new here, and not deleted here.
  function only(theirs, mine) {
    var out = {};
    Object.keys(theirs).forEach(function (k) {
      var deep = theirs[k] && typeof theirs[k] === "object" && !Array.isArray(theirs[k]) && !theirs[k].id;
      if (k in mine) { out[k] = deep ? only(theirs[k], mine[k] || {}) : theirs[k]; }
    });
    return out;
  }

  // -- A player's side: a name, then a character

  function drawSeats(app) {
    var mine = store.party, free = seats.filter(function (s) { return !s.owner; }), others = seats.filter(function (s) { return s.owner && s.owner !== (live && live.uid); });
    if (!ROOM) { app.replaceChildren(h("p", {}, "This page opens from the link your referee sends you.")); return; }
    if (!live) {
      var name = h("input", { class: "ref-input", value: savedName(), maxlength: 60, autocomplete: "nickname", "aria-label": "Your name", placeholder: "Your name" });
      var form = h("form", { class: "ref-row", onsubmit: function (e) { e.preventDefault(); if (name.value.trim()) { comeIn(name.value.trim()); } } },
        name, h("button", { type: "submit", class: "ref-btn ref-primary" }, "Come in"));
      app.replaceChildren(h("p", {}, "What should the others call you? No account is needed."), form);
      return;
    }
    function card(c, words, act) {
      var inside = [h("strong", {}, c.name || "Unnamed"), h("span", {}, c.class + " · level " + c.level), words ? h("span", { class: "hint" }, words) : null];
      return act ? h("button", { type: "button", class: "ref-card", onclick: act }, inside) : h("div", { class: "ref-card" }, inside);
    }
    app.replaceChildren(
      mine.length ? h("section", {}, h("h2", {}, "Yours"), h("div", { class: "ref-roster" }, mine.map(function (c) { return card(c, "Open the sheet", function () { location.hash = "#c=" + c.id; }); }))) : "",
      free.length ? h("section", {}, h("h2", {}, "Free to play"), h("div", { class: "ref-roster" }, free.map(function (s) {
        return card(s.character, "Play this character", function () { picked = s.id; live.claim(s.id); });
      }))) : "",
      others.length ? h("section", {}, h("h2", {}, "Played by others"), h("div", { class: "ref-roster" }, others.map(function (s) { return card(s.character, s.player); }))) : "",
      newCharacter());
    if (picked && mine.some(function (c) { return c.id === picked; })) { location.hash = "#c=" + picked; picked = ""; }
  }
  var picked = "";
  function savedName() { try { return localStorage.getItem("solo-vtt:name") || ""; } catch (e) { return ""; } }
  function comeIn(as) {
    app.replaceChildren(h("p", { class: "hint" }, "Coming in…"));
    link = link || { room: ROOM, name: "", base: {} };
    connect(as).then(function (party) {
      document.querySelector("#content > h1").textContent = party.info.name;
      if (store.party.length === 1 && !location.hash) { history.replaceState(null, "", "#c=" + store.party[0].id); }
      drawParty(app);
    }).catch(function (e) { link = null; drawSeats(app); say(whatWentWrong(e), true); });
  }

  // -------------------------------------------------------------------------
  // Start: draw what this page holds, and again when another tab changes the store
  // -------------------------------------------------------------------------

  var redrawers = [];
  function redrawAll() { redrawers.forEach(function (f) { f(); }); }
  document.querySelectorAll("section.ref-notes[data-location]").forEach(function (s) { redrawers.push(drawLocationNotes(s)); });
  markLocationRows();
  redrawers.push(markLocationRows);
  markTaken();
  redrawers.push(markTaken);
  drawHeader();
  redrawers.push(drawHeader);
  window.name = "book-" + SETTING;

  var app = document.getElementById("referee-app"), view = app && app.getAttribute("data-view"), draw;
  if (app) {
    draw = function () { ({ referee: drawReferee, party: drawParty, player: drawParty, "party-treasure": drawTreasure, hirelings: drawHirelings })[view](app); };
    redrawers.push(draw);
    if (view === "party" || PLAYER) { window.addEventListener("hashchange", draw); }
    app.before(statusLine);
    if (PLAYER && ROOM && link && savedName()) { comeIn(savedName()); } else { draw(); }
  } else {
    document.querySelectorAll("section.ref-notes[data-location]").forEach(function (s) { s.after(statusLine); });
  }
  window.addEventListener("pagehide", sendNow);
  document.addEventListener("visibilitychange", function () { if (document.hidden) { sendNow(); } });
  // Every page keeps time and may be written on, so every page opens the campaign, once it has drawn.
  if (link && !PLAYER) {
    say("Opening the cloud…");
    loadCloud().then(function () { return cloud.signedIn(); }).then(function (signed) {
      if (!signed) { throw new Error("You are signed out of the cloud. Changes are kept in this browser until you sign in again."); }
      return connect(savedName() || "Referee");
    }).then(redrawSoon).catch(function (e) {
      if (/^There is no room/.test(e.message)) { gone(); return; }
      say(whatWentWrong(e) + " ", true);
      statusLine.append(button("Sign in with Google", function () {
        cloud.signIn().then(function () { return connect(savedName() || "Referee"); }).then(redrawSoon).catch(function (x) { say(whatWentWrong(x), true); });
      }));
    });
  }

  window.addEventListener("storage", function (e) {
    if (e.key !== KEY) { return; }
    var now = load();
    if (live) { now.party = store.party; }      // the room says how the characters are
    become(store, now);
    sendSoon();
    redrawSoon();
  });

  // For time.js. A save that moved the day redraws what is stamped with it or paid by it; the
  // sheets show no day, and are left as they are.
  window.refereeRecords = {
    store: function () { return store; },
    atTable: atTable,
    burn: burn,
    save: function (dayMoved) {
      save();
      if (dayMoved && (!app || view === "referee" || view === "hirelings")) { redrawAll(); }
    }
  };
})();
