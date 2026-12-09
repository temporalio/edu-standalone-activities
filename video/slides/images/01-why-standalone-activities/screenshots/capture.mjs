import { chromium } from 'playwright-core';

// Captures the Web UI for the slides: the list, Amy's retrying job, and then,
// after ending the stand-in provider's outage, the same job completed.
const out = process.argv[2];
const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 2.4, colorScheme: 'dark' });
const base = 'http://localhost:8299/namespaces/default/activities';
const text = () => page.evaluate(() => document.body.innerText);

async function shoot(name) {
  // The Input panel loads after the rest of the page; wait for it to fill in.
  for (let i = 0; i < 30; i++) {
    if ((await text()).includes('@example.com')) break;
    await page.waitForTimeout(500);
  }
  await page.waitForTimeout(800);
  await page.mouse.move(1590, 890);
  await page.screenshot({ path: `${out}/${name}.png` });
}

await page.goto(base, { waitUntil: 'load' });
await page.waitForTimeout(4000);
await page.mouse.move(1590, 890);
await page.screenshot({ path: `${out}/ui-list.png` });
const links = await page.$$eval('a', as => as.map(a => a.href).filter(h => h.endsWith('/details')));
const amy = links.find(h => h.includes('/reset-email-u_1046/'));

await page.goto(amy, { waitUntil: 'load' });
await shoot('ui-retrying');

// End the outage, then wait for the next attempt to go through.
await fetch('http://localhost:9099/recover', { method: 'POST' });
for (let i = 0; i < 60; i++) {
  await page.waitForTimeout(3000);
  await page.goto(amy, { waitUntil: 'load' });
  await page.waitForTimeout(2000);
  const t = await text();
  if (t.includes('COMPLETED') && !t.includes('RUNNING')) break;
}
await shoot('ui-completed');
await browser.close();
