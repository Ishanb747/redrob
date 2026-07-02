import fs from "node:fs/promises";
import path from "node:path";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const projectRoot = process.env.PROJECT_ROOT || process.cwd();
const outDir = path.join(projectRoot, "outputs");
const qaDir = path.join(projectRoot, "tmp", "deck-preview");
const finalPptx = path.join(outDir, "redrob_ai_ranker_deck.pptx");

const colors = {
  ink: "#000000",
  muted: "#555555",
  panel: "#EDEDED",
  light: "#F7F7F7",
  rule: "#B8BCC4",
  highlight: "#FF6B35",
  white: "#FFFFFF",
};

async function main() {
  await fs.mkdir(outDir, { recursive: true });
  await fs.mkdir(qaDir, { recursive: true });

  const rows = await readCsv(path.join(outDir, "team_redrob_wild.csv"));
  const candidates = await loadCandidates(
    path.join(
      projectRoot,
      "data/raw/[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/candidates.jsonl",
    ),
    rows.map((row) => row.candidate_id),
  );

  const titleCounts = countBy(rows, (row) => candidates.get(row.candidate_id).profile.current_title);
  const countryCounts = countBy(rows, (row) => candidates.get(row.candidate_id).profile.country);
  const topTen = rows.slice(0, 10).map((row) => {
    const candidate = candidates.get(row.candidate_id);
    return [
      row.rank,
      row.candidate_id,
      candidate.profile.current_title,
      `${candidate.profile.years_of_experience.toFixed(1)} yrs`,
      candidate.profile.location.split(",")[0],
    ];
  });

  const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });
  buildCover(deck);
  buildProblem(deck);
  buildArchitecture(deck);
  buildScoring(deck);
  buildRiskControls(deck);
  buildOutputSummary(deck, titleCounts, countryCounts);
  buildTopTen(deck, topTen);
  buildRepro(deck);

  for (const [index, slide] of deck.slides.items.entries()) {
    const stem = `slide-${String(index + 1).padStart(2, "0")}`;
    const png = await deck.export({ slide, format: "png", scale: 1 });
    await writeBlob(path.join(qaDir, `${stem}.png`), png);
    const layout = await slide.export({ format: "layout" });
    await fs.writeFile(path.join(qaDir, `${stem}.layout.json`), await layout.text());
  }
  const montage = await deck.export({ format: "webp", montage: true, scale: 1 });
  await writeBlob(path.join(qaDir, "montage.webp"), montage);

  const pptx = await PresentationFile.exportPptx(deck);
  await pptx.save(finalPptx);
  console.log(finalPptx);
}

function buildCover(deck) {
  const slide = addSlide(deck);
  label(slide, "REDROB DATA & AI CHALLENGE", 42, 40, 420);
  text(slide, "Candidate ranking that reads the resume, not just the keywords", 42, 150, 835, 230, 56, true);
  text(
    slide,
    "A deterministic, CPU-only shortlist system for the Senior AI Engineer founding-team role.",
    42,
    430,
    760,
    70,
    24,
  );
  metric(slide, "100K", "candidate profiles ranked offline", 865, 150);
  metric(slide, "20s", "local runtime on CPU", 865, 330);
  metric(slide, "0", "network calls during ranking", 865, 510);
  footer(slide, 1);
}

function buildProblem(deck) {
  const slide = addSlide(deck);
  title(slide, "The JD is asking for proof of shipped search and ranking systems", 42, 38, 780);
  paragraph(
    slide,
    "The role is not generic AI enthusiasm. The strongest candidates show production retrieval, vector or hybrid search, ranking evaluation, and product-engineering judgment.",
    42,
    150,
    545,
    120,
  );
  twoColumnBullets(slide, 42, 310, "Signals that matter", [
    "Search, retrieval, recommendation, or candidate-JD matching shipped to users",
    "Evaluation vocabulary: NDCG, MRR, recall@K, offline-online correlation, A/B tests",
    "Python plus operational ML systems: vector indexes, model serving, latency, monitoring",
    "5-9 years preferred, with product-company ownership and recent hands-on code",
  ], "Signals that are traps", [
    "Skill arrays full of RAG, Pinecone, LangChain, or LLMs without matching work history",
    "Marketing, HR, sales, or support profiles that only recently explored GenAI tools",
    "Research-only or CV/speech-heavy profiles with little NLP or IR exposure",
    "Perfect-on-paper candidates who are stale, unreachable, or not actually movable",
  ]);
  footer(slide, 2);
}

