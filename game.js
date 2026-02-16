const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");

const overlay = document.getElementById("overlay");
const overlayTitle = document.getElementById("overlayTitle");
const overlayText = document.getElementById("overlayText");
const upgradeChoices = document.getElementById("upgradeChoices");
const startBtn = document.getElementById("startBtn");

const hpText = document.getElementById("hpText");
const levelText = document.getElementById("levelText");
const xpText = document.getElementById("xpText");
const timeText = document.getElementById("timeText");
const killText = document.getElementById("killText");

const statDamage = document.getElementById("statDamage");
const statAtk = document.getElementById("statAtk");
const statProj = document.getElementById("statProj");
const statMove = document.getElementById("statMove");
const statPickup = document.getElementById("statPickup");
const statCrit = document.getElementById("statCrit");

const WORLD = { width: 3200, height: 2200 };
const keys = new Set();

const player = {
  x: WORLD.width / 2,
  y: WORLD.height / 2,
  r: 16,
  hp: 100,
  maxHp: 100,
  level: 1,
  xp: 0,
  xpGoal: 40,
  kills: 0,
  damage: 16,
  atkPerSec: 1.2,
  projectileSpeed: 420,
  moveSpeed: 260,
  pickupRange: 74,
  critChance: 0.08,
  invuln: 0,
};

let bullets = [];
let enemies = [];
let shards = [];
let particles = [];
let running = false;
let pausedForLevel = false;
let gameTime = 0;
let shootTimer = 0;
let enemySpawnTimer = 0;
let lastTs = 0;

const clamp = (v, min, max) => Math.max(min, Math.min(max, v));

function resetGame() {
  player.x = WORLD.width / 2;
  player.y = WORLD.height / 2;
  player.hp = player.maxHp = 100;
  player.level = 1;
  player.xp = 0;
  player.xpGoal = 40;
  player.kills = 0;
  player.damage = 16;
  player.atkPerSec = 1.2;
  player.projectileSpeed = 420;
  player.moveSpeed = 260;
  player.pickupRange = 74;
  player.critChance = 0.08;
  player.invuln = 0;

  bullets = [];
  enemies = [];
  shards = [];
  particles = [];
  gameTime = 0;
  shootTimer = 0;
  enemySpawnTimer = 0;
  pausedForLevel = false;
  updateHud();
}

function formatTime(sec) {
  const mm = String(Math.floor(sec / 60)).padStart(2, "0");
  const ss = String(Math.floor(sec % 60)).padStart(2, "0");
  return `${mm}:${ss}`;
}

function updateHud() {
  hpText.textContent = `${Math.ceil(player.hp)} / ${player.maxHp}`;
  levelText.textContent = String(player.level);
  xpText.textContent = `${Math.floor(player.xp)} / ${player.xpGoal}`;
  timeText.textContent = formatTime(gameTime);
  killText.textContent = String(player.kills);

  statDamage.textContent = player.damage.toFixed(0);
  statAtk.textContent = `${player.atkPerSec.toFixed(2)}/s`;
  statProj.textContent = player.projectileSpeed.toFixed(0);
  statMove.textContent = player.moveSpeed.toFixed(0);
  statPickup.textContent = player.pickupRange.toFixed(0);
  statCrit.textContent = `${Math.round(player.critChance * 100)}%`;
}

function nearestEnemy() {
  let best = null;
  let bestD2 = Infinity;
  for (const e of enemies) {
    const dx = e.x - player.x;
    const dy = e.y - player.y;
    const d2 = dx * dx + dy * dy;
    if (d2 < bestD2) {
      bestD2 = d2;
      best = e;
    }
  }
  return best;
}

function shootAt(target) {
  const dx = target.x - player.x;
  const dy = target.y - player.y;
  const mag = Math.hypot(dx, dy) || 1;
  bullets.push({
    x: player.x,
    y: player.y,
    vx: (dx / mag) * player.projectileSpeed,
    vy: (dy / mag) * player.projectileSpeed,
    r: 5,
    life: 1.7,
    damage: player.damage,
    crit: Math.random() < player.critChance,
  });
}

function spawnEnemy() {
  const edge = Math.floor(Math.random() * 4);
  let x = 0;
  let y = 0;
  if (edge === 0) {
    x = Math.random() * WORLD.width;
    y = -30;
  } else if (edge === 1) {
    x = WORLD.width + 30;
    y = Math.random() * WORLD.height;
  } else if (edge === 2) {
    x = Math.random() * WORLD.width;
    y = WORLD.height + 30;
  } else {
    x = -30;
    y = Math.random() * WORLD.height;
  }

  const intensity = 1 + gameTime / 90;
  const hp = 20 + Math.random() * 10 + gameTime * 0.4;
  enemies.push({
    x,
    y,
    r: 12 + Math.random() * 5,
    hp,
    speed: (52 + Math.random() * 22) * intensity,
    damage: 8 + gameTime / 60,
    hue: 320 + Math.random() * 40,
  });
}

