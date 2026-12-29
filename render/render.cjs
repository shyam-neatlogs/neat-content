#!/usr/bin/env node
// render IN.html OUT.(png|pdf) [--width 1440] [--height 900] [--scale 2] [--full]
// Renders a local HTML file with headless Chromium. Network is not needed: fonts are installed.
const { chromium } = require("playwright");
const path = require("path");

function args(argv) {
  const opts = { width: 1440, height: 900, scale: 2, full: false, files: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--full") opts.full = true;
    else if (["--width", "--height", "--scale"].includes(a)) opts[a.slice(2)] = Number(argv[++i]);
    else opts.files.push(a);
  }
  if (opts.files.length !== 2) {
    console.error("usage: render IN.html OUT.png|OUT.pdf [--width W] [--height H] [--scale S] [--full]");
    process.exit(2);
  }
  return opts;
}

(async () => {
  const o = args(process.argv.slice(2));
  const [input, output] = o.files.map((f) => path.resolve(f));
  const browser = await chromium.launch({ args: ["--disable-dev-shm-usage"] });
  try {
    const page = await browser.newPage({
      viewport: { width: o.width, height: o.height },
      deviceScaleFactor: o.scale,
    });
    await page.goto("file://" + input, { waitUntil: "load" });
    await page.evaluate(() => document.fonts.ready);
    if (output.toLowerCase().endsWith(".pdf")) {
      await page.pdf({ path: output, printBackground: true, preferCSSPageSize: true,
                       width: o.width + "px", height: o.height + "px" });
    } else {
      await page.screenshot({ path: output, fullPage: o.full });
    }
    console.log(output);
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(e.message); process.exit(1); });
