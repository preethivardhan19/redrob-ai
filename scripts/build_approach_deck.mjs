import fs from "node:fs/promises";
import path from "node:path";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const root = process.cwd();
const outDir = path.join(root, "outputs");
const qaDir = path.join(root, "tmp", "presentations", "redrob_ranker", "qa");
const finalPptx = path.join(outDir, "redrob_ranker_approach.pptx");

async function writeBlob(filePath, blob) {
  await fs.writeFile(filePath, new Uint8Array(await blob.arrayBuffer()));
}

function addText(slide, name, text, position, style = {}) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    name,
    position,
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = text;
  shape.text.style = {
    fontFace: "Aptos",
    fontSize: 20,
    color: "slate-800",
    ...style,
  };
  return shape;
}

function addRule(slide, x, y, width, fill = "teal-500") {
  slide.shapes.add({
    geometry: "rect",
    name: "accent-rule",
    position: { left: x, top: y, width, height: 6 },
    fill,
    line: { style: "solid", fill, width: 0 },
  });
}

function bulletBlock(slide, items, left, top, width, color = "slate-700") {
  items.forEach((item, index) => {
    addText(
      slide,
      `bullet-${index + 1}`,
      `- ${item}`,
      { left, top: top + index * 48, width, height: 42 },
      { fontSize: 21, color }
    );
  });
}

function metric(slide, value, label, left, top, fill = "white") {
  const dark = fill !== "white";
  slide.shapes.add({
    geometry: "roundRect",
    name: `metric-${label}`,
    position: { left, top, width: 240, height: 122 },
    fill,
    line: { style: "solid", fill: "slate-200", width: 1 },
    borderRadius: "rounded-lg",
  });
  addText(slide, `metric-value-${label}`, value, { left: left + 24, top: top + 18, width: 190, height: 48 }, {
    fontSize: 38,
    bold: true,
    color: dark ? "white" : "slate-950",
  });
  addText(slide, `metric-label-${label}`, label, { left: left + 24, top: top + 72, width: 190, height: 34 }, {
    fontSize: 17,
    color: dark ? "slate-200" : "slate-600",
  });
}

function baseSlide(presentation, section, title) {
  const slide = presentation.slides.add();
  slide.background.fill = "slate-50";
  addText(slide, "section", section.toUpperCase(), { left: 72, top: 46, width: 440, height: 30 }, {
    fontSize: 14,
    bold: true,
    color: "teal-700",
  });
  addText(slide, "title", title, { left: 72, top: 82, width: 900, height: 58 }, {
    fontSize: 38,
    bold: true,
    color: "slate-950",
  });
  addRule(slide, 72, 154, 120);
  addText(slide, "footer", "Redrob Data & AI Challenge | H2S", { left: 72, top: 666, width: 420, height: 22 }, {
    fontSize: 13,
    color: "slate-500",
  });
  return slide;
}

