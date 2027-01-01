/* The dice pill's other two sides: the campaign's time with what its passing rolls, and its timers;
   and on a region's page, the press that moves the party there. Each side has its own button, and
   what a roll brings shows in a card under the pill. The day is the referee's store's day, shared
   with the Campaign Log, and the rest is kept beside it as `time` (referee.js). The regions' dice
   and tables come from time.json and their maps from tabletop/index.json (build_site.py), and every
   roll goes through app.js's rollDie. The rules are the Designer Notes' Regional Modes of Play and
   Tracking Time. osr-vtt has the same rules in src/lib/passing.ts and the same sides in
   src/ui/PlayBar.svelte, so a change here is a change there. With players at the table, time passes
   there alone, and the pill is put away (referee.js). */
(function () {
  "use strict";

  var pill = document.querySelector(".dice-pill");
  var records = window.refereeRecords, rollDie = window.rollDie;
  if (!pill || !records || !rollDie) { return; }

  var SIDE_KEY = "setting-pill-side";
  var WATCHES = 6, TURNS_AN_HOUR = 6, TURNS_A_WATCH = 24, WEEK = 7, UNDO_STEPS = 20;
  var ROOT = document.body.getAttribute("data-cites").replace(/cites\.json$/, "");
  var reading = (/\/region\/([^\/]+)\//.exec(location.pathname) || [])[1];     // the region this page is about
  var tables = null, maps = {}, busy = false, card = "", side = "";      // card: "last", "set" or none; side: "time", "timers" or the dice
  try { side = localStorage.getItem(SIDE_KEY) || ""; } catch (e) { /* starts on the dice */ }

  // -------------------------------------------------------------------------
  // The rules
  // -------------------------------------------------------------------------

  // Watches and turns count from 0. `weather` is the last roll and the last day it holds; `events`
  // is the day Events was last rolled in this stay; `met` is what a WILD FAILURE has still to roll.
  // `map` is the map of the region that the party is on, and `stood` the one it last stood on in each.
  function blank() {
    return { region: "", watch: 0, turn: 0, danger: 6, weather: { n: 0, until: 0 }, events: 0, met: "", last: { title: "", text: "" }, timers: [], past: [] };
  }
  function time() { return records.store().time || blank(); }
  function day() { return records.store().day; }
  function region() { return tables[time().region]; }
  function rating() { return region() ? region().rating : ""; }

  // One step: `act` changes the time, and the state before it is kept to undo.
  function change(act, still) {
    var store = records.store(), t = store.time = time();
    var before = JSON.stringify({ day: store.day, time: Object.assign({}, t, { past: [] }) });
    var minutes = clockAt();
    act(t);
    if (!still) { records.burn(clockAt() - minutes); }
    t.past = (t.past || []).concat(before).slice(-UNDO_STEPS);
    card = "last";
    records.save(store.day !== JSON.parse(before).day);
  }
  function clockAt() { return (records.store().day * WATCHES + time().watch) * TURNS_A_WATCH * 10 + time().turn * 10; }
  function undo() {
    var store = records.store(), past = time().past, before = JSON.parse(past[past.length - 1]);
    var dayMoved = store.day !== before.day;
    store.day = before.day;
    store.time = Object.assign(before.time, { past: past.slice(0, -1) });
    records.save(dayMoved);
  }

  function newDay(t) { records.store().day += 1; t.watch = 0; t.turn = 0; }
  function newWatch(t) { t.turn = 0; t.watch += 1; if (t.watch >= WATCHES) { newDay(t); } }
  function tick(t) {
    if (rating() === "SAFE") { newDay(t); }
    else if (rating() === "WILD") { newWatch(t); }
    else { t.turn += 1; if (t.turn >= TURNS_A_WATCH) { newWatch(t); } }
  }

  // The tables waiting to be rolled.
  function due() {
    var t = time(), out = [];
    if (rating() === "SAFE" && (!t.events || day() - t.events >= WEEK)) { out.push("Events"); }
    if (rating() === "WILD" && day() > t.weather.until) { out.push("Weather"); }
    if (rating() === "WILD" && t.met) { out.push(t.met); }
    return out;
  }

  // The maps of a region, and the one the party would come to: where it last stood, or the first.
  function floors(code) { return maps[code] || []; }
  function lastStood(code) {
    var at = (time().stood || {})[code];
    return floors(code).some(function (m) { return m.id === at; }) ? at : (floors(code)[0] || { id: "" }).id;
  }
  function floorName(code, id) { return (floors(code).filter(function (m) { return m.id === id; })[0] || { name: "" }).name; }
  // Moving to another region starts its trackers again. To another map of the same region, only the map changes.
  function enter(code, map) {
    change(function (t) {
      var on = floors(code).length > 1 ? ", " + floorName(code, map) : "";
      if (t.region !== code) {
        t.region = code; t.danger = 6; t.events = 0; t.met = "";
        t.last = { title: "Moved to " + code + " " + region().name + on, text: rating() === "DANGEROUS" ? "Danger 6: " + region().rows[6] : "" };
      } else { t.last = { title: "Moved to " + floorName(code, map), text: "" }; }
      delete t.waits;
      if (map) { t.map = map; t.stood = Object.assign({}, t.stood); t.stood[code] = map; } else { delete t.map; }
    });
  }

  function moved(n) {
    change(function (t) {
      var outcome = n >= 4 ? "SUCCESS" : n >= 2 ? "COMPLICATION" : "FAILURE", text = "";
      if (outcome === "COMPLICATION") {
        text = rating() === "DANGEROUS" ? "Signs of danger: spend time avoiding it, or risk facing it." : "It costs time or another roll.";
      } else if (outcome === "FAILURE" && rating() === "DANGEROUS") {
        t.danger = t.danger > 1 ? t.danger - 1 : 6;
        text = "Danger " + t.danger + ": " + region().rows[t.danger];
      } else if (outcome === "FAILURE") {
        if (rating() === "WILD") { t.met = "Encounter"; }
        text = rating() === "WILD" ? "An Encounter may come in the next watch." : "A random outcome, never an Events roll.";
      }
      t.last = { title: "Difficulty " + n + ", " + outcome, text: text };
      if (rating() !== "SAFE") { tick(t); }
    });
  }

  function rolling(rolled, then) {
    busy = true;
    draw();
    rolled.then(function (n) { busy = false; then(n); });
  }
  function move() { rolling(rollDie(region().die), moved); }
  function pass() { change(function (t) { tick(t); t.last = { title: "Time passes", text: "" }; }); }

  function rollTable(name) {
    var harder = name === "Weather" && time().weather.n === 1;      // after severe weather
    var rolled = rollDie(6);
    if (harder) { rolled = rolled.then(function (a) { return rollDie(6).then(function (b) { return Math.min(a, b); }); }); }
    rolling(rolled, function (n) {
      change(function (t) {
        var text = (name === "Weather" ? tables.weather : name === "Distance" ? tables.distance : region().rows)[n];
        if (name === "Weather") {
          t.weather = { n: n, until: day() + n - 1 };
          text += " Lasts " + (n === 1 ? "1 day." : n + " days.");
        } else if (name === "Events") { t.events = day(); }
        else { t.met = name === "Encounter" ? "Distance" : ""; }
        t.last = { title: name + " " + n + (harder ? ", at Disadvantage" : ""), text: text };
      });
    });
  }
  function setDanger(n) {
    change(function (t) { t.danger = n; delete t.waits; t.last = { title: "Danger set to " + n, text: region().rows[n] }; });
  }

  // -------------------------------------------------------------------------
  // The pill and its card, and the party's box on a region's page
  // -------------------------------------------------------------------------

  function h(tag, attrs) {
    var node = document.createElement(tag);
    Object.keys(attrs).forEach(function (k) {
      if (k.slice(0, 2) === "on") { node.addEventListener(k.slice(2), attrs[k]); }
      else if (attrs[k] !== false) { node.setAttribute(k, attrs[k] === true ? "" : attrs[k]); }
    });
    for (var i = 2; i < arguments.length; i++) {
      [arguments[i]].flat(Infinity).forEach(function (c) { if (c || c === 0) { node.append(c); } });
    }
    return node;
  }
  // `key` names a button across redraws, so it can be given the focus back.
  function button(key, cls, label, title, act) {
    return h("button", { type: "button", class: cls, title: title, "aria-label": title, "data-key": key, disabled: busy, onclick: act }, label);
  }
  function dueButton(name) { return button("due-" + name, "tt-btn tt-due", "Roll " + name, "Roll the " + name + " table, which is due", function () { rollTable(name); }); }

  function icon(which) {
    var s = h("span", { "aria-hidden": "true", class: "tt-icon" });
    s.innerHTML = '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">' +
      ({ time: '<path d="M6 3h12M6 21h12M7 3c0 5 10 7 10 9s-10 4-10 9M17 3c0 5-10 7-10 9s10 4 10 9"/>',
        torch: '<path d="M9.500 12h5L13 21h-2zM12 3c3.500 3.500 3.500 6 2 9h-4c-1.500-2-1-5 2-9z"/>',
        dice: '<polygon points="12,2 21,7 21,17 12,22 3,17 3,7"/><path d="M12 7l5 8H7z"/>' })[which] + "</svg>";
    return s;
  }

  function clock() {
    var t = time();
    return "Day " + day() + (rating() === "WILD" || rating() === "DANGEROUS" ? ", watch " + (t.watch + 1) : "") +
      (rating() === "DANGEROUS" ? ", turn " + (t.turn + 1) : "");
  }
  function pips() {
    var t = time(), of = WATCHES, at = t.watch, label = "Watch " + (at + 1) + " of " + of + " today";
    if (rating() === "SAFE") {
      of = WEEK; at = t.events ? Math.min(Math.max(day() - t.events, 0), WEEK - 1) : 0;
      label = t.events ? "Events is rolled again on day " + (t.events + WEEK) : "Events is due";
    } else if (rating() === "DANGEROUS") {
      of = TURNS_AN_HOUR; at = t.turn % of; label = "Turn " + (at + 1) + " of " + of + " this hour";
    }
    var row = h("span", { class: "tt-pips", role: "img", title: label, "aria-label": label });
    for (var i = 0; i < of; i++) { row.append(h("span", { class: "tt-pip" + (i <= at ? " on" : "") })); }
    return row;
  }
  function unit() { return rating() === "SAFE" ? "day" : rating() === "WILD" ? "watch" : "turn"; }
  function clockButton() {
    return button("clock", "tt-clock", [clock(), region() ? pips() : null], clock() + ". Show the last result", function () { card = card === "last" ? "" : "last"; draw(); });
  }
  function passButton() { return button("pass", "tt-btn", rating() === "SAFE" ? "Next day" : "+1 " + unit(), "A " + unit() + " passes with no roll", pass); }
  function undoButton() {
    var back = button("undo", "tt-x", "↶", "Undo the last step", undo);
    back.disabled = busy || !(time().past || []).length;
    return back;
  }

  // When it is, what waits to be rolled, and the move. One waiting table is offered at a time.
  function timeLine() {
    var r = region(), parts = [clockButton()], waiting = due();
    if (!r) { return parts.concat(h("span", { class: "hint" }, "The party is in no region yet"), undoButton()); }
    if (rating() === "DANGEROUS") {
      parts.push(button("danger", "tt-danger", "Danger " + time().danger, "Danger " + time().danger + ". Show or change it", function () { card = card === "last" ? "" : "last"; draw(); }));
    }
    if (waiting.length) { parts.push(dueButton(waiting[0])); }
    if (rating() === "SAFE") { parts.push(passButton()); }
    parts.push(button("move", "tt-btn tt-main", "Move d" + r.die, rating() === "SAFE" ? "Roll the Difficulty die; no time passes" : "Roll the Difficulty die, and a " + unit() + " passes", move));
    return parts.concat(undoButton());
  }
  function light(name, left) {
    return button("add-" + name, "tt-btn", "+ " + name, name + ": " + left + " turns", function () {
      change(function (t) { t.timers = (t.timers || []).concat({ id: Date.now().toString(36) + name[0], name: name, left: left, every: 0 }); t.last = { title: name + " lit", text: "" }; });
      if (side === "timers") { card = "set"; draw(); }
    });
  }
  function timersLine() {
    var some = time().timers || [], open = function () { card = card === "set" ? "" : "set"; draw(); };
    var parts = some.slice(0, 3).map(function (t) { return button("timer-" + t.id, "tt-timer" + (t.left <= 1 ? " low" : ""), [t.name + " ", h("strong", {}, t.left)], t.name + ": " + t.left + (t.left === 1 ? " turn" : " turns") + " left. Change it", open); });
    if (!some.length) { parts.push(light("Torch", 6), light("Lantern", 24)); }
    return parts.concat(passButton(), button("set", "tt-btn", "Set the time…", "Set the time and the timers", open), undoButton());
  }

  function lastCard() {
    var t = time(), r = region();
    var rows = [h("div", { class: "tt-head" }, h("strong", {}, t.last.title || "Nothing rolled yet"), button("close", "tt-x", "×", "Close", function () { card = ""; draw(); }))];
    if (t.last.text) { rows.push(h("p", {}, t.last.text)); }
    if (rating() === "WILD" && day() <= t.weather.until && t.last.title.indexOf("Weather") !== 0) {
      rows.push(h("p", { class: "hint" }, "Weather to day " + t.weather.until + ": " + tables.weather[t.weather.n]));
    }
    if (rating() === "DANGEROUS") {
      rows.push(h("div", { class: "tt-row" }, "Danger", [6, 5, 4, 3, 2, 1].map(function (n) {
        var face = button("face-" + n, "tt-face" + (n === t.danger ? " on" : ""), n, "Set Danger to " + n + ": " + r.rows[n], function () { setDanger(n); });
        face.setAttribute("aria-pressed", n === t.danger ? "true" : "false");
        return face;
      })));
    }
    return rows;
  }
  // The time by hand, which burns nothing, and every timer.
  function setCard() {
    var t = time();
    function number(key, label, value, least, most, set) {
      return h("label", { class: "tt-field" }, label + " ", h("input", { type: "number", min: least, max: most, value: value, "data-key": key, onchange: function (e) {
        var n = Math.max(least, Math.min(most, Math.round(+e.target.value) || least));
        change(function (x) { set(x, n); }, true); card = "set"; draw();
      } }));
    }
    function timer(x, set) { return function (v) { v.timers = v.timers.map(function (y) { return y.id === x.id ? Object.assign({}, y, set) : y; }); }; }
    return [h("div", { class: "tt-head" }, h("strong", {}, "The time"), button("close", "tt-x", "×", "Close", function () { card = ""; draw(); })),
      h("div", { class: "tt-row" },
        number("set-day", "Day", day(), 1, 9999, function (x, n) { records.store().day = n; }),
        number("set-watch", "Watch", t.watch + 1, 1, WATCHES, function (x, n) { x.watch = n - 1; }),
        number("set-turn", "Turn", t.turn + 1, 1, TURNS_A_WATCH, function (x, n) { x.turn = n - 1; })),
      h("p", { class: "hint" }, "Setting the time burns no torches. Time that passes does."),
      (t.timers || []).map(function (x) {
        return h("div", { class: "tt-row" }, h("span", { class: "tt-name" }, x.name),
          number("left-" + x.id, "turns left", x.left, 0, 999, function (v, n) { timer(x, { left: n })(v); }),
          button("drop-" + x.id, "tt-x", "×", "Remove " + x.name, function () { change(function (v) { v.timers = v.timers.filter(function (y) { return y.id !== x.id; }); }); card = "set"; draw(); }));
      }),
      h("div", { class: "tt-row" }, light("Torch", 6), light("Lantern", 24))];
  }

  // On a region's own page: where the party is, and the press that brings it here.
  var box = document.querySelector(".party-here"), picked = "";
  function drawBox() {
    if (!box || !tables || !tables[reading]) { return; }
    var t = time(), here = t.region === reading, all = floors(reading), at = here ? t.map || "" : "";
    var to = picked || (here ? at : lastStood(reading)) || lastStood(reading), choose = all.length < 2 ? null : h("select", { "aria-label": "Map the party arrives on", "data-key": "floor", onchange: function (e) { picked = e.target.value; drawBox(); } },
      all.map(function (m) { return h("option", { value: m.id, selected: m.id === to }, m.name); }));
    var words = here ? (at && all.length > 1 ? "The party is here, on " + floorName(reading, at) + "." : "The party is here.")
      : region() ? "The party is in " + t.region + " " + region().name + "." : "The party is in no region yet.";
    box.replaceChildren(h("span", {}, h("strong", {}, words), here ? "" : " Reading here does not move them."),
      here && (!choose || to === at) ? "" : button("here", "tt-btn tt-main", "Move the party here", "The party, its table and its region's trackers go to " + reading, function () { picked = ""; enter(reading, to); }),
      choose ? h("span", {}, here ? "Map " : "on ", choose) : "");
    box.hidden = false;
  }

  // A DANGEROUS region's own page marks the Danger die's face in its table.
  function markDanger() {
    document.querySelectorAll("tr.tt-now").forEach(function (r) { r.classList.remove("tt-now"); });
    if (reading !== time().region || rating() !== "DANGEROUS") { return; }
    document.querySelectorAll("main h2").forEach(function (head) {
      if (head.textContent !== "d6 Danger") { return; }
      head.parentNode.querySelectorAll("tr").forEach(function (row) {
        row.classList.toggle("tt-now", row.querySelector(".num").textContent === String(time().danger));
      });
    });
  }

  var shown = [], lastKey = "";      // what draw() has put on the page, and the control last used
  document.addEventListener("click", function (e) {
    var used = e.target.closest && e.target.closest("[data-key]");
    lastKey = used ? used.getAttribute("data-key") : "";
  }, true);
  document.addEventListener("change", function (e) { lastKey = e.target.getAttribute("data-key") || ""; }, true);

  function draw() {
    if (!tables) { return; }
    shown.forEach(function (n) { n.remove(); });
    shown = [];
    drawBox();
    markDanger();
    if (records.atTable()) { return; }
    var sides = h("span", { class: "tt-sides", role: "group", "aria-label": "Dice, time and timers" }, [["", "Dice", "dice"], ["time", "Time", "time"], ["timers", "Timers", "torch"]].map(function (x) {
      var waits = x[0] === "time" && side !== "time" && due()[0];
      var one = button("side-" + x[2], "tt-flip" + (waits ? " waiting" : ""), icon(x[2]), waits ? x[1] + ": the " + waits + " table is due" : x[1], function () {
        side = x[0]; card = "";
        try { localStorage.setItem(SIDE_KEY, side); } catch (e) { /* not remembered */ }
        draw();
      });
      one.setAttribute("aria-pressed", side === x[0] ? "true" : "false");
      return one;
    }));
    shown.push(sides);
    pill.prepend(sides);
    pill.classList.toggle("time", !!side);
    if (side) {
      var line = h("span", { class: "dp-line tt-side" }, side === "time" ? timeLine() : timersLine()), rows = card === "set" ? setCard() : card ? lastCard() : null;
      pill.append(line);
      shown.push(line);
      if (rows) { var under = h("div", { class: "tt-card", role: "status" }, rows); document.body.append(under); shown.push(under); }
    }
    window.fitPill();
    var focus = lastKey && document.activeElement === document.body && document.querySelector('[data-key="' + lastKey + '"]:not(:disabled)');
    if (focus) { focus.focus({ preventScroll: true }); }
  }

  document.addEventListener("records-changed", draw);
  var json = function (path) { return fetch(ROOT + path).then(function (r) { if (!r.ok) { throw new Error(path); } return r.json(); }); };
  Promise.all([json("time.json"), json("tabletop/index.json").catch(function () { return { regions: [] }; })]).then(function (got) {
    var data = got[0];
    got[1].regions.forEach(function (r) { maps[r.code] = r.maps; });
    tables = data.regions;
    tables.weather = data.weather;
    tables.distance = data.distance;
    draw();
  }).catch(function () { /* the pill stays a dice roller */ });
})();
