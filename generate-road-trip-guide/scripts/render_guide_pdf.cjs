#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const { fileURLToPath, pathToFileURL } = require("url");

let marked;
let chromium;
try {
  ({ marked } = require("marked"));
  ({ chromium } = require("playwright"));
} catch (error) {
  console.error(
    "Missing bundled Node modules. Load workspace dependencies, then set " +
      "NODE_PATH to the returned Node modules directory before running this script."
  );
  throw error;
}

const SKILL_ROOT = path.resolve(__dirname, "..");
const DEFAULT_CSS = path.join(SKILL_ROOT, "assets", "pdf-theme.css");
const DEFAULT_TIMEOUT_MS = 120000;

const LEGEND_HTML =
  '<div class="emphasis-legend">' +
  '<strong class="legend-title">重点颜色：</strong>' +
  '<span class="legend-chip focus-travel">行・交通 / 导航</span>' +
  '<span class="legend-chip focus-stay">住・住宿</span>' +
  '<span class="legend-chip focus-food">食・餐饮</span>' +
  '<span class="legend-chip focus-play">玩・景点 / 活动</span>' +
  '<span class="legend-chip focus-money">费用 / 预算</span>' +
  '<span class="legend-chip focus-risk">风险 / 必须确认</span>' +
  "</div>";

function usage() {
  console.error(
    "Usage: render_guide_pdf.cjs <guide.md> <guide.pdf> " +
      "[--css theme.css] [--chrome /path/to/chrome] " +
      "[--timeout-ms 120000] [--footer-title text]"
  );
}

function parseArgs(argv) {
  const positional = [];
  const options = {
    css: DEFAULT_CSS,
    chrome: process.env.CHROME_PATH || "",
    timeoutMs: DEFAULT_TIMEOUT_MS,
    footerTitle: "",
  };
  for (let index = 0; index < argv.length; index += 1) {
    const value = argv[index];
    if (!value.startsWith("--")) {
      positional.push(value);
      continue;
    }
    const next = argv[index + 1];
    if (!next) throw new Error(`Missing value for ${value}`);
    if (value === "--css") options.css = next;
    else if (value === "--chrome") options.chrome = next;
    else if (value === "--timeout-ms") options.timeoutMs = Number(next);
    else if (value === "--footer-title") options.footerTitle = next;
    else throw new Error(`Unknown option: ${value}`);
    index += 1;
  }
  if (positional.length !== 2 || !Number.isFinite(options.timeoutMs)) {
    usage();
    process.exit(2);
  }
  return {
    input: path.resolve(positional[0]),
    output: path.resolve(positional[1]),
    css: path.resolve(options.css),
    chrome: options.chrome ? path.resolve(options.chrome) : "",
    timeoutMs: options.timeoutMs,
    footerTitle: options.footerTitle,
  };
}

function findExecutable(name) {
  try {
    return execFileSync("which", [name], { encoding: "utf8" }).trim();
  } catch {
    return "";
  }
}

function findChrome(explicitPath) {
  const candidates = [
    explicitPath,
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    findExecutable("google-chrome"),
    findExecutable("google-chrome-stable"),
    findExecutable("chromium"),
    findExecutable("chromium-browser"),
  ].filter(Boolean);
  const found = candidates.find((candidate) => fs.existsSync(candidate));
  if (!found) {
    throw new Error(
      "Chrome/Chromium was not found. Pass --chrome with an absolute executable path."
    );
  }
  return found;
}

function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function mimeType(filePath) {
  const extension = path.extname(filePath).toLowerCase();
  return (
    {
      ".png": "image/png",
      ".jpg": "image/jpeg",
      ".jpeg": "image/jpeg",
      ".gif": "image/gif",
      ".webp": "image/webp",
      ".svg": "image/svg+xml",
    }[extension] || "application/octet-stream"
  );
}

function localImagePath(source, baseDirectory) {
  const decoded = source.replaceAll("&amp;", "&");
  if (/^(?:https?:|data:|blob:)/i.test(decoded)) return null;
  if (/^file:/i.test(decoded)) return fileURLToPath(decoded);
  if (/^[a-z][a-z0-9+.-]*:/i.test(decoded)) return null;
  const clean = decodeURIComponent(decoded.split("?")[0].split("#")[0]);
  return path.isAbsolute(clean) ? clean : path.resolve(baseDirectory, clean);
}

function inlineLocalImages(html, baseDirectory) {
  return html.replace(/src="([^"]+)"/gi, (match, source) => {
    const filePath = localImagePath(source, baseDirectory);
    if (!filePath) return match;
    if (!fs.existsSync(filePath)) {
      throw new Error(`Missing local image: ${filePath}`);
    }
    const encoded = fs.readFileSync(filePath).toString("base64");
    return `src="data:${mimeType(filePath)};base64,${encoded}"`;
  });
}

