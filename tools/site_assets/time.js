/* The dice pill's other side: the campaign's time, and the tables its passing rolls.
   The hourglass turns the pill over; what a roll brings shows in a card under it. The day is the
   referee's store's day, shared with the Campaign Log, and the rest is kept beside it as `time`
   (referee.js). The regions' dice and tables come from time.json (build_site.py), and every roll
   goes through app.js's rollDie. The rules are the Designer Notes' Regional Modes of Play and
   Tracking Time; osr-vtt plays them too, in src/lib/passing.ts, so a change here is a change there. */
(function () {
  "use strict";

  var pill = document.querySelector(".dice-pill");
  var records = window.refereeRecords, rollDie = window.rollDie;
  if (!pill || !records || !rollDie) { return; }

  var SIDE_KEY = "setting-pill-side";
  var WATCHES = 6, TURNS_AN_HOUR = 6, TURNS_A_WATCH = 24, WEEK = 7, UNDO_STEPS = 20;
  var ROOT = document.body.getAttribute("data-cites").replace(/cites\.json$/, "");
  var reading = (/\/region\/([^\/]+)\//.exec(location.pathname) || [])[1];     // the region this page is about
  var tables = null, busy = false, cardOpen = false, timeSide = false;
  try { timeSide = localStorage.getItem(SIDE_KEY) === "time"; } catch (e) { /* starts on the dice */ }

  // -------------------------------------------------------------------------
  // The rules
  // -------------------------------------------------------------------------

  // Watches and turns count from 0. `weather` is the last roll and the last day it holds; `events`
  // is the day Events was last rolled in this stay; `met` is what a WILD FAILURE has still to roll.
  function blank() {
    return { region: "", watch: 0, turn: 0, danger: 6, weather: { n: 0, until: 0 }, events: 0, met: "", last: { title: "", text: "" }, past: [] };
  }
  function time() { return records.store().time || blank(); }
  function day() { return records.store().day; }
  function region() { return tables[time().region]; }
  function rating() { return region() ? region().rating : ""; }

  // One step: `act` changes the time, and the state before it is kept to undo.
  function change(act) {
    var store = records.store(), t = store.time = time();
    var before = JSON.stringify({ day: store.day, time: Object.assign({}, t, { past: [] }) });
    var minutes = clockAt();
    act(t);
    records.burn(clockAt() - minutes);
    t.past = (t.past || []).concat(before).slice(-UNDO_STEPS);
    cardOpen = true;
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

  function enter(code) {
    change(function (t) {
      t.region = code; t.danger = 6; t.events = 0; t.met = "";
      t.last = { title: "Entered " + code + " " + region().name, text: rating() === "DANGEROUS" ? "Danger 6: " + region().rows[6] : "" };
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
    change(function (t) { t.danger = n; t.last = { title: "Danger set to " + n, text: region().rows[n] }; });
  }

  // -------------------------------------------------------------------------
  // The pill and its card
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
      (which === "time" ? '<path d="M6 3h12M6 21h12M7 3c0 5 10 7 10 9s-10 4-10 9M17 3c0 5-10 7-10 9s10 4 10 9"/>'
        : '<polygon points="12,2 21,7 21,17 12,22 3,17 3,7"/><path d="M12 7l5 8H7z"/>') + "</svg>";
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
  function whereSelect() {
    var select = h("select", { class: "tt-where", title: "The party's region", "aria-label": "The party's region", "data-key": "where", disabled: busy,
      onchange: function () { enter(select.value); } },
      region() ? null : h("option", { value: "", selected: true }, "Region…"),
      tables.order.map(function (c) { return h("option", { value: c, selected: c === time().region, title: tables[c].name }, region() ? c : c + " " + tables[c].name); }));
    return select;
  }

  // The time side's two lines: what can be done, and when and where the party is. One waiting table
  // is offered at a time.
  function sideLines() {
    var r = region(), parts = [];
    var clockButton = button("clock", "tt-clock", clock(), clock() + ". Show the last result", function () { cardOpen = !cardOpen; draw(); });
    if (!r) { return [[clockButton, whereSelect()]]; }
    var waiting = due(), unit = rating() === "WILD" ? "watch" : "turn";
    if (rating() === "SAFE") {
      parts.push(button("pass", "tt-btn tt-main", "Next day", "A day passes", pass));
      parts.push(waiting.length ? dueButton(waiting[0]) : button("move", "tt-btn", "Roll d" + r.die, "Roll the Difficulty die; no time passes", move));
    } else {
      parts.push(button("move", "tt-btn tt-main", "Move d" + r.die, "Roll the Difficulty die, and a " + unit + " passes", move));
      parts.push(waiting.length ? dueButton(waiting[0]) : button("pass", "tt-btn", "+1 " + unit, "A " + unit + " passes with no roll", pass));
    }
    if (rating() === "DANGEROUS") {
      parts.push(button("danger", "tt-danger", "Danger " + time().danger, "Danger " + time().danger + ". Show or change it", function () { cardOpen = !cardOpen; draw(); }));
    }
    var back = button("undo", "tt-x", "↶", "Undo the last step", undo);
    back.disabled = busy || !(time().past || []).length;
    parts.push(back);
    return [parts, [clockButton, pips(), whereSelect()]];
  }

  function card() {
    var t = time(), r = region(), elsewhere = tables[reading] && reading !== t.region;
    var rows = [];
    if (cardOpen) {
      rows.push(h("div", { class: "tt-head" }, h("strong", {}, t.last.title || "Nothing rolled yet"),
        button("close", "tt-x", "×", "Close", function () { cardOpen = false; draw(); })));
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
    }
    if (elsewhere) {
      rows.push(h("div", { class: "tt-row" }, button("enter", "tt-btn tt-due", "Party enters " + reading, "Move the party to " + reading + " " + tables[reading].name, function () { enter(reading); })));
    }
    return rows.length ? h("div", { class: "tt-card", role: "status" }, rows) : null;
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
    var flip = button("flip", "tt-flip" + (!timeSide && due().length ? " waiting" : ""), icon(timeSide ? "dice" : "time"),
      timeSide ? "Back to the dice" : "Track time: " + clock(), function () {
        timeSide = !timeSide;
        try { localStorage.setItem(SIDE_KEY, timeSide ? "time" : ""); } catch (e) { /* not remembered */ }
        draw();
      });
    shown = [flip];
    pill.prepend(flip);
    pill.classList.toggle("time", timeSide);
    pill.setAttribute("aria-label", timeSide ? "Time tracker" : "Dice roller");
    if (timeSide) {
      var lines = sideLines().map(function (parts) { return h("span", { class: "dp-line tt-side" }, parts); }), under = card();
      pill.append.apply(pill, lines);
      shown = shown.concat(lines);
      if (under) { document.body.append(under); shown.push(under); }
    }
    window.fitPill();
    markDanger();
    var focus = lastKey && document.activeElement === document.body && document.querySelector('[data-key="' + lastKey + '"]:not(:disabled)');
    if (focus) { focus.focus({ preventScroll: true }); }
  }

  document.addEventListener("records-changed", draw);
  fetch(ROOT + "time.json").then(function (r) { return r.json(); }).then(function (data) {
    tables = data.regions;
    tables.order = Object.keys(data.regions);
    tables.weather = data.weather;
    tables.distance = data.distance;
    draw();
  }).catch(function () { /* the pill stays a dice roller */ });
})();