function emitParticles(x, y, color, count) {
  for (let i = 0; i < count; i += 1) {
    const angle = Math.random() * Math.PI * 2;
    const speed = 45 + Math.random() * 130;
    particles.push({
      x,
      y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      life: 0.5 + Math.random() * 0.35,
      color,
    });
  }
}

function gainXp(v) {
  player.xp += v;
  while (player.xp >= player.xpGoal) {
    player.xp -= player.xpGoal;
    player.level += 1;
    player.xpGoal = Math.floor(player.xpGoal * 1.25 + 14);
    levelUp();
  }
}

const upgrades = [
  { title: "Bloodforged Edge", desc: "+7 damage", apply: () => (player.damage += 7) },
  { title: "Moonfire Cadence", desc: "+0.22 attack/s", apply: () => (player.atkPerSec += 0.22) },
  { title: "Razor Gale", desc: "+70 projectile speed", apply: () => (player.projectileSpeed += 70) },
  { title: "Umbral Stride", desc: "+45 move speed", apply: () => (player.moveSpeed += 45) },
  { title: "Vampiric Vigor", desc: "+24 max HP and heal 20", apply: () => {
      player.maxHp += 24;
      player.hp = Math.min(player.maxHp, player.hp + 20);
    }
  },
  { title: "Night Magnet", desc: "+34 pickup range", apply: () => (player.pickupRange += 34) },
  { title: "Fatal Poise", desc: "+6% crit chance", apply: () => (player.critChance = Math.min(0.6, player.critChance + 0.06)) },
];

function showOverlay(title, text, showStart = false) {
  overlayTitle.textContent = title;
  overlayText.textContent = text;
  overlay.classList.add("visible");
  startBtn.style.display = showStart ? "inline-block" : "none";
}

function hideOverlay() {
  overlay.classList.remove("visible");
  upgradeChoices.innerHTML = "";
}

function levelUp() {
  pausedForLevel = true;
  showOverlay("Level Up", "Choose one blessing of the night.");
  upgradeChoices.innerHTML = "";

  const choices = [...upgrades].sort(() => Math.random() - 0.5).slice(0, 3);
  for (const choice of choices) {
    const btn = document.createElement("button");
    btn.className = "upgrade";
    btn.innerHTML = `<strong>${choice.title}</strong><br><small>${choice.desc}</small>`;
    btn.addEventListener("click", () => {
      choice.apply();
      hideOverlay();
      pausedForLevel = false;
      updateHud();
    });
    upgradeChoices.appendChild(btn);
  }
}

function endGame(victory) {
  running = false;
  pausedForLevel = false;
  showOverlay(
    victory ? "Dawn Breaks" : "You Fell to the Horde",
    victory
      ? `You lasted ${formatTime(gameTime)} with ${player.kills} kills.`
      : `You lasted ${formatTime(gameTime)} and defeated ${player.kills} enemies.`,
    true,
  );
  startBtn.textContent = "Play Again";
}

function update(dt) {
  if (!running || pausedForLevel) return;

  gameTime += dt;
  if (gameTime >= 12 * 60) {
    endGame(true);
    return;
  }

  player.invuln = Math.max(0, player.invuln - dt);

  let mx = 0;
  let my = 0;
  if (keys.has("w") || keys.has("arrowup")) my -= 1;
  if (keys.has("s") || keys.has("arrowdown")) my += 1;
  if (keys.has("a") || keys.has("arrowleft")) mx -= 1;
  if (keys.has("d") || keys.has("arrowright")) mx += 1;
  const mag = Math.hypot(mx, my) || 1;
  player.x += (mx / mag) * player.moveSpeed * dt;
  player.y += (my / mag) * player.moveSpeed * dt;
  player.x = clamp(player.x, 20, WORLD.width - 20);
  player.y = clamp(player.y, 20, WORLD.height - 20);

  enemySpawnTimer += dt;
  const spawnInterval = Math.max(0.18, 0.8 - gameTime / 200);
  while (enemySpawnTimer > spawnInterval) {
    enemySpawnTimer -= spawnInterval;
    spawnEnemy();
    if (Math.random() < gameTime / 800) spawnEnemy();
  }

  shootTimer += dt;
  const fireCd = 1 / player.atkPerSec;
  if (shootTimer >= fireCd && enemies.length) {
    shootTimer = 0;
    const target = nearestEnemy();
    if (target) shootAt(target);
  }

  bullets = bullets.filter((b) => {
    b.x += b.vx * dt;
    b.y += b.vy * dt;
    b.life -= dt;
    if (b.life <= 0) return false;

    for (const e of enemies) {
      const d = Math.hypot(b.x - e.x, b.y - e.y);
      if (d < b.r + e.r) {
        const damage = b.crit ? b.damage * 1.8 : b.damage;
        e.hp -= damage;
        emitParticles(b.x, b.y, b.crit ? "#ffe17c" : "#df8fff", b.crit ? 10 : 6);
        return false;
      }
    }
    return true;
  });

  enemies = enemies.filter((e) => {
    const dx = player.x - e.x;
    const dy = player.y - e.y;
    const dist = Math.hypot(dx, dy) || 1;
    e.x += (dx / dist) * e.speed * dt;
    e.y += (dy / dist) * e.speed * dt;

    if (dist < e.r + player.r && player.invuln <= 0) {
      player.hp -= e.damage;
      player.invuln = 0.35;
      emitParticles(player.x, player.y, "#ff6d92", 16);
      if (player.hp <= 0) {
        player.hp = 0;
        endGame(false);
      }
    }

    if (e.hp <= 0) {
      player.kills += 1;
      shards.push({ x: e.x, y: e.y, value: 10 + Math.random() * 6, r: 4 + Math.random() * 2 });
      emitParticles(e.x, e.y, "#b364ff", 14);
      return false;
    }
    return true;
  });

  shards = shards.filter((s) => {
    const dx = player.x - s.x;
    const dy = player.y - s.y;
    const d = Math.hypot(dx, dy) || 1;
    if (d < player.pickupRange) {
      s.x += (dx / d) * 300 * dt;
      s.y += (dy / d) * 300 * dt;
    }
    if (d < player.r + s.r + 2) {
      gainXp(s.value);
      return false;
    }
    return true;
  });

  particles = particles.filter((p) => {
    p.x += p.vx * dt;
    p.y += p.vy * dt;
    p.life -= dt;
    return p.life > 0;
  });

  updateHud();
}

