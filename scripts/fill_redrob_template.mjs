import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, PresentationFile } from "@oai/artifact-tool";

const projectRoot = process.env.PROJECT_ROOT || process.cwd();
const tmpDir =
  process.env.TEMPLATE_TMP_DIR ||
  "/var/folders/t9/wskpthps5s9bh63s9wpjkxz40000gn/T/codex-presentations/manual-redrob/fill-template/tmp";
const starterPptx = process.env.STARTER_PPTX || path.join(tmpDir, "template-starter.pptx");
const outDir = path.join(projectRoot, "outputs");
const previewDir = path.join(tmpDir, "filled-preview");
const layoutDir = path.join(tmpDir, "filled-layout");
const finalPptx = path.join(outDir, "redrob_idea_submission_filled.pptx");

const slideCopy = [
  {
    title: "Team Name : Redrob Wild Ranker",
    body: "Problem Statement : Rank 100,000 candidate profiles for Redrob's Senior AI Engineer founding-team JD using evidence beyond keyword matching.",
    leader: "Team Leader Name : Ishan",
  },
  {
    title: "Solution Overview",
    body:
      "A deterministic recruiter-style ranker that reads the full profile: career history, titles, skills, education, and Redrob platform signals.\nIt rewards shipped retrieval/ranking/search systems, production ML judgment, product-company ownership, India/logistics fit, and real availability.\nThe differentiator: AI keywords are not enough. A candidate with RAG/Pinecone in skills but no matching work history is down-ranked; a plain-language search engineer with production ranking evidence is lifted.",
  },
  {
    title: "JD Understanding & Candidate Evaluation",
    body:
      "The JD asks for a senior hands-on builder, not a research-only or prompt-wrapper profile.\nKey requirements extracted: production embeddings/retrieval, vector or hybrid search, ranking evaluation, strong Python, LLM/fine-tuning exposure, and ability to ship fast with product teams.\nMost important candidate signals: career-history proof, current and past AI/search titles, trusted skill depth, 5-9-ish years of experience, product-company context, India or relocation fit, recent activity, response rate, notice period, and recruiter saves.",
  },
  {
    title: "Ranking Methodology",
    body:
      "The scoring model blends six evidence groups.\n1. Role evidence: current and historical AI/search titles plus career descriptions.\n2. Technical depth: trusted skills weighted by proficiency, duration, endorsements, and assessments.\n3. Production proof: retrieval, ranking, NDCG/MRR, A/B tests, latency, index refresh, and monitoring language.\n4. Seniority and context: 5-9 year fit, hands-on coding, and product-company ownership.\n5. Logistics: India, Pune/Noida or tier-1 cities, relocation, hybrid/onsite fit.\n6. Availability: last active date, open-to-work, response rate, notice period, and interview completion.",
  },
  {
    title: "Explainability & Data Validation",
    body:
      "Every CSV row includes a concise reason tied to candidate facts: title, years, location, specific search/ranking evidence, top trusted skills, response rate, and notice period.\nTo avoid hallucinations, reasons are generated only from parsed profile fields and Redrob signals. No LLM calls are used during ranking or explanation.\nRisk controls down-rank unsupported AI skill lists, non-AI current roles, consulting-only histories, research-only patterns, stale profiles, invalid salary ranges, impossible expert-skill durations, and experience mismatches.",
  },
  {
    title: "End-to-End Workflow",
    body:
      "1. Read the job description and translate it into recruiter-facing evidence criteria.\n2. Stream candidates.jsonl and normalize profile, career, skills, education, and Redrob signals.\n3. Extract role, skill, production, company, logistics, behavior, and risk features.\n4. Score each candidate with deterministic weights and penalties.\n5. Sort by score with candidate_id as deterministic tie-breaker.\n6. Write exactly 100 ranked rows with score and grounded reasoning.\n7. Validate with the official challenge validator.",
  },
  {
    title: "System Architecture",
    body:
      "Input layer: candidates.jsonl plus the fixed Senior AI Engineer JD interpretation.\nFeature layer: standard-library Python extractors for titles, career phrases, trusted skills, behavioral signals, logistics, company context, and profile consistency.\nScoring layer: transparent weighted evidence model with a penalty layer for traps and honeypots.\nOutput layer: reproducible CSV writer that emits candidate_id, rank, score, and reasoning. The ranking step is CPU-only, offline, deterministic, and dependency-light.",
  },
  {
    title: "Results & Performance",
    body:
      "The final output file is valid against the provided validator: 100 rows, unique ranks, unique candidate IDs, and monotonically non-increasing scores.\nTop-100 composition is concentrated in the intended talent pool: 97 India-based candidates and no non-AI business-function current titles.\nTop titles include Recommendation Systems Engineer, Applied ML Engineer, Search Engineer, Machine Learning Engineer, AI Engineer, Senior Data Scientist, and NLP Engineer.\nRuntime on the full 100K candidate file is about 20 seconds locally on CPU, with no network and no GPU.",
  },
  {
    title: "Technologies Used",
    body:
      "Python standard library: JSONL loading, feature extraction, scoring, CSV writing, and reproducible CLI.\nNo hosted LLMs, no external APIs, no GPU, no model download, and no vector database dependency during ranking.\nArtifact tooling: generated the deck and PDF deliverables after the ranking output was produced.\nWhy this stack: the challenge rewards production practicality. The implementation is fast, auditable, deterministic, and easy to defend in code reproduction.",
  },
  {
    title: "Submission Assets",
    body:
      "GitHub repo contents: rank.py, src/redrob_ranker scoring package, README, submission metadata, deck source, and generated deliverables.\nRanked output: outputs/team_redrob_wild.csv\nMethodology deck: outputs/redrob_idea_submission_filled.pptx\nPDF deck for upload: outputs/redrob_idea_submission_filled.pdf\nReproduce command: python3 rank.py --candidates ./candidates.jsonl --out ./submission.csv",
  },
];

async function main() {
  await fs.mkdir(outDir, { recursive: true });
  await fs.mkdir(previewDir, { recursive: true });
  await fs.mkdir(layoutDir, { recursive: true });

  const presentation = await PresentationFile.importPptx(await FileBlob.load(starterPptx));

  for (let i = 0; i < 10; i++) {
    const slide = presentation.slides.items[i];
    const shapes = slide.shapes.items;
    if (i === 0) {
      shapes[0].text = slideCopy[i].title;
      shapes[1].text = slideCopy[i].body;
      shapes[2].text = slideCopy[i].leader;
    } else {
      shapes[0].text = slideCopy[i].title;
      shapes[1].text = slideCopy[i].body;
    }
  }

  for (const [index, slide] of presentation.slides.items.entries()) {
    const stem = `filled-slide-${String(index + 1).padStart(2, "0")}`;
    const png = await presentation.export({ slide, format: "png", scale: 1 });
    await writeBlob(path.join(previewDir, `${stem}.png`), png);
    const layout = await slide.export({ format: "layout" });
    await fs.writeFile(path.join(layoutDir, `${stem}.layout.json`), await layout.text());
  }
  const montage = await presentation.export({ format: "webp", montage: true, scale: 1 });
  await writeBlob(path.join(previewDir, "filled-montage.webp"), montage);

  const pptx = await PresentationFile.exportPptx(presentation);
  await pptx.save(finalPptx);
  console.log(finalPptx);
}

async function writeBlob(filePath, blob) {
  await fs.writeFile(filePath, new Uint8Array(await blob.arrayBuffer()));
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
