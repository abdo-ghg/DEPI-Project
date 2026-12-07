import puppeteer from "puppeteer-core";
import fs from "node:fs";

const BASE = process.env.BASE || "http://127.0.0.1:3100";
const OUT = process.env.OUT || "/downloads/fintech-cx-shots/raw";
const KEY = "sanad.session";

const staff = JSON.stringify({
  token: "demo-session",
  user: { name: "Hana Sabry", email: "hana@nuqta.example", role: "staff" },
  demo: true,
});

const client = JSON.stringify({
  token: "demo-session",
  user: { name: "Aya Mostafa", email: "aya@nuqta.example", role: "client" },
  demo: true,
});

const shots = [
  { name: "01-login", path: "/login", session: null },
  { name: "02-chat", path: "/chat", session: client },
  { name: "03-installments", path: "/installments", session: client },
  { name: "04-feedback", path: "/feedback", session: client },
  { name: "05-staff-chat", path: "/staff/chat", session: staff },
  { name: "06-knowledge-base", path: "/staff/knowledge-base", session: staff },
  { name: "07-ticket-analyzer", path: "/staff/tickets/analyze", session: staff },
  { name: "08-review-queue", path: "/staff/review-queue", session: staff },
  { name: "09-analytics-financial", path: "/staff/analytics", session: staff },
  {
    name: "10-analytics-feedback",
    path: "/staff/analytics",
    session: staff,
    click: "Customer feedback",
  },
  { name: "11-analytics-plans", path: "/staff/analytics", session: staff, click: "Plans & data" },
  { name: "12-market", path: "/staff/market", session: staff },
  { name: "13-transactions", path: "/staff/transactions", session: staff },
];

fs.mkdirSync(OUT, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: "/usr/bin/google-chrome",
  headless: "new",
  args: [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--hide-scrollbars",
    "--font-render-hinting=none",
    "--force-color-profile=srgb",
  ],
});

const problems = [];

for (const shot of shots) {
  const page = await browser.newPage();
  page.on("console", (m) => {
    if (m.type() === "error") problems.push(`${shot.path}: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push(`${shot.path}: ${e.message}`));

  await page.setViewport({ width: 1440, height: 1000, deviceScaleFactor: 2 });
  if (shot.session) {
    const value = shot.session;
    await page.evaluateOnNewDocument(
      (k, v) => {
        try {
          window.localStorage.setItem(k, v);
        } catch {
          /* ignore */
        }
      },
      KEY,
      value,
    );
  }

  const res = await page.goto(BASE + shot.path, { waitUntil: "networkidle0", timeout: 60000 });
  await page.evaluate(() => document.fonts.ready);
  await new Promise((r) => setTimeout(r, 500));

  if (shot.click) {
    const clicked = await page.evaluate((label) => {
      const buttons = Array.from(document.querySelectorAll("button"));
      const target = buttons.find((b) => (b.textContent || "").trim() === label);
      if (!target) return false;
      target.click();
      return true;
    }, shot.click);
    if (!clicked) problems.push(`${shot.path}: tab "${shot.click}" not found`);
    await new Promise((r) => setTimeout(r, 450));
  }

  const height = await page.evaluate(() =>
    Math.max(document.body.scrollHeight, document.documentElement.scrollHeight),
  );
  const file = `${OUT}/${shot.name}.png`;
  await page.screenshot({ path: file, fullPage: true });
  const title = await page.evaluate(() => document.querySelector("h1")?.textContent ?? "");
  console.log(
    `${shot.path}${shot.click ? ` [${shot.click}]` : ""} -> ${file} status=${res.status()} height=${height} h1="${title.trim()}"`,
  );
  await page.close();
}

await browser.close();

if (problems.length) {
  console.log("\nCONSOLE PROBLEMS");
  for (const p of [...new Set(problems)]) console.log(`- ${p}`);
} else {
  console.log("\nno console errors");
}
