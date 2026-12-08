// Build the presentation deck from the project's results tables.
// Usage: node build_deck.js <project_root> <output.pptx>
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

// Round half up, as Excel does in the charts (plain toFixed turns 9.15 into "9.1": binary floating point).
const _toFixed = Number.prototype.toFixed;
Number.prototype.toFixed = function (d) { return _toFixed.call(this + Math.sign(this) * 1e-9, d); };

const ROOT = process.argv[2];
const OUT = process.argv[3];

// ---------- data ----------
function readCsv(file) {
  const [head, ...rows] = fs.readFileSync(file, "utf8").trim().split(/\r?\n/);
  const cols = head.split(",");
  return rows.map(r => Object.fromEntries(r.split(",").map((v, i) => [cols[i], isNaN(+v) ? v : +v])));
}
const results = readCsv(path.join(ROOT, "reports/tables/results_test.csv"));
const resultsVal = readCsv(path.join(ROOT, "reports/tables/results_val.csv"));
const atVal = (m, h, k) => resultsVal.find(r => r.model === m && r.horizon === h)[k];
const seedFile = path.join(ROOT, "reports/tables/results_seeds_test.csv");
const seedRows = fs.existsSync(seedFile) ? readCsv(seedFile) : [];
const nSeeds = new Set(seedRows.map(r => r.seed)).size;
const range24 = (m) => { const v = seedRows.filter(r => r.model === m && r.horizon === 24).map(r => r.mae); return v.length ? [Math.min(...v), Math.max(...v)] : null; };
const winsVs = (m, ref) => seedRows.filter(r => r.model === m && r.horizon === 24 && r.mae < ref).length;
const rangeTxt = (m) => { const r = range24(m); return r && nSeeds > 1 ? ` (${r[0].toFixed(1)}–${r[1].toFixed(1)})` : ""; };
const MODELS = ["persistence", "climatology", "linear", "rnn", "lstm", "gru"].filter(m => results.some(r => r.model === m));
const LABEL = { persistence: "Persistence", climatology: "Climatology", linear: "Ridge regression", rnn: "Vanilla RNN", lstm: "LSTM", gru: "GRU" };
const at = (m, h, k) => results.find(r => r.model === m && r.horizon === h)[k];
const recurrent = MODELS.filter(m => ["rnn", "lstm", "gru"].includes(m));
const best24 = MODELS.reduce((a, b) => (at(a, 24, "mae") <= at(b, 24, "mae") ? a : b));
const bestRnn24 = recurrent.length ? recurrent.reduce((a, b) => (at(a, 24, "mae") <= at(b, 24, "mae") ? a : b)) : null;
const pct = (a, b) => Math.round((1 - a / b) * 100);

// ---------- theme ----------
const THEME = {
  name: "Houston Air",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2631", lt1: "FFFFFF", dk2: "2C3E50", lt2: "EEF2F4",
    accent1: "E07B24", accent2: "2E7D8C", accent3: "3E9B4F", accent4: "E0B400",
    accent5: "C0392B", accent6: "7F8C8D", hlink: "2E7D8C", folHlink: "7F8C8D",
  },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Forecasting Houston's Air Quality 24 Hours Ahead";
pres.author = "Abdullah Rashid";
const C = pres.SchemeColor;
const W = 13.333, M = 0.6;

pres.defineSlideMaster({
  title: "Dark Title",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.0, w: W - 2 * M, h: 1.6, fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 3.75, w: W - 2 * M, h: 1.9, fontSize: 20, color: C.background2, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Dark Close",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.6, w: W - 2 * M, h: 1.0, fontSize: 40, bold: true, color: C.background1, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 1.9, w: W - 2 * M, h: 4.9, fontSize: 20, color: C.background2, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Content",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.9, fontSize: 32, bold: true, color: C.text1, valign: "middle" }, text: "" } },
    { text: { text: "Abdullah Rashid · CSE 4502 · Harris County AQI forecasting", options: { x: M, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: C.accent6 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent6, align: "right" },
});