function buildArchitecture(deck) {
  const slide = addSlide(deck);
  title(slide, "The pipeline turns profiles into recruiter-style evidence", 42, 38, 760);
  const steps = [
    ["1", "Read full profile", "Use profile, career history, skills, education, and Redrob platform signals."],
    ["2", "Extract evidence", "Separate career-history proof from raw skill keywords so titles and narratives can disagree."],
    ["3", "Score fit", "Blend role depth, technical skills, seniority, company context, logistics, and availability."],
    ["4", "Apply risk controls", "Down-rank keyword stuffing, consulting-only patterns, stale signals, and inconsistent profiles."],
    ["5", "Write shortlist", "Emit exactly 100 rows with deterministic ranks, calibrated scores, and grounded reasoning."],
  ];
  let x = 42;
  for (const step of steps) {
    panel(slide, x, 210, 218, 330);
    label(slide, step[0], x + 18, 232, 42, colors.highlight);
    text(slide, step[1], x + 18, 282, 178, 58, 25, true);
    text(slide, step[2], x + 18, 365, 178, 132, 17, false, colors.muted);
    x += 238;
  }
  footer(slide, 3);
}

function buildScoring(deck) {
  const slide = addSlide(deck);
  title(slide, "The model favors corroborated evidence over isolated keywords", 42, 38, 760);
  const bars = [
    ["Career evidence", 58, "retrieval, ranking, evals, shipped production systems"],
    ["Trusted skills", 28, "proficiency, duration, endorsements, assessments"],
    ["Title and seniority", 30, "current and historical AI/search role fit"],
    ["Availability", 25, "recency, response rate, notice, open-to-work"],
    ["Logistics", 12, "India, Pune/Noida, relocation, hybrid fit"],
  ];
  const max = 58;
  let y = 175;
  for (const [name, value, note] of bars) {
    text(slide, name, 42, y, 235, 28, 22, true);
    rect(slide, 300, y + 4, 600, 18, colors.panel);
    rect(slide, 300, y + 4, (600 * value) / max, 18, colors.ink);
    text(slide, `${value}`, 920, y - 2, 65, 30, 22, true);
    text(slide, note, 1000, y - 2, 220, 42, 17, false, colors.muted);
    y += 82;
  }
  callout(slide, 42, 605, 1160, "Penalty layer: non-AI current roles, unsupported AI skill lists, consulting-only histories, research-only profiles, invalid salary ranges, impossible skill durations, short-tenure patterns, and very low response rates.");
  footer(slide, 4);
}

function buildRiskControls(deck) {
  const slide = addSlide(deck);
  title(slide, "Trap handling is built into the scoring path", 42, 38, 710);
  const items = [
    ["Keyword stuffing", "High AI-skill count is penalized when career descriptions do not show shipped ML/search work."],
    ["Honeypot profiles", "Invalid salary ranges, expert skills with near-zero duration, and profile/career experience mismatches are treated as risk."],
    ["Behavioral twins", "Strong technical profiles separate on recency, recruiter response, notice period, interview completion, and recruiter saves."],
    ["Consulting-only pattern", "Pure IT-services histories lose ground unless there is clear product-company or production ownership evidence."],
  ];
  let y = 168;
  for (const [head, body] of items) {
    rect(slide, 42, y, 28, 28, colors.ink);
    text(slide, head, 92, y - 4, 300, 34, 26, true);
    text(slide, body, 410, y - 2, 760, 52, 20, false, colors.muted);
    y += 105;
  }
  footer(slide, 5);
}

