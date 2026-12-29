/* The survey game on /projects/where-to-measure-next/.
   Grounds, noise, map and overlap are the ones of the benchmark:
   https://github.com/nikidimitrow/adaptive-gravity-survey */
(() => {
  "use strict";

  const SIZE = 2000; // metres
  const STEP = 40; // metres between the points that can be measured
  const N = SIZE / STEP + 1;
  const LIMIT = 50; // microgal
  const NOISE = 5; // microgal, one standard deviation
  const POINTS = 16;
  const LARGE = { side: 403, contrast: 0.15, depth: 500 }; // m, g/cm3, m to the centre
  const SMALL = { side: 64.5, contrast: 1, depth: 80 };

  // The first twelve test sites: where the two bodies are, the readings of an even 4 x 4 grid,
  // and the points that the model chose (column * 51 + row) with their readings.
  const GROUNDS = [
    { large: [455.5, 1260.6], small: [1523.5, 813.7],
      grid: [17.65, 83.3, 209.26, 88.78, 78.03, 167.11, 72.43, 17.36, 13.22, 22.24, 34.25, 27.36, 17.02, 12.79, 11.56, 0.51],
      model: [1963, 932, 602, 1636, 2039, 12, 1529, 1567, 20, 1448, 2550, 2584, 423, 1223, 1558, 1420],
      readings: [30.63, 47.83, 139.57, 11.36, 7.64, 21.48, 22.47, 50.19, 61.25, 38.31, 0.13, 1.11, 56.96, 40.7, 42.81, 41.91] },
    { large: [1246.2, 118.7], small: [106.5, 707.9],
      grid: [19.41, 50.81, 14.06, 5.41, 7.25, 7.2, 38.99, 84.04, 234.6, 55.53, 13.44, 12.71, -0.7, 16.77, 37.95, 82.61],
      model: [1208, 2156, 1879, 263, 1632, 50, 1039, 2600, 2562, 306, 30, 1019, 1652, 673, 2583, 561],
      readings: [8.63, 67.65, 9.36, 16.4, 240.92, 11.29, 33.16, 3.26, 33.92, 18.67, 15.1, 2.68, 48.89, 37.39, 9.03, 40.46] },
    { large: [181.4, 934.9], small: [1779.8, 380.8],
      grid: [60.15, 208.52, 155.04, 42.62, 19.19, 53.62, 68.23, 30.1, 27.82, 19.9, 9.41, 5.2, 8.48, 3.06, 15.9, 44.04],
      model: [1086, 1406, 2041, 400, 22, 2600, 765, 2573, 47, 1376, 0, 1058, 412, 1197, 773, 1750],
      readings: [49.04, 33.18, 8.26, 54.13, 212.16, 3.97, 26.69, 3.09, 20.78, 15.79, 18.76, 32.43, 37.94, 51.68, 44.83, 16.17] },
    { large: [565.3, 258.1], small: [1601.2, 863.9],
      grid: [153.71, 76.57, 22.92, 10.53, 7.34, 21.16, 93.22, 216.88, 59.44, 32.8, 12.3, 7.33, 7.12, 3.3, 36.26, 18.37],
      model: [144, 1332, 2281, 1086, 1, 2304, 24, 1209, 1809, 1785, 589, 1848, 1302, 1682, 18, 1600],
      readings: [1.09, 97.53, 14.11, 116.68, 66.25, 16.99, 36.29, 17.55, 30.82, 35.39, 35.54, 30.85, 27.08, 8.53, 49.55, 34.76] },
    { large: [545, 811.7], small: [1818.4, 1657.7],
      grid: [68.13, 166.21, 80.28, 23.62, 32.33, 95.19, 206.83, 72.34, 36.79, 46.01, 42.18, 18.71, 59.59, 17.15, 17.52, 8.68],
      model: [1720, 583, 907, 1995, 0, 39, 971, 1602, 2600, 2575, 1438, 2550, 1358, 460, 396, 1682],
      readings: [7.25, 230.33, 34.11, 9.9, 30.86, 32.49, 43.88, 47.8, 16.94, 14.11, 56.43, 8.76, 51.87, 44.59, 37.08, 8.72] },
    { large: [571.9, 536.6], small: [1598.4, 1778.5],
      grid: [122.38, 126.62, 39.22, 9.36, 16.11, 50.76, 177.58, 148.5, 44.19, 40.44, 16.73, 26, 35.88, 6.92, 9.45, 10.19],
      model: [42, 1443, 2332, 1180, 2448, 21, 1001, 0, 1887, 1852, 437, 2600, 1452, 30, 1581, 1529],
      readings: [22.61, 82.56, 18.53, 112.48, 6.85, 60.63, 32.04, 43.23, 21.07, 32.64, 60.09, 8.11, 63.43, 32.68, 36.79, 9.55] },
    { large: [1639, 1562.7], small: [640.4, 687.7],
      grid: [7.53, 8.75, 14.45, 11.56, 29.41, 34.92, 54.5, 10.02, 10.07, 29.56, 100.92, 118.58, 198.98, 158.18, 38.44, 14.52],
      model: [878, 2534, 1449, 351, 2560, 1784, 0, 1313, 1274, 2163, 23, 2570, 1507, 1205, 1275, 1268],
      readings: [18.13, 130.69, 24.82, 3.4, 5.09, 82.71, 4.91, 58.77, 41.19, 47.39, 3.87, 39.48, 66.13, 40.96, -6.39, 43.22] },
    { large: [286.2, 758.3], small: [1320.6, 504.4],
      grid: [88.69, 258.46, 91.13, 18.88, 16.92, 46.01, 109.1, 61.53, 24.72, 18.84, 15.93, 16.04, 6.65, 1.63, 19.41, 8.45],
      model: [1457, 255, 1266, 2359, 174, 48, 1130, 2600, 603, 2550, 2581, 1344, 0, 42, 1055, 666],
      readings: [33.4, 39.31, 22, 2.79, 218.71, 15.06, 48.16, -3.1, 28.6, -1.63, 8.11, 58.11, 43.02, 28.22, 41.65, 56.59] },
    { large: [1437.2, 1792.9], small: [822.5, 482.4],
      grid: [5.39, 16.28, 15.67, 19.46, 56.79, 32.36, 17.61, 8.32, 3.11, 32, 72.04, 215.47, 149.36, 59.97, 22.82, 4.25],
      model: [724, 2132, 1855, 343, 1019, 2571, 1150, 0, 1632, 1010, 2319, 2550, 2579, 19, 50, 1606],
      readings: [13.57, 184.93, 27.04, 2.07, 50.4, 16.36, 37.88, -4.88, -4.28, 54.03, 20.58, 15.21, 32.83, 7, 10, 41.61] },
    { large: [283.1, 1811.8], small: [214.3, 195.7],
      grid: [138, 20.43, 70.33, 252.11, 97.73, 30.28, 12.31, 7.76, 8.37, 16.35, 16.14, 17.34, 3.11, 5.18, 8.79, 0.61],
      model: [24, 2425, 1382, 1269, 305, 897, 2550, 2600, 0, 1427, 486, 1210, 1653, 26, 574, 29],
      readings: [38.74, 11.26, 8.01, 55.18, 207.79, 48.78, 1.53, 11.32, 8.54, 35.76, 47.73, 47.84, 13.79, 32.58, 10.91, 46.05] },
    { large: [1298.8, 661.6], small: [411.5, 1527.7],
      grid: [23.66, 21.3, 16.79, 9.69, 16.7, 43.18, 85.01, 67.8, 113.66, 246.33, 69.63, 20.99, 20, 46.36, 105.03, 62.96],
      model: [696, 2165, 1829, 369, 2449, 1435, 2586, 765, 50, 1361, 685, 2558, 1973, 775, 2193, 2580],
      readings: [35.04, 109.67, 12.59, 23.56, 31.27, 109.77, 21.38, 24.58, 4.75, 35.63, 44.66, 44.32, 39.68, 49.02, 40.04, 34.37] },
    { large: [1363.5, 704.4], small: [346.9, 1374.1],
      grid: [7.32, 14.92, 31.14, 9.14, 14.95, 36.19, 65.56, 38.27, 109.05, 242.79, 68.47, 18.76, 19.26, 51.54, 133.01, 60.47],
      model: [932, 1712, 2050, 555, 2600, 1020, 1522, 23, 2589, 794, 2550, 2579, 1377, 2077, 1208, 2555],
      readings: [57.97, 109.71, 124.28, 7.49, 9.46, 28.76, 15.72, 13.32, 15.7, 39.03, 29.88, 41.42, 54.31, 41.03, 30.79, 38.44] }
  ];

  /* ---- the ground ---- */

  // Extra gravity above a buried cube: closed form for a prism.
  function cube(x, y, [cx, cy], { side, contrast, depth }) {
    const h = side / 2;
    let sum = 0;
    [cx - h - x, cx + h - x].forEach((a, i) =>
      [cy - h - y, cy + h - y].forEach((b, j) =>
        [depth - h, depth + h].forEach((c, k) => {
          const r = Math.hypot(a, b, c);
          const term = a * Math.log(b + r) + b * Math.log(a + r) - c * Math.atan2(a * b, c * r);
          sum += (i + j + k) % 2 ? -term : term;
        })
      )
    );
    return 6.6743 * contrast * sum;
  }

  const field = (ground, [x, y]) => cube(x, y, ground.large, LARGE) + cube(x, y, ground.small, SMALL);

  const place = (node) => [Math.floor(node / N) * STEP, (node % N) * STEP];
  const lattice = Array.from({ length: N * N }, (_, node) => place(node));

  // The points above the limit that belong to the body at `centre`.
  function zone(above, centre) {
    const [i, j] = centre.map((v) => Math.round(v / STEP));
    const found = new Set();
    const queue = [[i, j]];
    while (queue.length) {
      const [a, b] = queue.pop();
      const node = a * N + b;
      if (a < 0 || b < 0 || a >= N || b >= N || !above[node] || found.has(node)) continue;
      found.add(node);
      queue.push([a + 1, b], [a - 1, b], [a, b + 1], [a, b - 1]);
    }
    return found;
  }

  // One fixed draw of noise for each point of each ground.
  function draw(seed) {
    const next = () => {
      seed = (seed + 0x6d2b79f5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    return NOISE * Math.sqrt(-2 * Math.log(1 - next())) * Math.cos(2 * Math.PI * next());
  }

  /* ---- the map: a Gaussian process, fitted by maximum likelihood ---- */

  const ladder = (from, to, n) => Array.from({ length: n }, (_, i) => from * (to / from) ** (i / (n - 1)));
  const LENGTHS = ladder(40, 1000, 25);
  const AMPLITUDES = ladder(10, 1000, 25);
  const distance = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]);

  function matern(d, length) {
    const u = (Math.sqrt(5) * d) / length;
    return (1 + u + (u * u) / 3) * Math.exp(-u);
  }

  function fit(points, readings, length, amplitude) {
    const n = points.length;
    const low = [];
    const z = readings.slice();
    let score = 0;
    for (let i = 0; i < n; i++) {
      low.push(new Float64Array(n));
      for (let j = 0; j <= i; j++) {
        let v = amplitude ** 2 * matern(distance(points[i], points[j]), length);
        if (i === j) v += NOISE ** 2;
        for (let k = 0; k < j; k++) v -= low[i][k] * low[j][k];
        low[i][j] = i === j ? Math.sqrt(v) : v / low[j][j];
      }
      for (let k = 0; k < i; k++) z[i] -= low[i][k] * z[k];
      z[i] /= low[i][i];
      score -= z[i] ** 2 / 2 + Math.log(low[i][i]);
    }
    for (let i = n - 1; i >= 0; i--) {
      for (let k = i + 1; k < n; k++) z[i] -= low[k][i] * z[k];
      z[i] /= low[i][i];
    }
    return { length, amplitude, score, weights: z };
  }

  function mapFrom(points, readings) {
    const fits = LENGTHS.flatMap((l) => AMPLITUDES.map((a) => fit(points, readings, l, a)));
    const top = Math.max(...fits.map((f) => f.score));
    const best = fits.find((f) => f.score >= top - 1e-9 * Math.max(1, Math.abs(top)));
    const values = lattice.map((p) =>
      points.reduce((sum, q, i) => sum + best.weights[i] * best.amplitude ** 2 * matern(distance(p, q), best.length), 0)
    );
    return { values, length: best.length };
  }

  // Shared area over total area of "above the limit" on the map and in the ground.
  function overlap(values, truth) {
    let both = 0;
    let any = 0;
    values.forEach((v, node) => {
      const a = v > LIMIT;
      const b = truth[node] > LIMIT;
      both += a && b;
      any += a || b;
    });
    return any ? both / any : 1;
  }

  // Lines where `values` cross the limit, by marching squares, joined into polylines.
  function outline(values) {
    const at = (i, j) => values[i * N + j];
    const spot = new Map();
    const links = new Map();
    const cross = (i, j, di, dj) => {
      const key = (i * N + j) * 2 + dj;
      if (!spot.has(key)) {
        const a = at(i, j);
        const t = (LIMIT - a) / (at(i + di, j + dj) - a);
        spot.set(key, [(i + t * di) * STEP, (j + t * dj) * STEP]);
        links.set(key, []);
      }
      return key;
    };
    const join = (a, b) => {
      links.get(a).push(b);
      links.get(b).push(a);
    };
    for (let i = 0; i < N - 1; i++) {
      for (let j = 0; j < N - 1; j++) {
        const corners = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)].map((v) => v > LIMIT);
        const edges = [
          () => cross(i, j, 1, 0),
          () => cross(i + 1, j, 0, 1),
          () => cross(i, j + 1, 1, 0),
          () => cross(i, j, 0, 1),
        ].filter((_, e) => corners[e] !== corners[(e + 1) % 4]);
        for (let e = 0; e < edges.length; e += 2) join(edges[e](), edges[e + 1]());
      }
    }
    const lines = [];
    const walk = (key) => {
      const line = [spot.get(key)];
      while (links.get(key).length) {
        const to = links.get(key).pop();
        links.get(to).splice(links.get(to).indexOf(key), 1);
        line.push(spot.get(to));
        key = to;
      }
      lines.push(line);
    };
    links.forEach((list, key) => list.length === 1 && walk(key));
    links.forEach((list, key) => list.length && walk(key));
    return lines;
  }

  // Which body a point landed on: the closer one, if the point is above the limit.
  function landed(ground, point) {
    if (field(ground, point) <= LIMIT) return null;
    const gap = (body) => Math.min(...[...body].map((node) => distance(point, lattice[node])));
    return gap(ground.smallZone) < gap(ground.largeZone) ? "small" : "large";
  }

  function evaluate(ground, points, readings) {
    const map = mapFrom(points, readings);
    const on = points.map((p) => landed(ground, p));
    return {
      points,
      readings,
      length: map.length,
      lines: outline(map.values),
      overlap: overlap(map.values, ground.truth),
      small: on.includes("small"),
      large: on.includes("large"),
      closest: Math.min(...points.map((p) => distance(p, ground.small))),
    };
  }

  // The truth about one ground, and what the grid and the model made of it.
  function prepare(ground) {
    ground.truth = lattice.map((p) => field(ground, p));
    const above = ground.truth.map((v) => v > LIMIT);
    ground.smallZone = zone(above, ground.small);
    ground.largeZone = zone(above, ground.large);
    ground.lines = outline(ground.truth);
    const line = [250, 750, 1250, 1750];
    const walk = line.flatMap((x, i) => (i % 2 ? [...line].reverse() : line).map((y) => [x, y]));
    return {
      grid: evaluate(ground, walk, ground.grid),
      model: evaluate(ground, ground.model.map(place), ground.readings),
    };
  }

  /* ---- the page ---- */

  const root = document.getElementById("survey");
  if (!root) return;
  const find = (name) => root.querySelector(`[data-survey="${name}"]`);
  const board = find("board");
  const status = find("status");
  const result = find("result");
  const action = find("action");
  const chips = [...root.querySelectorAll("[data-show]")];
  const NAMES = { you: "You", grid: "Even grid", model: "Model" };

  let number = 0; // which ground
  let taken = []; // points measured by the reader, as lattice numbers
  let readings = [];
  let surveys = null; // set when the ground is uncovered
  let cursor = [25, 25];
  const tally = { grounds: 0, you: 0, grid: 0, model: 0 };

  const X = (x) => x / 2;
  const Y = (y) => 1000 - y / 2;

  function add(name, attributes, text) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", name);
    Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
    if (text !== undefined) node.textContent = text;
    board.append(node);
    return node;
  }

  const trace = (lines) =>
    lines.map((line) => "M" + line.map(([x, y]) => `${X(x).toFixed(1)} ${Y(y).toFixed(1)}`).join("L")).join("");

  // The true field as a picture of 51 x 51 pixels that the browser smooths.
  function shade(truth) {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = N;
    const paint = canvas.getContext("2d");
    const pixels = paint.createImageData(N, N);
    truth.forEach((v, node) => {
      const at = ((N - 1 - (node % N)) * N + Math.floor(node / N)) * 4;
      pixels.data.fill(255, at, at + 3);
      pixels.data[at + 3] = 165 * Math.min(1, Math.max(0, v) / 280) ** 0.75;
    });
    paint.putImageData(pixels, 0, 0);
    return canvas.toDataURL();
  }

  function paint(show = "you") {
    const ground = GROUNDS[number];
    board.replaceChildren();
    add("rect", { x: 0, y: 0, width: 1000, height: 1000, class: "sv-ground" });
    if (surveys) {
      const mask = add("mask", { id: "survey-mask", maskUnits: "userSpaceOnUse", x: 0, y: 0, width: 1000, height: 1000 });
      const picture = add("image", { x: -10, y: -10, width: 1020, height: 1020, preserveAspectRatio: "none", href: ground.picture });
      mask.append(picture);
      add("rect", { x: 0, y: 0, width: 1000, height: 1000, class: "sv-shade", mask: "url(#survey-mask)" });
    }
    [250, 500, 750].forEach((v) => {
      add("path", { d: `M${v} 0V1000M0 ${v}H1000`, class: "sv-grid" });
    });

    let points = taken.map(place);
    let values = readings;
    if (surveys) {
      ({ points, readings: values } = surveys[show]);
      add("path", { d: trace(ground.lines), class: "sv-true" });
      add("path", { d: trace(surveys[show].lines), class: "sv-map" });
    }
    points.forEach(([x, y], i) => {
      const above = values[i] > LIMIT;
      const dot = add("circle", { cx: X(x), cy: Y(y), r: 13, class: above ? "sv-dot sv-above" : "sv-dot" });
      dot.style.setProperty("--i", i);
      if (!surveys) {
        const left = x > SIZE - 200;
        add("text", { x: X(x) + (left ? -22 : 22), y: Y(y) + 11, class: "sv-value", "text-anchor": left ? "end" : "start" }, Math.round(values[i]));
      }
    });
    if (surveys) {
      board.classList.toggle("is-replay", show !== "you");
      [["small", ground.smallZone], ["large", ground.largeZone]].forEach(([name, body]) => {
        // Above or below the body, inside the square, where it covers the points least.
        const north = [...body].map((node) => lattice[node][1]);
        const x = X(Math.min(1880, Math.max(120, ground[name][0])));
        const room = (y) => Math.min(...points.map((p) => Math.hypot(X(p[0]) - x, Y(p[1]) - y + 10)));
        const [y] = [Y(Math.max(...north)) - 22, Y(Math.min(...north)) + 46]
          .filter((v) => v > 40 && v < 930)
          .sort((a, b) => room(b) - room(a));
        if (y) add("text", { x, y, class: "sv-name", "text-anchor": "middle" }, name);
      });
    } else {
      const [i, j] = cursor;
      add("path", { d: `M${X(i * STEP)} ${Y(j * STEP) - 30}v60m-30 -30h60`, class: "sv-cursor" });
    }
    chips.forEach((chip) => chip.setAttribute("aria-pressed", String(chip.dataset.show === show)));
  }

  function measure(node) {
    if (surveys) return;
    if (taken.includes(node)) {
      status.textContent = "You have measured this point already. The rule from my old page would do that too.";
      return;
    }
    const value = field(GROUNDS[number], place(node)) + draw(number * 100003 + node);
    taken.push(node);
    readings.push(value);
    const left = POINTS - taken.length;
    paint();
    if (!left) return uncover();
    status.textContent =
      `${Math.round(value)} µGal${value > LIMIT ? ", so something is down there" : ""}. ` +
      `${left} ${left === 1 ? "point" : "points"} left.`;
    action.disabled = false;
  }

  function uncover() {
    const ground = GROUNDS[number];
    surveys = prepare(ground);
    surveys.you = evaluate(ground, taken.map(place), readings);
    ground.picture = shade(ground.truth);
    const { you, grid, model } = surveys;

    tally.grounds += 1;
    Object.keys(NAMES).forEach((who) => {
      tally[who] += surveys[who].small;
      find(`${who}-overlap`).textContent = surveys[who].overlap.toFixed(2);
      find(`${who}-small`).textContent = surveys[who].small ? "found" : "missed";
    });

    const metres = Math.round(you.closest / 10) * 10;
    let text;
    if (you.small) text = you.large ? "You found both." : "You found the small one and missed the large one. That takes some doing.";
    else text = `${you.large ? "You found the large one." : "You missed both."} The small one was ${metres} m from your closest point.`;
    const fooled = [["grid", grid], ["model", model]].filter(([, s]) => !s.small && s.overlap > you.overlap).map(([who]) => `the ${who}`);
    if (you.small && fooled.length) {
      text += ` ${fooled.length === 2 ? "The grid and the model" : fooled[0].replace("the", "The")} missed the small one and still got a better overlap than you.`;
    } else if (!you.small && you.overlap >= 0.75) {
      text += ` Your map still overlaps the truth by ${you.overlap.toFixed(2)}.`;
    }
    status.textContent = text;
    find("tally").textContent =
      tally.grounds > 1
        ? `After ${tally.grounds} fields, the small body was found by you in ${tally.you}, by the grid in ${tally.grid}, by the model in ${tally.model}.`
        : "";
    result.hidden = false;
    action.disabled = false;
    action.textContent = number + 1 < GROUNDS.length ? "Next field" : "Start again";
    paint();
  }

  function begin() {
    taken = [];
    readings = [];
    surveys = null;
    cursor = [25, 25];
    result.hidden = true;
    board.classList.remove("is-replay");
    find("title").textContent = `Field ${number + 1} of ${GROUNDS.length}`;
    status.textContent = `Tap anywhere to measure. ${POINTS} points left.`;
    action.textContent = "Stop here and look";
    action.disabled = true;
    paint();
  }

  board.addEventListener("click", (event) => {
    const box = board.getBoundingClientRect();
    const node = (share) => Math.min(N - 1, Math.max(0, Math.round(share * (N - 1))));
    cursor = [node((event.clientX - box.left) / box.width), node(1 - (event.clientY - box.top) / box.height)];
    measure(cursor[0] * N + cursor[1]);
  });

  board.addEventListener("keydown", (event) => {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[event.key];
    if (surveys || !(step || event.key === "Enter" || event.key === " ")) return;
    event.preventDefault();
    if (step) {
      const far = event.shiftKey ? 5 : 1;
      cursor = cursor.map((v, axis) => Math.min(N - 1, Math.max(0, v + far * step[axis])));
      paint();
      status.textContent = `${cursor[0] * STEP} m east, ${cursor[1] * STEP} m north.`;
    } else {
      measure(cursor[0] * N + cursor[1]);
    }
  });

  chips.forEach((chip) => chip.addEventListener("click", () => paint(chip.dataset.show)));

  action.addEventListener("click", () => {
    if (!surveys) return uncover();
    number = (number + 1) % GROUNDS.length;
    if (!number) Object.keys(tally).forEach((key) => (tally[key] = 0));
    begin();
  });

  root.hidden = false;
  begin();
})();
