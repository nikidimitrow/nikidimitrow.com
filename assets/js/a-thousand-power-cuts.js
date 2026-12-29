/* The plug on /projects/a-thousand-power-cuts/.
   The rule is the one of bench/model.cpp in https://github.com/nikidimitrow/fpga-safety-monitor:
   each start costs one life, a complete start gives all of them back, and with none left the
   boot loader gives up. */
(() => {
  "use strict";

  const LIVES = 6; // two copies of the system, three each
  const COUNTED = 500; // ms after power-on: the boot loader takes a life
  const UP = 4000; // ms after power-on: the system is up
  const POLITE = 1000;

  const LOG = [
    [0, "power on"],
    [COUNTED, (n) => `boot loader: starting copy ${n >= LIVES / 2 ? "A" : "B"}`],
    [1300, "kernel: hello"],
    [2300, "mounting disks"],
    [3200, "starting services"],
    [UP, "I am fine."],
  ];

  const root = document.getElementById("plug");
  if (!root) return;
  const find = (name) => root.querySelector(`[data-plug="${name}"]`);
  const screen = find("screen");
  const bar = find("bar");
  const lives = find("lives");
  const count = find("count");
  const status = find("status");
  const main = find("main");
  const polite = find("polite");
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)");

  let left, power, time, step, dead, cuts, row, last;

  const say = (text) => { status.textContent = text; };

  function line(text) {
    const node = document.createElement("div");
    node.textContent = text;
    screen.append(node);
  }

  function showLives() {
    lives.hidden = false;
    lives.replaceChildren(
      ...["A", "B"].map((name, copy) => {
        const have = Math.max(0, Math.min(3, copy ? left : left - 3));
        const node = document.createElement("span");
        node.textContent = `Copy ${name} ${"●".repeat(have)}${"○".repeat(3 - have)}`;
        node.setAttribute("aria-label", `Copy ${name}: ${have} of 3 lives left`);
        node.setAttribute("role", "img");
        return node;
      })
    );
  }

  function paint() {
    bar.style.width = `${power ? Math.min(100, (100 * time) / UP) : 0}%`;
    root.classList.toggle("is-off", !power);
    root.classList.toggle("is-dead", dead);
    main.textContent = dead ? "Get a new board" : power ? "Pull the plug" : "Plug it back in";
    count.textContent = `Cuts: ${cuts} · in a row without a complete start: ${row}`;
    if (!lives.hidden) showLives();
  }

  function on() {
    power = true;
    time = 0;
    step = 0;
    screen.replaceChildren();
    last = performance.now();
    requestAnimationFrame(tick);
  }

  function tick(now) {
    if (!power || dead) return;
    time += Math.min(100, now - last); // a hidden page pauses the board
    last = now;
    while (step < LOG.length && time >= LOG[step][0]) {
      const text = LOG[step][1];
      if (step === 1) {
        if (left === 0) {
          line("boot loader: no copy left to try");
          dead = true;
          showLives();
          say(`Dead after ${row} interrupted starts in a row. Both copies of its system are in perfect health. It has only run out of tries.`);
          paint();
          return;
        }
        line(text(left - 1));
        left -= 1;
      } else {
        line(text);
      }
      if (step === LOG.length - 1) {
        left = LIVES;
        row = 0;
        say(cuts ? "It is up again, as good as new." : "It is up. Now pull the plug.");
      }
      step += 1;
    }
    paint();
    if (step < LOG.length) requestAnimationFrame(tick);
  }

  function off() {
    power = false;
    cuts += 1;
    screen.replaceChildren();
    if (step === LOG.length) {
      say("It was up and running. It will not even remember this one.");
    } else if (step < 2) {
      row += 1;
      say("Too early. It had not even counted this start.");
    } else {
      row += 1;
      say(row < 3 ? "Caught it while it was starting." : "Again, while it was starting. You are not being nice.");
    }
    paint();
  }

  function fresh(text) {
    left = LIVES;
    cuts = row = 0;
    dead = false;
    lives.hidden = true;
    say(text);
    on();
    paint();
  }

  main.addEventListener("click", () => {
    if (dead) fresh("A new board. It has done nothing wrong so far.");
    else if (power) off();
    else {
      say("Starting…");
      on();
      paint();
    }
  });

  polite.addEventListener("click", () => {
    main.disabled = polite.disabled = true;
    fresh("A new board, and a very polite tester…");
    power = false;
    screen.replaceChildren();
    let done = 0;
    let lowest = LIVES;
    const start = performance.now();
    const spend = () => {
      if (left === 0) return false;
      left -= 1;
      lowest = Math.min(lowest, left);
      return true;
    };
    const run = (now) => {
      const goal = calm.matches ? POLITE : Math.min(POLITE, Math.ceil(((now - start) / 2500) * POLITE));
      while (done < goal && !dead) {
        if (Math.random() * UP >= COUNTED) spend(); // interrupted
        dead = !spend(); // and then left in peace
        if (!dead) left = LIVES;
        done += 1;
      }
      cuts = done;
      paint();
      if (done < POLITE && !dead) return requestAnimationFrame(run);
      showLives();
      say(`${POLITE} cuts, ${POLITE} complete starts. It never had fewer than ${lowest} of its ${LIVES} lives. Now you.`);
      main.disabled = polite.disabled = false;
      on();
      step = LOG.length;
      time = UP;
      LOG.forEach(([, text]) => line(typeof text === "function" ? text(LIVES - 1) : text));
      paint();
    };
    requestAnimationFrame(run);
  });

  root.hidden = false;
  fresh("It is starting. You can pull the plug whenever you like.");
})();