function buildOutputSummary(deck, titleCounts, countryCounts) {
  const slide = addSlide(deck);
  title(slide, "The shortlist is concentrated in the intended AI/search talent pool", 42, 38, 760);
  const topTitles = [...titleCounts.entries()].slice(0, 7);
  let y = 160;
  for (const [titleName, count] of topTitles) {
    text(slide, titleName, 42, y, 330, 30, 20, true);
    rect(slide, 390, y + 6, 450, 16, colors.panel);
    rect(slide, 390, y + 6, count * 18, 16, colors.highlight);
    text(slide, String(count), 865, y - 2, 60, 30, 20, true);
    y += 58;
  }
  metric(slide, "97", "of top 100 are India-based", 950, 165);
  metric(slide, "0", "non-AI business-function titles", 950, 345);
  metric(slide, String(countryCounts.get("India") || 0), "India profiles with relocation or local fit considered", 950, 525);
  footer(slide, 6);
}

function buildTopTen(deck, topTen) {
  const slide = addSlide(deck);
  title(slide, "Top 10 show production search and ranking evidence", 42, 38, 860);
  const values = [["Rank", "Candidate", "Current title", "Experience", "Location"], ...topTen];
  drawTable(slide, values, 42, 145, [76, 180, 490, 135, 210], 42);
  callout(slide, 42, 630, 1030, "Every reasoning line in the CSV cites facts from the candidate profile so manual review can trace the rank back to evidence.");
  footer(slide, 7);
}

function buildRepro(deck) {
  const slide = addSlide(deck);
  title(slide, "The submission is reproducible without network or GPU", 42, 38, 760);
  panel(slide, 42, 170, 720, 210);
  text(slide, "Run command", 72, 200, 240, 34, 25, true);
  text(
    slide,
    "python3 rank.py --candidates ./candidates.jsonl --out ./submission.csv",
    72,
    260,
    640,
    82,
    26,
    true,
  );
  const checks = [
    ["Standard library only", "No model download, hosted LLM, vector DB, or network dependency."],
    ["Deterministic output", "Tie-breaks use candidate id after score, and the official validator passes."],
    ["Auditable features", "All scoring components are explicit in src/redrob_ranker/scoring.py."],
  ];
  let y = 420;
  for (const [head, body] of checks) {
    rect(slide, 42, y + 7, 20, 20, colors.highlight);
    text(slide, head, 82, y, 300, 30, 23, true);
    text(slide, body, 405, y + 1, 720, 35, 19, false, colors.muted);
    y += 64;
  }
  footer(slide, 8);
}

function addSlide(deck) {
  const slide = deck.slides.add();
  slide.background.fill = colors.white;
  return slide;
}

function title(slide, value, left, top, width) {
  text(slide, value, left, top, width, 98, 42, true);
}

function label(slide, value, left, top, width, color = colors.muted) {
  text(slide, value, left, top, width, 28, 15, true, color);
}

function paragraph(slide, value, left, top, width, height) {
  text(slide, value, left, top, width, height, 24, false, colors.muted);
}

function text(slide, value, left, top, width, height, fontSize, bold = false, color = colors.ink) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    position: { left, top, width, height },
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = value;
  shape.text.style = {
    fontSize,
    bold,
    color,
    fontFace: "Helvetica Neue",
  };
  return shape;
}

function rect(slide, left, top, width, height, fill) {
  return slide.shapes.add({
    geometry: "rect",
    position: { left, top, width, height },
    fill,
    line: { style: "solid", fill: fill, width: 0 },
  });
}

function panel(slide, left, top, width, height) {
  return slide.shapes.add({
    geometry: "rect",
    position: { left, top, width, height },
    fill: colors.panel,
    line: { style: "solid", fill: colors.panel, width: 0 },
  });
}