// ---------- helpers ----------
function content(title, section) {
  const s = pres.addSlide({ masterName: "Content", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}
function card(s, x, y, w, h, fill) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill || C.background2 }, line: { type: "none" } });
}
function stat(s, x, y, w, value, label, color) {
  s.addText(value, { x, y, w, h: 0.9, fontSize: 40, bold: true, color: color || C.accent1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
  s.addText(label, { x, y: y + 0.9, w, h: 0.75, fontSize: 14, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
}
function bullets(s, items, x, y, w, h, size) {
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
    { x, y, w, h, fontSize: size || 16, color: C.text1, paraSpaceAfter: 8, valign: "top", isTextBox: true });
}
function circleNum(s, x, y, n, color) {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.5, h: 0.5, fill: { color: color || C.accent2 }, line: { type: "none" } });
  s.addText(String(n), { x, y, w: 0.5, h: 0.5, fontSize: 16, bold: true, color: C.background1, align: "center", valign: "middle", isTextBox: true, margin: 0 });
}
const chartText = { catAxisLabelColor: HEX.dk2, valAxisLabelColor: HEX.dk2, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 12, valAxisLabelFontSize: 12 };

// ---------- 1. title ----------
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "Dark Title", sectionTitle: "Introduction" });
s.addText([{ text: "Forecasting Houston's Air Quality", options: { breakLine: true } }, { text: "24 Hours Ahead" }], { placeholder: "title" });
s.addText([
  { text: "Recurrent neural networks vs. classical baselines on EPA hourly data", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 10 } },
  { text: "Abdullah Rashid · CSE 4502 Big Data Analytics · December 8, 2026", options: { fontSize: 16, color: C.accent6 } },
], { placeholder: "body" });
s.addNotes("One line: I forecast the Air Quality Index for Harris County, Houston, for each of the next 24 hours, from the past 48 hours of EPA pollutant and weather data, and compare recurrent neural networks with simple baselines.");

// ---------- 2. task ----------
s = content("The task: 48 hours in, 24 hourly AQI forecasts out", "Introduction");
const bx = M, by = 1.7, cell = (W - 2 * M) / 72;
for (let i = 0; i < 72; i++) {
  s.addShape(pres.shapes.RECTANGLE, { x: bx + i * cell, y: by, w: cell * 0.82, h: 0.55, fill: { color: i < 48 ? C.accent2 : C.accent1 }, line: { type: "none" } });
}
s.addText("Past 48 hours (t−47 … t): inputs", { x: bx, y: by + 0.6, w: 48 * cell, h: 0.4, fontSize: 14, bold: true, color: C.accent2, isTextBox: true, margin: 0 });
s.addText("Next 24 hours (t+1 … t+24): forecasts", { x: bx + 48 * cell, y: by + 0.6, w: 24 * cell, h: 0.4, fontSize: 14, bold: true, color: C.accent1, isTextBox: true, margin: 0, align: "right" });
card(s, M, 3.0, 5.9, 3.6);
s.addText("Inputs, every hour (25 features)", { x: M + 0.3, y: 3.15, w: 5.3, h: 0.5, fontSize: 18, bold: true, color: C.text1, isTextBox: true, margin: 0 });
bullets(s, ["6 pollutants: PM2.5, PM10, O3, NO2, SO2, CO", "Weather: temperature, humidity, wind (sin/cos), pressure",
  "Calendar: hour, weekday, day of year (local time, sin/cos)", "Past AQI and its 6 pollutant sub-indices"], M + 0.3, 3.7, 5.4, 2.8, 15);
card(s, M + 6.3, 3.0, W - 2 * M - 6.3, 3.6);
s.addText("Hypothesis (from the proposal)", { x: M + 6.6, y: 3.15, w: 5.5, h: 0.5, fontSize: 18, bold: true, color: C.text1, isTextBox: true, margin: 0 });
s.addText("LSTM and GRU models will outperform the baselines, with a larger advantage at longer forecast horizons.",
  { x: M + 6.6, y: 3.75, w: 5.5, h: 1.3, fontSize: 18, italic: true, color: C.accent2, isTextBox: true, margin: 0, valign: "top" });