function render() {
  const camX = clamp(player.x - canvas.width / 2, 0, WORLD.width - canvas.width);
  const camY = clamp(player.y - canvas.height / 2, 0, WORLD.height - canvas.height);

  ctx.clearRect(0, 0, canvas.width, canvas.height);

  const bgGrad = ctx.createLinearGradient(0, 0, canvas.width, canvas.height);
  bgGrad.addColorStop(0, "#12091a");
  bgGrad.addColorStop(1, "#07030c");
  ctx.fillStyle = bgGrad;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.save();
  ctx.translate(-camX, -camY);

  ctx.strokeStyle = "rgba(255,255,255,0.03)";
  for (let x = 0; x < WORLD.width; x += 80) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, WORLD.height);
    ctx.stroke();
  }
  for (let y = 0; y < WORLD.height; y += 80) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(WORLD.width, y);
    ctx.stroke();
  }

  for (const s of shards) {
    ctx.fillStyle = "#ca7eff";
    ctx.beginPath();
    ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
    ctx.fill();
  }

  for (const b of bullets) {
    ctx.fillStyle = b.crit ? "#ffe989" : "#f0b9ff";
    ctx.beginPath();
    ctx.arc(b.x, b.y, b.r, 0, Math.PI * 2);
    ctx.fill();
  }

  for (const e of enemies) {
    ctx.fillStyle = `hsl(${e.hue}, 70%, 46%)`;
    ctx.beginPath();
    ctx.arc(e.x, e.y, e.r, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "rgba(0,0,0,0.5)";
    ctx.fillRect(e.x - e.r, e.y - e.r - 9, e.r * 2, 5);
    ctx.fillStyle = "#ff78b4";
    ctx.fillRect(e.x - e.r, e.y - e.r - 9, (e.hp / 50) * (e.r * 2), 5);
  }

  for (const p of particles) {
    ctx.globalAlpha = Math.max(0, p.life * 1.6);
    ctx.fillStyle = p.color;
    ctx.fillRect(p.x, p.y, 3, 3);
  }
  ctx.globalAlpha = 1;

  const aura = ctx.createRadialGradient(player.x, player.y, 4, player.x, player.y, 28);
  aura.addColorStop(0, "#ffe3ff");
  aura.addColorStop(1, "rgba(196, 76, 255, 0)");
  ctx.fillStyle = aura;
  ctx.beginPath();
  ctx.arc(player.x, player.y, 28, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = player.invuln > 0 ? "#ffd7e7" : "#ffe8ff";
  ctx.beginPath();
  ctx.arc(player.x, player.y, player.r, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = "rgba(255,255,255,0.4)";
  ctx.strokeRect(0, 0, WORLD.width, WORLD.height);

  ctx.restore();
}

function loop(ts) {
  const dt = Math.min(0.033, (ts - lastTs) / 1000 || 0);
  lastTs = ts;
  update(dt);
  render();
  requestAnimationFrame(loop);
}

startBtn.addEventListener("click", () => {
  if (!running) {
    resetGame();
    running = true;
  }
  hideOverlay();
  pausedForLevel = false;
  startBtn.textContent = "Start Hunt";
});

window.addEventListener("keydown", (e) => keys.add(e.key.toLowerCase()));
window.addEventListener("keyup", (e) => keys.delete(e.key.toLowerCase()));

showOverlay("Nightfall Survivors", "Survive until dawn while the horde grows stronger.", true);
updateHud();
requestAnimationFrame(loop);