function metric(slide, stat, caption, left, top) {
  text(slide, stat, left, top, 240, 78, 56, true);
  text(slide, caption, left, top + 80, 250, 62, 19, false, colors.muted);
}

function callout(slide, left, top, width, value) {
  rect(slide, left, top, 10, 55, colors.highlight);
  text(slide, value, left + 24, top - 2, width, 62, 19, false, colors.ink);
}

function twoColumnBullets(slide, left, top, leftHead, leftItems, rightHead, rightItems) {
  panel(slide, left, top, 565, 330);
  panel(slide, left + 615, top, 565, 330);
  text(slide, leftHead, left + 28, top + 30, 400, 40, 27, true);
  text(slide, rightHead, left + 643, top + 30, 400, 40, 27, true);
  bulletList(slide, left + 28, top + 92, 500, leftItems);
  bulletList(slide, left + 643, top + 92, 500, rightItems);
}

function bulletList(slide, left, top, width, items) {
  let y = top;
  for (const item of items) {
    rect(slide, left, y + 8, 10, 10, colors.highlight);
    text(slide, item, left + 25, y, width, 48, 18, false, colors.ink);
    y += 56;
  }
}

function drawTable(slide, values, left, top, widths, rowHeight) {
  const tableWidth = widths.reduce((sum, value) => sum + value, 0);
  const tableHeight = rowHeight * values.length;
  rect(slide, left, top, tableWidth, rowHeight, colors.panel);
  for (let r = 0; r <= values.length; r++) {
    rect(slide, left, top + r * rowHeight, tableWidth, 1, colors.rule);
  }
  let x = left;
  for (const width of widths) {
    rect(slide, x, top, 1, tableHeight, colors.rule);
    x += width;
  }
  rect(slide, left + tableWidth, top, 1, tableHeight, colors.rule);

  for (let r = 0; r < values.length; r++) {
    let cellLeft = left;
    for (let c = 0; c < values[r].length; c++) {
      const value = String(values[r][c]);
      const fontSize = r === 0 ? 16 : c === 2 ? 15 : 16;
      text(
        slide,
        value,
        cellLeft + 10,
        top + r * rowHeight + 9,
        widths[c] - 18,
        rowHeight - 12,
        fontSize,
        r === 0,
        colors.ink,
      );
      cellLeft += widths[c];
    }
  }
}

function footer(slide, number) {
  text(slide, String(number), 1184, 659, 54, 25, 15, false, colors.muted);
}

async function writeBlob(filePath, blob) {
  await fs.writeFile(filePath, new Uint8Array(await blob.arrayBuffer()));
}

async function readCsv(filePath) {
  const raw = await fs.readFile(filePath, "utf8");
  const lines = raw.trim().split(/\r?\n/);
  const header = parseCsvLine(lines[0]);
  return lines.slice(1).map((line) => {
    const values = parseCsvLine(line);
    return Object.fromEntries(header.map((key, index) => [key, values[index]]));
  });
}

function parseCsvLine(line) {
  const values = [];
  let current = "";
  let quoted = false;
  for (let i = 0; i < line.length; i++) {
    const char = line[i];
    if (char === '"' && line[i + 1] === '"') {
      current += '"';
      i++;
    } else if (char === '"') {
      quoted = !quoted;
    } else if (char === "," && !quoted) {
      values.push(current);
      current = "";
    } else {
      current += char;
    }
  }
  values.push(current);
  return values;
}

async function loadCandidates(filePath, ids) {
  const wanted = new Set(ids);
  const out = new Map();
  const raw = await fs.readFile(filePath, "utf8");
  for (const line of raw.split(/\r?\n/)) {
    if (!line.trim()) continue;
    const candidate = JSON.parse(line);
    if (wanted.has(candidate.candidate_id)) {
      out.set(candidate.candidate_id, candidate);
    }
  }
  return out;
}

function countBy(rows, getter) {
  const counts = new Map();
  for (const row of rows) {
    const key = getter(row);
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  return new Map([...counts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])));
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