s.addText("Measured with MAE, RMSE and R² per horizon, plus EPA category accuracy.", { x: M + 6.6, y: 5.3, w: 5.5, h: 0.9, fontSize: 15, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
s.addNotes("Each forecast is 24 numbers, one per hour ahead. Weather and calendar features don't enter the AQI formula; they help predict it. The hypothesis comes straight from my proposal.");

// ---------- 3. funnel ----------
pres.addSection({ title: "Data" });
s = content("From 111 million rows to one county's hourly series", "Data");
const steps = [
  ["111 M", "rows in 20 EPA hourly files, 2023–2024, every US monitor (870 MB zipped)"],
  ["63", "counties measure all 6 AQI pollutants in both years"],
  ["1.94 M", "rows for Harris County (Houston): 20 sites"],
  ["15,755", "clean hours, 99.5 % complete"],
  ["15,031", "48→24-hour training examples"],
];
const sw = (W - 2 * M - 4 * 0.3) / 5;
steps.forEach(([v, l], i) => {
  const x = M + i * (sw + 0.3);
  card(s, x, 1.8, sw, 3.3, i === 4 ? C.accent2 : C.background2);
  s.addText(v, { x: x + 0.2, y: 2.05, w: sw - 0.4, h: 0.9, fontSize: 36, bold: true, color: i === 4 ? C.background1 : C.accent1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
  s.addText(l, { x: x + 0.2, y: 3.0, w: sw - 0.4, h: 1.9, fontSize: 15, color: i === 4 ? C.background1 : C.text1, isTextBox: true, margin: 0, valign: "top" });
  if (i < 4) s.addText("›", { x: x + sw - 0.02, y: 3.1, w: 0.34, h: 0.6, fontSize: 28, bold: true, color: C.accent6, align: "center", isTextBox: true, margin: 0 });
});
s.addText("Files are processed one at a time with only the needed columns: a single file loaded whole takes 3+ GB of memory.",
  { x: M, y: 5.5, w: W - 2 * M, h: 0.8, fontSize: 16, color: C.text2, italic: true, isTextBox: true, margin: 0 });
s.addNotes("The big-data part: the pipeline scans all 20 files, 111 million rows, to find counties with complete data, then narrows down to Houston. Every number here was re-derived independently.");

// ---------- 4. why county ----------
s = content("Why one county, and why Houston", "Data");
stat(s, M, 1.6, 2.6, "47", "sites measure all 6 AQI pollutants (2024)", C.accent6);
stat(s, M + 2.9, 1.6, 2.6, "65", "counties do, combining their sites (2024)", C.accent1);
bullets(s, ["Combining a county's sites fills one monitor's gaps with another's: the proposal's \"add nearby stations\" mitigation",
  "County value = the highest monitor each hour, as EPA does for its county AQI",
  "Rule: all 6 pollutants + weather present together ≥ 95 % of hours in both years; then the state's largest city, most sites"], M, 3.5, 5.6, 3.2, 15);
const cands = [["Los Angeles", 99.9], ["Riverside", 98.4], ["San Bernardino", 97.7], ["Harris (Houston)", 97.5], ["Hamilton", 97.1], ["Cook", 96.9], ["Clark", 95.2], ["St. Louis City", 95.1]];
s.addChart(pres.charts.BAR, [{ name: "Joint coverage %", labels: cands.map(c => c[0]), values: cands.map(c => c[1]) }], {
  x: M + 6.0, y: 1.4, w: W - 2 * M - 6.0, h: 5.3, barDir: "bar", catAxisOrientation: "maxMin",
  valAxisMinVal: 90, valAxisMaxVal: 102, valAxisMajorUnit: 2, showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelColor: HEX.dk2, dataLabelFormatCode: "0.0",
  chartColors: ["7F8C8D", "7F8C8D", "7F8C8D", "E07B24", "7F8C8D", "7F8C8D", "7F8C8D", "7F8C8D"], invertedColors: ["7F8C8D"],
  valGridLine: { color: "D5DBDF", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false,
  showTitle: true, title: "Counties passing the 95 % joint-coverage rule", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt", ...chartText,
});
s.addNotes("Only 47 sites measure all six pollutants, but 65 counties do when you combine their sites. Eight counties pass my 95 % rule. Harris has the most sites (20) and is Texas's largest city. I rejected a statewide average: EPA has no state AQI, and a state max would mix unrelated air.");

// ---------- 5. cleaning ----------
s = content("Five cleaning rules, each checked before use", "Data");
const rules = [
  ["Max across monitors", "Matches EPA's own county method; validated against EPA's official Harris AQI"],
  ["PM10 from one standard monitor", "A non-standard monitor read 1.6× higher and switched off mid-2024"],
  ["Fill gaps ≤ 3 h, per monitor", "Usable 72-hour windows: 49.7 % → 98.8 %"],
  ["Keep negative readings", "EPA: valid data; replacing with 0 biases. Clipped only inside the AQI"],
  ["Remove one-hour spikes", "e.g. one hour of 318 µg/m³ between hours of 29 and 30. New Year fireworks (554) are kept"],
];
rules.forEach(([h, d], i) => {
  const col = i < 3 ? 0 : 1, row = i < 3 ? i : i - 3;
  const x = M + col * 6.2, y = 1.6 + row * 1.6;
  circleNum(s, x, y + 0.1, i + 1);
  s.addText(h, { x: x + 0.7, y, w: 5.3, h: 0.5, fontSize: 18, bold: true, color: C.text1, isTextBox: true, margin: 0 });
  s.addText(d, { x: x + 0.7, y: y + 0.5, w: 5.3, h: 0.9, fontSize: 15, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
});
card(s, M + 6.2, 4.85, 5.9, 1.4, C.background2);
s.addText([{ text: "Hurricane Beryl, 8 July 2024: ", options: { bold: true } }, { text: "power outages cut SO2, PM10, CO and pressure for up to 62 hours. Those windows are dropped, not filled." }],
  { x: M + 6.45, y: 4.95, w: 5.4, h: 1.2, fontSize: 15, color: C.text1, isTextBox: true, margin: 0, valign: "middle" });
s.addNotes("Four independent reviews tested each rule against the raw data before I locked it in. Two of my first ideas changed: I wanted to set negatives to zero, but EPA says not to; and filling must happen per monitor before taking the max, otherwise one missing monitor drops the county value.");

// ---------- 6. target ----------
pres.addSection({ title: "Target" });
s = content("The target reproduces EPA's official daily AQI", "Target");
stat(s, M, 1.6, 3.6, "0.79", "average gap to EPA's official daily AQI (655 days)", C.accent1);
stat(s, M + 4.0, 1.6, 3.6, "99 %", "of days in the same EPA category", C.accent3);
stat(s, M + 8.0, 1.6, 3.6, "84 %", "of days exactly equal", C.accent2);
s.addText("Hourly AQI proxy: 24-h average PM2.5/PM10, 8-h O3 and CO, 1-h NO2 and SO2; each monitor averaged first, then the county max; EPA 2024 breakpoints.",
  { x: M, y: 3.45, w: W - 2 * M, h: 0.7, fontSize: 15, color: C.text2, isTextBox: true, margin: 0 });
const opt = [
  [{ text: "Target option", options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 } } }, { text: "Bias vs. official", options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 } } }, { text: "Same category", options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 } } }],
  ["Raw hourly values in the tables", "+41", "44 %"],
  ["NowCast (what apps show)", "+25", "63 %"],
  [{ text: "Rolling averages (chosen)", options: { bold: true, color: HEX.accent1 } }, { text: "−0.8", options: { bold: true, color: HEX.accent1 } }, { text: "99 %", options: { bold: true, color: HEX.accent1 } }],
];
s.addTable(opt, { x: M, y: 4.3, w: 8.2, colW: [4.2, 2.0, 2.0], fontSize: 15, color: HEX.dk1, border: { type: "solid", pt: 0.5, color: "D5DBDF" }, rowH: 0.48, fontFace: "Calibri" });
s.addText("EPA says hourly data alone isn't an official AQI, so this is labelled a proxy. It is checked against EPA's daily_aqi_by_county file.",
  { x: M + 8.6, y: 4.3, w: W - 2 * M - 8.6, h: 1.9, fontSize: 14, italic: true, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
s.addNotes("Three target definitions were compared side by side. Rolling averages, done the EPA way (average each monitor, then take the max), reproduce the official daily AQI within 0.8 points. 30 unit tests check the AQI code against EPA's worked examples.");

// ---------- 7. distribution ----------
s = content("Houston's AQI is mostly a PM2.5 story", "Target");
s.addChart(pres.charts.BAR, [{ name: "% of hours", labels: ["Good", "Moderate", "Unhealthy for sensitive", "Unhealthy"], values: [16.1, 80.2, 2.9, 0.7] }], {
  x: M, y: 1.4, w: 6.0, h: 4.6, barDir: "col", showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelColor: HEX.dk2, dataLabelFormatCode: "0.0",
  chartColors: ["3E9B4F", "E0B400", "E07B24", "C0392B"], valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
  showTitle: true, title: "AQI category, share of hours", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt", ...chartText,
});
s.addChart(pres.charts.BAR, [{ name: "% of hours", labels: ["PM2.5", "O3", "NO2"], values: [90.4, 9.4, 0.2] }], {
  x: M + 6.4, y: 1.4, w: 5.7, h: 2.6, barDir: "bar", catAxisOrientation: "maxMin", showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelColor: HEX.dk2, dataLabelFormatCode: "0.0",
  chartColors: ["2E7D8C"], valAxisHidden: true, valAxisMaxVal: 110, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
  showTitle: true, title: "Pollutant that sets the AQI, share of hours", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt", ...chartText,
});
card(s, M + 6.4, 4.3, 5.7, 1.9);
s.addText([{ text: "Watch out: ", options: { bold: true } }, { text: "always guessing \"Moderate\" is already right 83 % of the time in the test period, so category accuracy is always shown next to that number." }],
  { x: M + 6.65, y: 4.4, w: 5.2, h: 1.7, fontSize: 15, color: C.text1, isTextBox: true, margin: 0, valign: "middle" });
s.addNotes("80 % of hours are Moderate and PM2.5 sets the AQI 90 % of the time; ozone takes over on summer afternoons. That imbalance is why plain category accuracy flatters any model.");

// ---------- 8. split ----------
pres.addSection({ title: "Method" });
s = content("Split by time, never shuffled", "Method");
const seg = [["Train", "16 Mar 2023 – 30 Jun 2024", "10,948 examples", 15.5, C.accent2], ["Validation", "Jul – Sep 2024", "1,998 examples", 3, C.accent4], ["Test", "Oct – Dec 2024", "2,085 examples", 3, C.accent1]];
const total = 21.5, tw = W - 2 * M;
let tx = M;
seg.forEach(([n, d, k, months, col]) => {
  const w = tw * months / total;
  s.addShape(pres.shapes.RECTANGLE, { x: tx, y: 1.7, w: w - 0.05, h: 0.7, fill: { color: col }, line: { type: "none" } });
  s.addText(n, { x: tx, y: 1.7, w: w - 0.05, h: 0.7, fontSize: 16, bold: true, color: C.background1, align: "center", valign: "middle", isTextBox: true, margin: 0 });
  s.addText([{ text: d, options: { breakLine: true, bold: true } }, { text: k }], { x: tx, y: 2.5, w: w - 0.1, h: 0.8, fontSize: 13, color: C.text1, isTextBox: true, margin: 0, valign: "top", align: n === "Train" ? "left" : "left" });
  tx += w;
});
bullets(s, ["No shuffling: the model never sees hours after the ones it is tested on",
  "An example's whole 72-hour stretch stays inside one split, so no hour is shared",
  "Validation picks the epoch to stop at; the test quarter is evaluated once, at the end",
  "Inputs and target standardised with training means and standard deviations only"], M, 3.7, 7.2, 3.0, 16);
card(s, M + 7.6, 3.7, W - 2 * M - 7.6, 2.6);
s.addText([{ text: "Why not 5-fold or leave-one-out? ", options: { bold: true } }, { text: "Neighbouring hours are nearly identical, so shuffled folds train on the future and inflate scores." }],
  { x: M + 7.85, y: 3.85, w: W - 2 * M - 8.1, h: 2.3, fontSize: 15, color: C.text1, isTextBox: true, margin: 0, valign: "middle" });
s.addNotes("Whole quarters make the seasons explicit: validation is summer, the hardest period; test is October to December, mostly PM2.5. Walk-forward cross-validation is future work.");

// ---------- 9. models ----------
s = content("Six models, evaluated on exactly the same windows", "Method");
const base = [["Persistence", "repeat the last AQI for all 24 hours"], ["Climatology", "the average training AQI"], ["Ridge regression", "all 48 × 25 = 1,200 numbers → 24 outputs"]];
s.addText("Baselines", { x: M, y: 1.45, w: 5.4, h: 0.5, fontSize: 20, bold: true, color: C.accent6, isTextBox: true, margin: 0 });
base.forEach(([h, d], i) => {
  card(s, M, 2.05 + i * 1.3, 5.4, 1.1);
  s.addText([{ text: h, options: { bold: true, breakLine: true, fontSize: 17 } }, { text: d, options: { fontSize: 14, color: HEX.dk2 } }], { x: M + 0.25, y: 2.1 + i * 1.3, w: 5.0, h: 1.0, color: C.text1, isTextBox: true, margin: 0, valign: "middle" });
});
s.addText("Recurrent networks (PyTorch)", { x: M + 6.0, y: 1.45, w: 6.1, h: 0.5, fontSize: 20, bold: true, color: C.accent2, isTextBox: true, margin: 0 });
const flow = [["48 h × 25", "scaled inputs"], ["RNN / LSTM / GRU", "64 hidden units"], ["Linear head", "last hidden state"], ["24 forecasts", "t+1 … t+24"]];
flow.forEach(([h, d], i) => {
  const x = M + 6.0 + i * 1.55;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.05, w: 1.4, h: 1.5, rectRadius: 0.1, fill: { color: i === 1 ? C.accent2 : C.background2 }, line: { type: "none" } });
  s.addText([{ text: h, options: { bold: true, breakLine: true, fontSize: 13 } }, { text: d, options: { fontSize: 11 } }], { x: x + 0.05, y: 2.05, w: 1.3, h: 1.5, color: i === 1 ? C.background1 : C.text1, align: "center", valign: "middle", isTextBox: true, margin: 0 });
});
bullets(s, ["Adam, learning rate 0.001, batch 128, MSE loss", "Early stopping: patience 10 epochs on validation loss; keep the best weights",
  "Gradient clipping at 1.0 (recurrent nets can explode)", "Same class for all three: only the recurrent layer changes", `Each trained ${nSeeds > 1 ? nSeeds + " times (seeds 0–" + (nSeeds - 1) + "), results averaged" : "once"}`], M + 6.0, 3.85, 6.1, 2.8, 15);
s.addNotes("The three recurrent models share one PyTorch class; only the recurrent layer differs. The LSTM adds a cell state with gates; the GRU is a lighter gated version; the plain RNN has neither and forgets quickly.");

// ---------- 10. results chart ----------
pres.addSection({ title: "Results" });
s = content("Test error by forecast horizon (Oct – Dec 2024)", "Results");
const SERIES_COLORS = { persistence: "7F8C8D", climatology: "B8C2C8", linear: "2C3E50", rnn: "E0B400", lstm: "E07B24", gru: "2E7D8C" };
s.addChart(pres.charts.LINE, MODELS.map(m => ({ name: LABEL[m], labels: Array.from({ length: 24 }, (_, i) => String(i + 1)), values: Array.from({ length: 24 }, (_, i) => at(m, i + 1, "mae")) })), {
  x: M, y: 1.35, w: 8.4, h: 5.45, chartColors: MODELS.map(m => SERIES_COLORS[m]), lineSize: 2, lineDataSymbol: "none",
  showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: "+mn-lt", legendColor: HEX.dk2,
  valGridLine: { color: "D5DBDF", size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0,
  showValAxisTitle: true, valAxisTitle: "MAE (AQI points)", valAxisTitleFontSize: 12, valAxisTitleColor: HEX.dk2, valAxisTitleFontFace: "+mn-lt",
  showCatAxisTitle: true, catAxisTitle: "Hours ahead", catAxisTitleFontSize: 12, catAxisTitleColor: HEX.dk2, catAxisTitleFontFace: "+mn-lt", ...chartText,
});
const p24 = at("persistence", 24, "mae"), l24 = at("linear", 24, "mae"), c24 = at("climatology", 24, "mae");
const learned = MODELS.filter(m => !["persistence", "climatology"].includes(m));
const bestAt = (h, pool) => pool.reduce((a, b) => (at(a, h, "mae") <= at(b, h, "mae") ? a : b));
const beatPersist = Array.from({ length: 24 }, (_, i) => i + 1).find(h => at(bestAt(h, learned), h, "mae") < at("persistence", h, "mae"));
const rnnWins = bestRnn24 ? Array.from({ length: 24 }, (_, i) => i + 1).filter(h => at(bestAt(h, recurrent), h, "mae") < at("linear", h, "mae")) : [];
const span = (hs) => {
  if (!hs.length) return "no horizon";
  const parts = []; let a = hs[0], b = hs[0];
  for (const h of hs.slice(1).concat([null])) {
    if (h === b + 1) { b = h; continue; }
    parts.push(a === b ? `${a}` : `${a}–${b}`); if (h !== null) { a = h; b = h; }
  }
  return parts.join(", ") + " h";
};
const take = [
  `1 h ahead: persistence is best (${at("persistence", 1, "mae").toFixed(1)}): the 24-h averages barely move in an hour`,
  `From ${beatPersist} h ahead, the best learned model beats persistence`,
  `24 h ahead: ${LABEL[best24]} is best (${at(best24, 24, "mae").toFixed(1)}); persistence ${p24.toFixed(1)}, climatology ${c24.toFixed(1)}`,
];
if (bestRnn24) take.push(`Best recurrent at 24 h: ${LABEL[bestRnn24]}, ${at(bestRnn24, 24, "mae").toFixed(1)}${nSeeds > 1 ? ` on average over ${nSeeds} seeds, range ${range24(bestRnn24)[0].toFixed(1)}–${range24(bestRnn24)[1].toFixed(1)}` : ""}. On average, a recurrent model beats ridge at ${span(rnnWins)} ahead`);
card(s, M + 8.7, 1.45, W - 2 * M - 8.7, 5.25);
s.addText("What the chart shows", { x: M + 8.95, y: 1.6, w: W - 2 * M - 9.2, h: 0.5, fontSize: 17, bold: true, color: C.text1, isTextBox: true, margin: 0 });
bullets(s, take, M + 8.95, 2.15, W - 2 * M - 9.2, 4.4, 14);
s.addNotes("Error grows with the horizon for every model. Short horizons are almost free because the target's averaging window overlaps the inputs: at one hour ahead, 23 of the 24 PM2.5 hours are already known. Skill shows from about 8 hours ahead. Each recurrent line is the average of several training runs with different random starting weights.");

// ---------- 11. results table ----------
s = content("Results at a glance (test set, " + results.find(r => r.model === "persistence").n.toLocaleString("en-US") + " forecasts)", "Results");
const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 }, align: "center" } });
const rows = [[hdr("Model"), hdr("MAE 1 h"), hdr("MAE 6 h"), hdr("MAE 12 h"), hdr(nSeeds > 1 ? `MAE 24 h (${nSeeds}-seed range)` : "MAE 24 h"), hdr("R² 24 h"), hdr("Category 24 h")]];
MODELS.forEach(m => {
  const hi = m === best24 ? { bold: true, color: HEX.accent1 } : {};
  rows.push([{ text: LABEL[m], options: hi }, ...[1, 6, 12].map(h => ({ text: at(m, h, "mae").toFixed(1), options: { ...hi, align: "center" } })),
    { text: at(m, 24, "mae").toFixed(1) + rangeTxt(m), options: { ...hi, align: "center" } },
    { text: at(m, 24, "r2").toFixed(2), options: { ...hi, align: "center" } }, { text: (at(m, 24, "category_accuracy") * 100).toFixed(0) + " %", options: { ...hi, align: "center" } }]);
});
s.addTable(rows, { x: M, y: 1.5, w: W - 2 * M, colW: [2.75, 1.2, 1.2, 1.2, 2.6, 1.3, 1.88], fontSize: 15, color: HEX.dk1, border: { type: "solid", pt: 0.5, color: "D5DBDF" }, rowH: 0.5, fontFace: "Calibri" });
s.addText(`Lower MAE is better. Best at 24 h: ${LABEL[best24]}.${nSeeds > 1 ? ` Recurrent models: average of ${nSeeds} training runs (seeds), range in brackets.` : ""} Always guessing "Moderate" is right 83 % of the time.`,
  { x: M, y: 1.5 + 0.5 * (MODELS.length + 1) + 0.3, w: W - 2 * M, h: 0.8, fontSize: 14, italic: true, color: C.text2, isTextBox: true, margin: 0 });
