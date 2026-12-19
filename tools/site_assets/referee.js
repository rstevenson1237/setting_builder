/* The referee's tools: notes on each location, the campaign log and the party's character sheets.
   Everything is kept in this browser's localStorage under one key per setting, and moves between
   browsers only as an exported file. Pages mark where each tool goes:
     section.ref-notes[data-location]   a location's notes (location pages)
     a.location-row[data-location]      a count of its notes (region pages)
     #referee-app[data-view]            "referee" (the campaign log) or "party" (the character sheets) */
(function () {
  "use strict";

  var body = document.body;
  var KEY = "referee:" + (body.getAttribute("data-setting") || "setting");
  var ROOT = (body.getAttribute("data-cites") || "cites.json").replace(/cites\.json$/, "");
  var DICE = ["d4", "d6", "d8", "d10", "d12"];
  var POOLS = [["combat", "Combat"], ["skill", "Skill"], ["magic", "Magic"]];

  // -------------------------------------------------------------------------
  // The store
  // -------------------------------------------------------------------------

  function blank() { return { version: 1, day: 1, notes: {}, log: [], party: [] }; }

  function load() {
    var data = blank();
    try {
      var saved = JSON.parse(localStorage.getItem(KEY) || "null");
      if (saved && typeof saved === "object") { Object.keys(data).forEach(function (k) { if (k in saved) { data[k] = saved[k]; } }); }
    } catch (e) { /* unreadable or unavailable: start empty */ }
    return data;
  }

  var store = load();

  function save() {
    try {
      localStorage.setItem(KEY, JSON.stringify(store));
    } catch (e) {
      notice("Not saved: this browser's storage is full or turned off. Export a backup now.");
    }
  }

  function uid() { return Date.now().toString(36) + Math.random().toString(36).slice(2, 7); }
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
  function guarded(label, ask, act) {
    var b = button(label, function () {
      if (b.getAttribute("data-armed")) { act(); return; }
      b.setAttribute("data-armed", "1");
      b.textContent = ask;
      setTimeout(function () { b.removeAttribute("data-armed"); b.textContent = label; }, 4000);
    }, "ref-btn ref-danger");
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
              var area = h("textarea", { class: "ref-text", rows: 3, value: note.text });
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
          add({ id: uid(), day: parseInt(day.value, 10) || store.day, at: today(), text: text });
          save();
        }, "ref-btn ref-primary")));
  }

  function drawLocationNotes(section) {
    var code = section.getAttribute("data-location");
    function draw() {
      var notes = store.notes[code] || [];
      section.replaceChildren(
        h("h2", {}, "Referee notes"),
        h("p", { class: "hint" }, "What the party did here and what it changed. Kept in this browser; back it up from the ",
          h("a", { href: ROOT + "referee.html" }, "Campaign Log"), "."),
        noteList(notes, function () { if (!notes.length) { delete store.notes[code]; save(); } draw(); }),
        noteForm("What happened at " + code + "?", function (note) {
          (store.notes[code] = store.notes[code] || []).push(note);
          draw();
        }));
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

  function drawReferee(app) {
    var dayOut = h("strong", { class: "ref-day" }, store.day);
    function setDay(d) { store.day = Math.max(1, d); dayOut.textContent = store.day; save(); drawLog(); }

    var log = h("div");
    function drawLog() {
      log.replaceChildren(
        noteForm("What happened this session?", function (note) { store.log.push(note); drawLog(); }),
        noteList(store.log, drawLog));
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
        h("a", { href: ROOT + "party.html" }, "Party"), "'s sheets are kept in this browser only. ",
        "Export a backup to keep them safe or to move them to another browser."),
      h("section", { class: "doc-section" },
        h("h2", {}, "In-game day"),
        h("div", { class: "ref-row" },
          button("−", function () { setDay(store.day - 1); }), h("span", {}, "Day "), dayOut,
          button("+", function () { setDay(store.day + 1); })),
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
          guarded("Erase everything", "Erase all notes and sheets?", function () {
            store = blank(); save(); drawReferee(app);
          })),
        h("p", { class: "hint" }, "Restoring replaces everything kept here with the file's contents.")));
  }

  // -------------------------------------------------------------------------
  // The party: a list of characters, and each one's sheet
  // -------------------------------------------------------------------------

  var classes = [];
  var dataNode = document.getElementById("class-data");
  if (dataNode) { try { classes = JSON.parse(dataNode.textContent); } catch (e) { classes = []; } }
  function classOf(c) { return classes.filter(function (k) { return k.class === c.class; })[0] || null; }

  function newCharacter(name) {
    var k = classes.filter(function (x) { return x.class === name; })[0];
    var c = {
      id: uid(), class: name, name: "", title: "", ancestry: "", trait: "", background: "", level: 1, xp: 0,
      dice: {}, weapons: ["", "", ""], armor: "", armorType: { L: false, H: false, S: false },
      wounds: 0, madness: 0, luck: 0,
      features: k ? k.features.map(function (f) { return { name: f.name + (f.kind ? " (" + f.kind + ")" : ""), text: f.text }; }) : [],
      conditions: [], worn: [], carried: [], free: [], coins: 0, notes: []
    };
    POOLS.forEach(function (p) { c.dice[p[0]] = { size: k ? k.dice[p[0]] : "d6", pool: 1, ready: 1 }; });
    store.party.push(c);
    save();
    return c;
  }

  function drawParty(app) {
    var m = location.hash.match(/^#(new|c)=(.+)$/);
    if (m && m[1] === "new") {
      var made = newCharacter(decodeURIComponent(m[2]));
      history.replaceState(null, "", "#c=" + made.id);
      m = ["", "c", made.id];
    }
    var c = m && store.party.filter(function (x) { return x.id === m[2]; })[0];
    if (c) { drawSheet(app, c); } else { drawRoster(app); }
    window.scrollTo(0, 0);
  }

  function drawRoster(app) {
    var pick = h("select", { class: "ref-input", "aria-label": "Class" },
      classes.map(function (k) { return h("option", { value: k.class }, k.class); }));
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
        h("span", {}, [k ? k.class : c.class, "level " + c.level, c.title].filter(Boolean).join(" · ")),
        h("span", { class: "hint" }, "Wounds " + c.wounds + " · Madness " + c.madness + " · Luck used " + c.luck + " of " + c.level));
    })) : h("p", { class: "hint" }, "No characters yet.");
    app.replaceChildren(
      h("p", { class: "hint" }, "The party's sheets, kept in this browser only. A player can be handed a copy as a file, ",
        "but a copy does not follow later changes in either browser."),
      list,
      h("section", { class: "doc-section" },
        h("h2", {}, "New character"),
        h("div", { class: "ref-row" }, pick, button("Make", function () {
          location.hash = "#c=" + newCharacter(pick.value).id;
        }, "ref-btn ref-primary"), button("Add from a file…", function () { file.click(); }), file)));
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

  function field(label, input) { return h("label", { class: "ref-field" }, h("span", {}, label), input); }

  function text(c, key, opts) {
    return h("input", Object.assign({ class: "ref-input", value: c[key] || "", oninput: function (e) { c[key] = e.target.value; save(); } }, opts || {}));
  }

  function datalist(id, options) {
    return h("datalist", { id: id }, options.map(function (o) { return h("option", { value: o }); }));
  }

  function drawSheet(app, c) {
    var k = classOf(c) || { class: c.class, title: c.class, features: [], rolled: [], backgrounds: [], gear: [], xp: [] };
    function redraw() { save(); drawSheet(app, c); }
    var nextXp = k.xp[c.level];             // the XP the next level asks
    var canLevel = c.level < 9 && nextXp !== undefined && c.xp >= nextXp;
    var gearOptions = [].concat.apply([], k.gear.map(function (g) { return g.options; }));

    // -- Record
    var record = h("section", { class: "ref-sheet-part" },
      h("h2", {}, "Character Record"),
      h("div", { class: "ref-grid" },
        field("Name", text(c, "name", { placeholder: "How do you call yourself?" })),
        field("Title", text(c, "title", { placeholder: "How do others see you?" })),
        field("Ancestry", text(c, "ancestry", { placeholder: "Your people and their language" })),
        field("Trait", text(c, "trait", { placeholder: "What your ancestors gave you" })),
        field("Background", text(c, "background", { list: "ref-backgrounds", placeholder: "What drove you to adventure?" }))),
      datalist("ref-backgrounds", k.backgrounds),
      h("div", { class: "ref-line" }, h("span", { class: "ref-label" }, "Level"),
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
      h("h2", {}, "Action Dice"),
      POOLS.map(function (p) {
        var d = c.dice[p[0]];
        return h("div", { class: "ref-line" },
          h("span", { class: "ref-label" }, p[1]),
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
          return h("label", { class: "ref-check" }, h("input", { type: "checkbox", checked: c.armorType[t[0]], onchange: function (e) {
            c.armorType[t[0]] = e.target.checked; save();
          } }), " " + t[1]);
        })));

    // -- Status: each measured against the level
    var status = h("section", { class: "ref-sheet-part" },
      h("h2", {}, "Status"),
      [["wounds", "Wounds"], ["madness", "Madness"], ["luck", "Luck used"]].map(function (s) {
        return h("div", { class: "ref-line" },
          h("span", { class: "ref-label" }, s[1]),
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
      var sum = function (list) { return list.reduce(function (n, it) { return n + (parseFloat(it.wt) || 0); }, 0); };
      var worn = sum(c.worn), carried = sum(c.carried) + Math.floor((c.coins || 0) / 100);
      var over = worn > 5 || carried > 10;
      totals.replaceChildren("Worn " + worn + " / 5 wt · Carried " + carried + " / 10 wt",
        over ? h("span", { class: "ref-warn" }, " · Encumbered") : null);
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
      h("h2", {}, "Equipment"),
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
      h("p", { class: "breadcrumb" }, h("a", { href: "#" }, "Party"), " / " + (c.name || "Unnamed")),
      h("div", { class: "ref-sheet-head" },
        h("div", {}, h("strong", {}, k.title), k.page ? [" · ", h("a", { href: ROOT + k.page }, "Playbook")] : null),
        h("div", { class: "ref-row" },
          k.pdf ? h("a", { class: "ref-btn", href: ROOT + k.pdf, download: true }, "⬇ Blank sheet (PDF)") : null,
          button("Export character", function () {
            download((c.name || c.class).replace(/[^\w-]+/g, "-") + ".json", { kind: "character", character: c });
          }),
          guarded("Delete", "Delete " + (c.name || "this character") + "?", function () {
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
  // Start: draw what this page holds, and again when another tab changes the store
  // -------------------------------------------------------------------------

  var redrawers = [];
  document.querySelectorAll("section.ref-notes[data-location]").forEach(function (s) { redrawers.push(drawLocationNotes(s)); });
  markLocationRows();
  redrawers.push(markLocationRows);

  var app = document.getElementById("referee-app");
  if (app) {
    var view = app.getAttribute("data-view");
    var draw = view === "party" ? function () { drawParty(app); } : function () { drawReferee(app); };
    draw();
    redrawers.push(draw);
    if (view === "party") { window.addEventListener("hashchange", draw); }
  }

  window.addEventListener("storage", function (e) {
    if (e.key === KEY) { store = load(); redrawers.forEach(function (f) { f(); }); }
  });
})();
