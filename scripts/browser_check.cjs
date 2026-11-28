"use strict";

const fs = require("node:fs");
const path = require("node:path");

async function checkCamera(page, output) {
  const image = page.getByRole("img");
  const getPixels = () => image.evaluate(async (img) => {
    await img.decode();
    if (img.naturalWidth !== 320 || img.naturalHeight !== 240) {
      throw new Error("Expected a 320 × 240 Isaac Sim camera PNG");
    }
    const canvas = document.createElement("canvas");
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(img, 0, 0);
    return Array.from(ctx.getImageData(150, 110, 20, 20).data);
  });

  for (const [color, screenshot] of [["red", "red"], ["blue", "blue"], ["red", "red-restored"]]) {
    const name = color === "red" ? "Red material" : "Blue material";
    const response = page.waitForResponse((r) =>
      r.request().method() === "POST" && new URL(r.url()).pathname === "/material/" + color);
    await page.getByRole("button", { name, exact: true }).click();
    if (!(await response).ok()) throw new Error("Isaac Sim did not return a rendered frame");
    await page.getByRole("status").getByText(name + " rendered", { exact: true }).waitFor();
    const pixels = await getPixels();
    const channel = color === "red" ? 0 : 2;
    const other = 2 - channel;
    let matched = 0;
    for (let offset = 0; offset < pixels.length; offset += 4) {
      const primary = pixels[offset + channel];
      if (primary > 40 && primary - pixels[offset + 1] > 25 && primary - pixels[offset + other] > 25) {
        matched++;
      }
    }
    console.log(`${color}: ${matched}/400 center pixels matched`);
    if (matched < 200) throw new Error(`The browser frame did not show a ${color} cube`);
    await page.screenshot({ path: path.join(output, screenshot + ".png") });
  }
}

async function checkWebRTC(page, output) {
  try {
    await page.waitForFunction(() => {
      const video = document.querySelector("video");
      return video?.videoWidth > 0 && video.getVideoPlaybackQuality().totalVideoFrames > 1;
    }, null, { timeout: 60000 });
  } finally {
    const video = await page.evaluate(() => {
      const stream = document.querySelector("video");
      return stream && {
        width: stream.videoWidth,
        height: stream.videoHeight,
        frames: stream.getVideoPlaybackQuality().totalVideoFrames,
      };
    });
    console.log(JSON.stringify(video));
    await page.screenshot({ path: path.join(output, "webrtc.png") });
  }
}

async function main() {
  const [mode, output] = process.argv.slice(2);
  if (!["camera", "webrtc"].includes(mode) || !output) {
    throw new Error("Usage: node scripts/browser_check.cjs camera|webrtc NEW_OUTPUT_DIR");
  }
  const { chromium } = require("../.run-results/browser/node_modules/playwright");
  fs.mkdirSync(output);
  const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN || undefined });
  try {
    const page = await browser.newPage({ viewport: { width: 900, height: 700 } });
    page.setDefaultTimeout(50000);
    if (mode === "webrtc") {
      page.on("console", (event) => {
        if (event.type() === "error" || event.text().includes("Stream start")) console.log(event.text());
      });
      await page.goto("http://127.0.0.1:8210/");
      await checkWebRTC(page, output);
    } else {
      await page.goto("http://127.0.0.1:8211/");
      await checkCamera(page, output);
    }
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