async function applySemanticDesign(page) {
  return page.evaluate((legendHtml) => {
    const focusClasses = [
      "focus-travel",
      "focus-stay",
      "focus-food",
      "focus-play",
      "focus-money",
      "focus-risk",
      "focus-general",
    ];
    const topicMap = new Map([
      ["行", "travel"],
      ["travel", "travel"],
      ["transport", "travel"],
      ["住", "stay"],
      ["stay", "stay"],
      ["accommodation", "stay"],
      ["食", "food"],
      ["food", "food"],
      ["meal", "food"],
      ["玩", "play"],
      ["play", "play"],
      ["activity", "play"],
      ["备", "prep"],
      ["buffer", "prep"],
      ["合计", "total"],
      ["total", "total"],
    ]);

    if (!document.querySelector(".emphasis-legend")) {
      const title = document.querySelector("h1");
      if (title) {
        let anchor = title;
        while (anchor.nextElementSibling?.tagName === "BLOCKQUOTE") {
          anchor = anchor.nextElementSibling;
        }
        anchor.insertAdjacentHTML("afterend", legendHtml);
      }
    }

    document.querySelectorAll("table tbody tr").forEach((row) => {
      const cells = row.querySelectorAll(":scope > td");
      if (cells.length < 2) return;
      const topicCell = cells[1];
      let label = topicCell.querySelector(".topic-label");
      const normalized = topicCell.textContent.trim().toLowerCase();
      const topic = topicMap.get(normalized);
      if (!topic) return;
      if (!label) {
        label = document.createElement("span");
        label.className = `topic-label topic-${topic}`;
        label.textContent = topicCell.textContent.trim();
        topicCell.replaceChildren(label);
      } else if (!Array.from(label.classList).some((name) => name.startsWith("topic-") && name !== "topic-label")) {
        label.classList.add(`topic-${topic}`);
      }
      row.dataset.topic = topic;
    });

    document.querySelectorAll("tr").forEach((row) => {
      if (row.dataset.topic) return;
      const label = row.querySelector(".topic-label");
      if (!label) return;
      const topicClass = Array.from(label.classList).find(
        (name) => name.startsWith("topic-") && name !== "topic-label"
      );
      if (topicClass) row.dataset.topic = topicClass.slice(6);
    });

    const patterns = {
      risk: /必须|务必|须先|须确认|不得|严禁|不要|不可|不能|风险|重要|警告|早退|取消|不赔|拒绝|免赔|押金|不自驾|不下水|不入境|不住酒店|不含|满位|售罄|失效|延误|不是客票|must|forbidden|non-refundable|warning|risk|cancel/iu,
      money: /[¥€₺$£]|JPY|CNY|RMB|TRY|USD|EUR|预算|费用|花销|价格|总计|小计|合计|人均|含税|执行上限|budget|price|cost|total|per person/iu,
      food: /早餐|午餐|晚餐|餐厅|餐饮|美食|鱼市场|饮料|补给|用餐|餐盒|meze|gözleme|咖啡|烤鱼|烤肉|breakfast|lunch|dinner|restaurant|meal|food/iu,
      stay: /住宿|酒店|民宿|公寓|房间|客房|入住|退房|Airbnb|Booking|Hotel|Home|平房|寄存|accommodation|check-in|checkout|room|property/iu,
      travel: /公交|巴士|地铁|轻轨|有轨电车|出租车|网约车|打车|高铁|动车|火车|城际|轮渡|接驳|包车|机票|航班|中转|租车|取车|还车|导航|路线|驾驶|里程|停车|车站|机场|12306|PEK|IST|AYT|D400|HGS|Google Maps|高德|出发|抵达|联程|航空|metro|subway|bus|tram|taxi|ride-hail|rail|train|ferry|shuttle|flight|transfer|rental|drive|route|map|station|airport|parking/iu,
      play: /景点|游览|Pamukkale|Hierapolis|Ölüdeniz|Kayaköy|Xanthos|Letoon|Patara|Kaputaş|Kaş|Kekova|Simena|Myra|Olympos|Yanartaş|Phaselis|热气球|滑翔伞|船游|海滩|古城|剧场|石灰华|Church|遗址|永恒火焰|attraction|visit|tour|hike|museum|beach/iu,
    };

    document.querySelectorAll("strong").forEach((element) => {
      if (element.closest(".emphasis-legend")) return;
      const explicit = focusClasses.find((name) => element.classList.contains(name));
      if (explicit) return;
      const text = (element.textContent || "").replace(/\s+/g, " ").trim();
      const rowTopic = element.closest("tr")?.dataset.topic;
      let category = "general";
      if (patterns.risk.test(text)) category = "risk";
      else if (patterns.money.test(text)) category = "money";
      else if (patterns.food.test(text)) category = "food";
      else if (patterns.stay.test(text)) category = "stay";
      else if (patterns.travel.test(text)) category = "travel";
      else if (patterns.play.test(text)) category = "play";
      else if (rowTopic === "total") category = "money";
      else if (["travel", "stay", "food", "play"].includes(rowTopic)) category = rowTopic;
      element.classList.add(`focus-${category}`);
    });

    const counts = {};
    focusClasses.forEach((name) => {
      counts[name] = document.querySelectorAll(`strong.${name}`).length;
    });
    return {
      emphasisCounts: counts,
      htmlLinks: document.querySelectorAll("a[href]").length,
      title: document.querySelector("h1")?.textContent.trim() || "多交通方式旅行执行攻略",
    };
  }, LEGEND_HTML);
}

