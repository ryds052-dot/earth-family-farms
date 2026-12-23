/* Light on the drawing. The sun's position is calculated for Ocho Rios (NOAA solar equations),
   then used to light the board and throw a shadow from each place. North is up, as drawn.
   Loaded after ew.js; without it the controls stay hidden and the drawing works as before. */
(function () {
  "use strict";
  var panel = document.querySelector("[data-sun]");
  var board = document.querySelector(".ew-plan-board");
  if (!panel || !board) return;

  var LAT = 18.407, LON = -77.103, ZONE = -5; // Jamaica keeps one time all year
  var RAD = Math.PI / 180;
  var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  var WINDS = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"];
  var still = matchMedia("(prefers-reduced-motion: reduce)");

  function dayOfYear(month) { // the 21st, so June and December land on the solstices
    return Math.round((Date.UTC(2026, month, 21) - Date.UTC(2026, 0, 0)) / 864e5);
  }

  function season(day, minutes) {
    var g = 2 * Math.PI / 365 * (day - 1 + (minutes / 60 - 12) / 24);
    return {
      eq: 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g)),
      decl: 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g)
    };
  }

  function sunAt(day, minutes) {
    var s = season(day, minutes);
    var hour = ((minutes + s.eq + 4 * LON - 60 * ZONE) / 4 - 180) * RAD;
    var lat = LAT * RAD;
    var up = Math.asin(Math.sin(lat) * Math.sin(s.decl) + Math.cos(lat) * Math.cos(s.decl) * Math.cos(hour));
    var az = Math.atan2(-Math.sin(hour), Math.tan(s.decl) * Math.cos(lat) - Math.sin(lat) * Math.cos(hour));
    return { up: up / RAD, az: (az / RAD + 360) % 360 };
  }

  function edges(day) {
    var s = season(day, 720), lat = LAT * RAD;
    var half = Math.acos(Math.cos(90.833 * RAD) / (Math.cos(lat) * Math.cos(s.decl)) - Math.tan(lat) * Math.tan(s.decl)) / RAD;
    var noon = 720 - 4 * LON - s.eq + 60 * ZONE;
    return { rise: noon - 4 * half, set: noon + 4 * half };
  }

  function clock(minutes) {
    var m = Math.round(minutes), h = Math.floor(m / 60);
    return (h % 12 || 12) + ":" + String(m % 60).padStart(2, "0") + (h < 12 ? " am" : " pm");
  }

  var canvas = document.createElement("canvas");
  canvas.className = "ew-sun-shade";
  canvas.setAttribute("aria-hidden", "true");
  board.insertBefore(canvas, board.firstChild);
  var disc = document.createElement("span");
  disc.className = "ew-sun-disc";
  disc.setAttribute("aria-hidden", "true");
  board.appendChild(disc);

  var pen = canvas.getContext("2d");
  var month = panel.querySelector("[data-sun-month]");
  var time = panel.querySelector("[data-sun-time]");
  var play = panel.querySelector("[data-sun-play]");
  var out = {};
  panel.querySelectorAll("[data-sun-out]").forEach(function (el) { out[el.dataset.sunOut] = el; });
  var plots = [].slice.call(board.querySelectorAll(".ew-plot"));

  function mix(a, b, t) {
    return a.map(function (v, i) { return Math.round(v + (b[i] - v) * t); });
  }

  function shade(sun) {
    var box = board.getBoundingClientRect();
    if (!box.width) return;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var w = Math.round(box.width * dpr), h = Math.round(box.height * dpr);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    pen.clearRect(0, 0, w, h);

    var day = Math.max(0, Math.min(1, (sun.up + 6) / 14));
    var high = Math.max(0, Math.min(1, sun.up / 45));
    var x = Math.sin(sun.az * RAD), y = -Math.cos(sun.az * RAD);

    // light enters from the sun's side of the board
    var from = [w / 2 + x * w * 0.72, h / 2 + y * h * 0.72];
    var warm = mix([240, 146, 62], [244, 236, 206], high);
    var glow = pen.createRadialGradient(from[0], from[1], 0, from[0], from[1], w * 1.5);
    glow.addColorStop(0, "rgba(" + warm + "," + (0.62 * day) + ")");
    glow.addColorStop(0.55, "rgba(" + warm + "," + ((0.1 + 0.26 * high) * day) + ")");
    glow.addColorStop(1, "rgba(" + warm + "," + (0.24 * high * day) + ")");
    pen.fillStyle = glow;
    pen.fillRect(0, 0, w, h);
    pen.fillStyle = "rgba(8,14,28," + (0.5 * (1 - day)) + ")";
    pen.fillRect(0, 0, w, h);

    if (sun.up > 0.5) {
      pen.fillStyle = "rgba(9,18,14," + (0.34 + 0.2 * high) + ")";
      plots.forEach(function (plot) {
        var inset = plot.offsetWidth * dpr * 0.05; // stay inside the rounded corners
        var width = plot.offsetWidth * dpr - 2 * inset, height = plot.offsetHeight * dpr - 2 * inset;
        var item = plot.parentNode.getBoundingClientRect();
        var left = (item.left - box.left) * dpr + inset, top = (item.top - box.top) * dpr + inset;
        var reach = Math.min(width * 1.1, width * 0.13 / Math.tan(sun.up * RAD));
        var dx = -x * reach, dy = -y * reach;
        // the area a rectangle sweeps along the shadow: its two end positions and the band between
        var l = Math.min(left, left + dx), t = Math.min(top, top + dy);
        var ax = Math.abs(dx), ay = Math.abs(dy), r = l + ax + width, b = t + ay + height;
        var corners = dx * dy >= 0
          ? [[l, t], [l + width, t], [r, t + ay], [r, b], [l + ax, b], [l, t + height]]
          : [[l + ax, t], [r, t], [r, t + height], [l + width, b], [l, b], [l, t + ay]];
        pen.beginPath();
        corners.forEach(function (c) { pen.lineTo(c[0], c[1]); });
        pen.closePath();
        pen.fill();
      });
    }

    disc.style.left = 50 + x * 47 + "%";
    disc.style.top = 50 + y * 47 + "%";
    disc.style.opacity = sun.up > -1 ? 1 : 0;
    disc.style.background = "rgb(" + warm + ")";
  }

  function render() {
    var m = Number(month.value), day = dayOfYear(m), light = edges(day);
    time.min = Math.floor((light.rise - 30) / 5) * 5;
    time.max = Math.ceil((light.set + 30) / 5) * 5;
    var minutes = Number(time.value), sun = sunAt(day, minutes);
    var wind = WINDS[Math.round(sun.az / 45) % 8];
    out.date.textContent = "21 " + MONTHS[m];
    out.clock.textContent = clock(minutes);
    out.where.textContent = sun.up > 0
      ? "Sun in the " + wind + ", " + Math.round(sun.up) + "° up"
      : minutes < 720 ? "Before sunrise" : "After sunset";
    out.rise.textContent = clock(light.rise);
    out.set.textContent = clock(light.set);
    var span = Math.floor((light.set - light.rise));
    out.length.textContent = Math.floor(span / 60) + " h " + span % 60 + " min";
    month.setAttribute("aria-valuetext", "21 " + MONTHS[m]);
    time.setAttribute("aria-valuetext", clock(minutes) + ". " + out.where.textContent);
    month.style.setProperty("--p", m / 11 * 100 + "%");
    time.style.setProperty("--p", (minutes - time.min) / (time.max - time.min) * 100 + "%");
    board.dataset.sky = sun.up > 0 ? "day" : "night";
    shade(sun);
  }

  var frame = 0;
  function stop() {
    cancelAnimationFrame(frame);
    frame = 0;
    play.setAttribute("aria-pressed", "false");
    play.querySelector("[data-sun-play-label]").textContent = "Play the day";
  }
  play.addEventListener("click", function () {
    if (frame) { stop(); return; }
    var from = Number(time.min), to = Number(time.max), began = 0;
    if (still.matches) { time.value = Number(time.value) + 120 > to ? from : Number(time.value) + 120; render(); return; }
    play.setAttribute("aria-pressed", "true");
    play.querySelector("[data-sun-play-label]").textContent = "Stop";
    frame = requestAnimationFrame(function run(now) {
      began = began || now;
      var t = Math.min(1, (now - began) / 9000);
      time.value = from + (to - from) * t;
      render();
      if (t < 1) frame = requestAnimationFrame(run); else stop();
    });
  });
  [month, time].forEach(function (input) {
    input.addEventListener("input", function () { if (frame) stop(); render(); });
  });

  // Open on today's month and the time at the farm; after dark, open on late afternoon.
  var farm = new Date(Date.now() + ZONE * 36e5);
  month.value = farm.getUTCMonth();
  var now = farm.getUTCHours() * 60 + farm.getUTCMinutes(), light = edges(dayOfYear(farm.getUTCMonth()));
  time.min = 0; time.max = 1439;
  time.value = now > light.rise + 20 && now < light.set - 20 ? now : 960;
  panel.hidden = false;
  render();
  if (window.ResizeObserver) new ResizeObserver(render).observe(board); else addEventListener("resize", render);
})();