s.addNotes("Every model is scored on the same 2,085 test windows. Category accuracy looks high for everyone because most hours are Moderate; compare against the 83 % majority baseline.");

// ---------- 11b. season flip ----------
if (bestRnn24) {
  const learnedNoP = MODELS.filter(m => !["persistence", "climatology"].includes(m));
  const vBest = learnedNoP.reduce((a, b) => (atVal(a, 24, "mae") <= atVal(b, 24, "mae") ? a : b));
  const tBest = bestAt(24, learnedNoP);
  const rnnWinsBoth = vBest !== "linear" && tBest !== "linear";
  s = content(rnnWinsBoth ? "Recurrent models win in both seasons" : "The ranking depends on the season", "Results");
  const ms = MODELS.filter(m => m !== "climatology");
  s.addChart(pres.charts.BAR, [
    { name: "Validation (Jul–Sep, summer ozone)", labels: ms.map(m => LABEL[m]), values: ms.map(m => atVal(m, 24, "mae")) },
    { name: "Test (Oct–Dec, PM2.5)", labels: ms.map(m => LABEL[m]), values: ms.map(m => at(m, 24, "mae")) },
  ], {
    x: M, y: 1.35, w: 7.8, h: 5.45, barDir: "col", barGapWidthPct: 60, chartColors: ["E0B400", "E07B24"],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelColor: HEX.dk2, dataLabelFormatCode: "0.0",
    valAxisMinVal: 0, valGridLine: { color: "D5DBDF", size: 0.5 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: "+mn-lt", legendColor: HEX.dk2,
    showTitle: true, title: "MAE 24 hours ahead (AQI points, lower is better)", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt", ...chartText,
  });
  const bestVal = vBest;
  card(s, M + 8.1, 1.45, W - 2 * M - 8.1, 5.25);
  s.addText("Reading it", { x: M + 8.35, y: 1.6, w: W - 2 * M - 8.6, h: 0.5, fontSize: 17, bold: true, color: C.text1, isTextBox: true, margin: 0 });
  bullets(s, [
    `Summer: ${LABEL[bestVal]} is best (${atVal(bestVal, 24, "mae").toFixed(1)}) vs. ridge ${atVal("linear", 24, "mae").toFixed(1)}: ${pct(atVal(bestVal, 24, "mae"), atVal("linear", 24, "mae"))} % lower`,
    `Autumn: ${LABEL[tBest]} is best (${at(tBest, 24, "mae").toFixed(1)}) vs. ridge ${l24.toFixed(1)}: ${pct(at(tBest, 24, "mae"), l24)} % lower`,
    "The networks gain most in summer, the season with ozone episodes",
    "Early stopping used the summer quarter; walk-forward validation over all seasons would test this properly",
  ], M + 8.35, 2.15, W - 2 * M - 8.6, 4.4, 14);
  s.addNotes("Validation is summer, July to September, with ozone episodes; test is autumn, October to December, mostly PM2.5. The networks' advantage over ridge is clearly larger in summer. Caveat: early stopping picked the epoch on the summer quarter, so summer is not a fully independent test. With one split per season, walk-forward validation is the proper next step. This matches a known pattern: Zeng et al. (AAAI 2023) found a single linear layer beat transformer models on standard forecasting benchmarks.");
}

// ---------- 12. limitations ----------
s = content("Where the models fall short, and why", "Results");
const lims = [
  ["Short horizons are easy for everyone", "The target averages overlap the inputs (23 of 24 PM hours known at 1 h ahead). Judge skill from ~8 h on."],
  ["One split, no tuning", "Test is one autumn quarter; networks use one untuned setting (64 units, no dropout)."],
  ["The monitor network changes", "Sites start and stop; the county max can shift without the air changing (AQI category changes in < 3 % of hours)."],
  ["One county, one proxy", "A trailing-average AQI proxy, not EPA's official hourly product; results may not transfer to other cities."],
];
lims.forEach(([h, d], i) => {
  const col = i % 2, row = Math.floor(i / 2);
  const x = M + col * 6.15, y = 1.7 + row * 2.45;
  card(s, x, y, 5.95, 2.1);
  circleNum(s, x + 0.25, y + 0.25, i + 1, C.accent1);
  s.addText(h, { x: x + 0.95, y: y + 0.2, w: 4.8, h: 0.6, fontSize: 18, bold: true, color: C.text1, isTextBox: true, margin: 0, valign: "middle" });
  s.addText(d, { x: x + 0.95, y: y + 0.85, w: 4.8, h: 1.3, fontSize: 15, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
});
s.addNotes("These are the honest caveats. The first one is the most important for reading the results chart.");

// ---------- 13. how built ----------
pres.addSection({ title: "Close" });
s = content("How this project was built", "Close");
card(s, M, 1.5, 5.9, 4.3);
s.addText("My work", { x: M + 0.3, y: 1.65, w: 5.3, h: 0.5, fontSize: 20, bold: true, color: C.accent2, isTextBox: true, margin: 0 });
bullets(s, ["Exploratory analysis of the first EPA file", "Every decision: county rule, cleaning rules, target, split dates",
  "Persistence, metrics, ridge regression", "RNN / LSTM / GRU model and the PyTorch training loop", "Interpreting the results"], M + 0.3, 2.25, 5.3, 4.0, 15);
card(s, M + 6.2, 1.5, W - 2 * M - 6.2, 4.3);
s.addText("AI assistance (Claude), disclosed", { x: M + 6.5, y: 1.65, w: 5.4, h: 0.5, fontSize: 20, bold: true, color: C.accent1, isTextBox: true, margin: 0 });
bullets(s, ["Data plumbing: loading, coverage counts, cleaning, AQI function and tests, windowing",
  "Independent validation reviews of every decision, with numbers", "Skeleton files and hints for my code; this slide deck draft",
  "Sources: EPA AirData hourly files; EPA AQI Technical Assistance Document (2024 breakpoints); Zeng et al., AAAI 2023"], M + 6.5, 2.25, 5.4, 4.0, 15);
s.addNotes("The course allows AI use with disclosure. I set the rules for how it was used: it wrote plumbing and reviews; I made the decisions and wrote the forecasting core.");

// ---------- 14. conclusion ----------
s = pres.addSlide({ masterName: "Dark Close", sectionTitle: "Close" });
s.addText("Conclusions and next steps", { placeholder: "title" });
const rb = bestRnn24 ? at(bestRnn24, 24, "mae") : null, rr = bestRnn24 ? range24(bestRnn24) : null;
const seedNote = rr && nSeeds > 1 ? `; over ${nSeeds} seeds it ranges ${rr[0].toFixed(1)}–${rr[1].toFixed(1)}` : "";
const verdict = !bestRnn24 ? "Baselines are in place; recurrent models are next."
  : rr && nSeeds > 1 && rb < l24 ? `Hypothesis supported, narrowly: at 24 h the ${LABEL[bestRnn24]} averages ${rb.toFixed(2)} vs. ridge ${l24.toFixed(2)} (${pct(rb, l24)} % lower) and beats it in ${winsVs(bestRnn24, l24)} of ${nSeeds} training runs`
  : rr && nSeeds > 1 && rr[0] <= l24 ? `No clear winner at 24 h: ${LABEL[bestRnn24]} averages ${rb.toFixed(1)} vs. ridge ${l24.toFixed(1)}${seedNote}, so it beats ridge in some training runs and not others`
  : `Hypothesis not supported on the test quarter: ridge regression beats every recurrent model at 24 h (${l24.toFixed(1)} vs. ${LABEL[bestRnn24]} ${rb.toFixed(1)}${seedNote})`;
const pts = [
  { text: verdict, options: { bold: true, color: HEX.accent1 } },
  { text: "Ridge is a strong baseline: always compare with one. Zeng et al. (AAAI 2023) found a one-layer linear model beat transformer forecasters", options: { italic: true } },
  { text: `Learned models beat persistence from ${beatPersist} h ahead; at 24 h the best cuts error by ${pct(at(best24, 24, "mae"), p24)} %` },
  ...(nSeeds > 1 ? [(() => { const w = recurrent.reduce((a, b) => (range24(a)[1] - range24(a)[0] >= range24(b)[1] - range24(b)[0] ? a : b)), r = range24(w);
    return { text: `The seed matters: the ${LABEL[w]}'s 24-h error ranged ${r[0].toFixed(1)}–${r[1].toFixed(1)} across ${nSeeds} runs, a wider spread than its gap to ridge` }; })()] : []),
  { text: "Next: walk-forward validation across all seasons; tune the networks (dropout, size); run every county for an AQI map; NowCast target" },
];
s.addText(pts.map((p, i) => ({ text: p.text, options: { ...p.options, bullet: true, breakLine: i < pts.length - 1 } })), { placeholder: "body", paraSpaceAfter: 14 });
s.addNotes("Close by restating the goal: a model that forecasts Houston's AQI a day ahead more accurately than simple methods, and a clear picture of where it still fails.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT, "models:", MODELS.join(","));
})();