async function main() {
  const options = parseArgs(process.argv.slice(2));
  if (!fs.existsSync(options.input)) throw new Error(`Missing Markdown: ${options.input}`);
  if (!fs.existsSync(options.css)) throw new Error(`Missing theme CSS: ${options.css}`);

  const markdown = fs.readFileSync(options.input, "utf8");
  const css = fs.readFileSync(options.css, "utf8");
  marked.setOptions({ gfm: true, breaks: false });
  let body = marked.parse(markdown);
  body = inlineLocalImages(body, path.dirname(options.input));

  const baseUrl = pathToFileURL(path.dirname(options.input) + path.sep).href;
  const html =
    '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">' +
    `<base href="${escapeHtml(baseUrl)}"><style>${css}</style></head>` +
    `<body>${body}</body></html>`;

  const chromePath = findChrome(options.chrome);
  fs.mkdirSync(path.dirname(options.output), { recursive: true });
  const temporaryOutput = `${options.output}.tmp-${process.pid}.pdf`;
  let browser;
  try {
    browser = await chromium.launch({
      headless: true,
      executablePath: chromePath,
      args: ["--allow-file-access-from-files", "--disable-web-security"],
    });
    const page = await browser.newPage({
      viewport: { width: 1280, height: 900 },
      deviceScaleFactor: 1,
    });
    page.setDefaultTimeout(options.timeoutMs);
    const failedImageRequests = [];
    page.on("requestfailed", (request) => {
      if (request.resourceType() === "image") {
        failedImageRequests.push({
          url: request.url(),
          error: request.failure()?.errorText || "unknown",
        });
      }
    });

    await page.setContent(html, {
      waitUntil: "domcontentloaded",
      timeout: options.timeoutMs,
    });
    const semantic = await applySemanticDesign(page);
    await page.waitForFunction(
      () => Array.from(document.images).every((image) => image.complete),
      null,
      { timeout: options.timeoutMs }
    );
    await page.waitForTimeout(2000);

    const images = await page.evaluate(() =>
      Array.from(document.images).map((image) => ({
        source: (image.currentSrc || image.src).slice(0, 180),
        ok: image.naturalWidth > 0,
        width: image.naturalWidth,
        height: image.naturalHeight,
      }))
    );
    const brokenImages = images.filter((image) => !image.ok);
    if (brokenImages.length) {
      throw new Error(`Broken images: ${JSON.stringify(brokenImages.slice(0, 10))}`);
    }

    const footerTitle = escapeHtml(options.footerTitle || semantic.title);
    await page.pdf({
      path: temporaryOutput,
      format: "A4",
      printBackground: true,
      preferCSSPageSize: true,
      displayHeaderFooter: true,
      headerTemplate: "<span></span>",
      footerTemplate:
        '<div style="width:100%;font-size:7px;color:#64748b;padding:0 10mm;' +
        'display:flex;justify-content:space-between;">' +
        `<span>${footerTitle}</span>` +
        '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span>' +
        "</div>",
      margin: { top: "12mm", right: "10mm", bottom: "14mm", left: "10mm" },
    });
    await browser.close();
    browser = undefined;
    fs.renameSync(temporaryOutput, options.output);

    const report = {
      ok: true,
      input: options.input,
      output: options.output,
      css: options.css,
      chrome: chromePath,
      imageCount: images.length,
      imageFailures: brokenImages.length,
      requestFailures: failedImageRequests.length,
      htmlLinks: semantic.htmlLinks,
      emphasisCounts: semantic.emphasisCounts,
    };
    console.log(JSON.stringify(report, null, 2));
  } catch (error) {
    if (browser) await browser.close();
    if (fs.existsSync(temporaryOutput)) fs.unlinkSync(temporaryOutput);
    throw error;
  }
}

main().catch((error) => {
  console.error(error.stack || String(error));
  process.exit(1);
});