async function main() {
  await fs.mkdir(outDir, { recursive: true });
  await fs.mkdir(qaDir, { recursive: true });

  const presentation = Presentation.create({
    slideSize: { width: 1280, height: 720 },
  });

  {
    const slide = presentation.slides.add();
    slide.background.fill = "slate-950";
    addText(slide, "eyebrow", "REDROB INTELLIGENT CANDIDATE DISCOVERY", { left: 80, top: 70, width: 720, height: 32 }, {
      fontSize: 16,
      bold: true,
      color: "teal-300",
    });
    addText(slide, "hero-title", "Recruiter-grade AI candidate ranking", { left: 80, top: 148, width: 840, height: 148 }, {
      fontSize: 56,
      bold: true,
      color: "white",
    });
    addText(slide, "hero-subtitle", "A deterministic, CPU-only ranker that reads career evidence, product context, behavioral signals, and trap risk before producing a trusted top-100 shortlist.", { left: 82, top: 326, width: 800, height: 92 }, {
      fontSize: 24,
      color: "slate-200",
    });
    metric(slide, "100k", "candidate pool", 82, 488, "slate-900");
    metric(slide, "100", "ranked shortlist", 352, 488, "slate-900");
    metric(slide, "< 5 min", "CPU-only target", 622, 488, "slate-900");
    addText(slide, "team", "Team H2S", { left: 1020, top: 638, width: 160, height: 26 }, {
      fontSize: 18,
      bold: true,
      color: "teal-200",
    });
  }

  {
    const slide = baseSlide(presentation, "Problem framing", "The JD is not a keyword checklist");
    addText(slide, "core-line", "The role asks for a founding Senior AI Engineer who can ship ranking and retrieval systems, evaluate them rigorously, and work with recruiter product workflows.", { left: 72, top: 190, width: 1030, height: 76 }, {
      fontSize: 25,
      color: "slate-800",
    });
    bulletBlock(slide, [
      "Strong positive evidence: production retrieval, ranking, search, recommendations, embeddings, evaluation, and A/B tests.",
      "Negative evidence: non-technical roles with AI keywords, pure research-only profiles, service-only histories, stale or unresponsive candidates.",
      "The scoring goal is precision at the top, because NDCG@10 carries the most weight."
    ], 94, 318, 1010);
  }

  {
    const slide = baseSlide(presentation, "Architecture", "Streaming ranker with explainable feature families");
    const boxes = [
      ["Profile parser", "title, summary, experience, location"],
      ["Career evidence", "IR/ranking terms in actual work history"],
      ["Skill quality", "proficiency, duration, endorsements, assessments"],
      ["Behavioral layer", "open-to-work, recency, response, notice"],
      ["Risk layer", "honeypot-like and JD-mismatch penalties"],
      ["CSV writer", "top 100, sorted scores, grounded reasons"],
    ];
    boxes.forEach(([head, body], index) => {
      const col = index % 3;
      const row = Math.floor(index / 3);
      const left = 86 + col * 372;
      const top = 210 + row * 160;
      slide.shapes.add({
        geometry: "roundRect",
        name: `arch-${index}`,
        position: { left, top, width: 318, height: 116 },
        fill: "white",
        line: { style: "solid", fill: "slate-200", width: 1 },
        borderRadius: "rounded-lg",
      });
      addText(slide, `arch-head-${index}`, head, { left: left + 22, top: top + 18, width: 274, height: 30 }, {
        fontSize: 23,
        bold: true,
        color: "slate-950",
      });
      addText(slide, `arch-body-${index}`, body, { left: left + 22, top: top + 58, width: 274, height: 38 }, {
        fontSize: 17,
        color: "slate-600",
      });
    });
  }

  {
    const slide = baseSlide(presentation, "Scoring", "What the model rewards and penalizes");
    slide.charts.add("bar", {
      position: { left: 84, top: 202, width: 720, height: 370 },
      categories: ["Career", "Skills", "Title", "Behavior", "Experience", "Company", "Location"],
      series: [{ name: "Weight", values: [24, 16, 16, 14, 10, 10, 6], fill: "teal-600" }],
      hasLegend: false,
      dataLabels: { showValue: true, position: "outEnd" },
      yAxis: {
        majorGridlines: { style: "solid", fill: "slate-200", width: 1 },
      },
    });
    addText(slide, "risk-callout", "Risk penalties are applied after positive fit scoring. They catch keyword stuffing, impossible expert-skill durations, stale profiles, low response, and service-only histories.", { left: 852, top: 230, width: 312, height: 190 }, {
      fontSize: 22,
      color: "slate-800",
    });
    addText(slide, "risk-emphasis", "This keeps the top ranks recruiter-practical, not just semantically similar.", { left: 852, top: 448, width: 320, height: 86 }, {
      fontSize: 25,
      bold: true,
      color: "teal-700",
    });
  }

  {
    const slide = baseSlide(presentation, "Output quality", "Reasoning is generated from scored evidence");
    addText(slide, "reason-example-label", "Example reasoning pattern", { left: 86, top: 205, width: 360, height: 36 }, {
      fontSize: 24,
      bold: true,
      color: "slate-950",
    });
    addText(slide, "reason-example", "Senior Machine Learning Engineer with 7.2 yrs in Noida; career evidence in ranking, retrieval, and product search; skills include Weaviate, Recommendation Systems, Pinecone, and Information Retrieval. Good availability signals: open-to-work, 15-day notice, response rate 0.61.", { left: 86, top: 262, width: 1040, height: 138 }, {
      fontSize: 24,
      color: "slate-800",
    });
    bulletBlock(slide, [
      "Specific facts only: title, years, location, skills, signals, and career evidence from the candidate record.",
      "Honest caveats are included for notice period, response rate, and keyword/risk signals.",
      "The same feature evidence drives both ranking and explanation, reducing hallucination risk."
    ], 104, 462, 1000);
  }

  {
    const slide = baseSlide(presentation, "Reproducibility", "Contest-ready operating profile");
    metric(slide, "0", "external API calls", 94, 218);
    metric(slide, "0", "GPU dependency", 364, 218);
    metric(slide, "stdlib", "Python dependencies", 634, 218);
    metric(slide, "valid", "official validator", 904, 218);
    addText(slide, "closing", "The system streams candidates.jsonl, retains only top candidates in memory, emits exactly 100 rows, and sorts scores monotonically. The result is transparent enough to defend in review and fast enough to reproduce in the sandbox.", { left: 94, top: 420, width: 1030, height: 110 }, {
      fontSize: 27,
      color: "slate-800",
    });
  }

  for (const [index, slide] of presentation.slides.items.entries()) {
    const stem = `slide-${String(index + 1).padStart(2, "0")}`;
    await writeBlob(path.join(qaDir, `${stem}.png`), await presentation.export({ slide, format: "png", scale: 1 }));
    const layout = await slide.export({ format: "layout" });
    await fs.writeFile(path.join(qaDir, `${stem}.layout.json`), await layout.text());
  }
  await writeBlob(path.join(qaDir, "deck-montage.webp"), await presentation.export({ format: "webp", montage: true, scale: 1 }));

  const pptx = await PresentationFile.exportPptx(presentation);
  await pptx.save(finalPptx);
  console.log(finalPptx);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
