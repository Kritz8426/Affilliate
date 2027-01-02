// เรนเดอร์ 1 ฉากกราฟิก (ลูกศร+กล่องคำ+รูปทรง 3 มิติหมุน) เป็นชุดภาพ PNG ทีละเฟรม
// ใช้ Puppeteer คุมเวลาเองทีละเฟรม (ไม่ใช่เวลาจริงของเครื่อง) กันภาพกระตุกถ้าเครื่องช้า
import fs from "node:fs";
import path from "node:path";
import puppeteer from "puppeteer";

const [, , specPath, outDir, durationStr, fpsStr] = process.argv;
const spec = JSON.parse(fs.readFileSync(specPath, "utf-8"));
const duration = parseFloat(durationStr);
const fps = parseInt(fpsStr, 10);
spec.duration = duration;  // ฉากทั้งตัวหมุนครบรอบพอดีกับความยาวฉาก
fs.mkdirSync(outDir, { recursive: true });

// รูปสำหรับแปะบนโมเดล: อ่านไม่ได้ = วาดแบบสีเรียบ
const photo = spec.model?.photo;
if (photo) {
  try {
    const file = new URL("../queue/images/" + encodeURIComponent(path.basename(photo)), import.meta.url);
    const type = path.extname(photo).slice(1).replace("jpg", "jpeg");
    spec.photoData = `data:image/${type};base64,${fs.readFileSync(file).toString("base64")}`;
  } catch (e) {
    console.warn(`อ่านรูป ${photo} ไม่ได้ ใช้สีเรียบแทน: ${e.message}`);
  }
}

const browser = await puppeteer.launch({ args: ["--no-sandbox"] });
const page = await browser.newPage();
await page.setViewport({ width: 1080, height: 1920 });
page.on("console", (msg) => console.log(msg.text()));
const open = async () => {
  await page.goto("file://" + path.resolve(new URL(".", import.meta.url).pathname, "scene.html"));
  await page.evaluate((s) => window.__setup(s), spec);
  await page.evaluate(() => window.__tick(0));
};
try {
  await open();
} catch (e) {
  if (!spec.photoData) throw e;
  console.warn(`วาดแบบแปะรูปล้ม ใช้สีเรียบแทน: ${e.message}`);
  delete spec.photoData;
  await open();
}

const totalFrames = Math.round(duration * fps);
for (let i = 0; i < totalFrames; i++) {
  await page.evaluate((t) => window.__tick(t), i / fps);
  await page.screenshot({ path: path.join(outDir, `${String(i).padStart(5, "0")}.png`), optimizeForSpeed: true });
}
await browser.close();
console.log(`เรนเดอร์ ${totalFrames} เฟรมเสร็จที่ ${outDir}`);
