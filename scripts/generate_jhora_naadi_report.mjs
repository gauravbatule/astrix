import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  ZODIAC_SIGNS,
  buildKpTable,
  calculateAscendant,
  calculateHouses,
  calculatePlanets,
  getNakshatra,
  julianDate,
} from "../static/astro.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, "..");

const DASA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"];
const DASA_YEARS = {
  Ketu: 7,
  Venus: 20,
  Sun: 6,
  Moon: 10,
  Mars: 7,
  Rahu: 18,
  Jupiter: 16,
  Saturn: 19,
  Mercury: 17,
};
const NAKSHATRA_SIZE = 13.333333333333334;
const MILLIS_PER_DAY = 24 * 60 * 60 * 1000;
const JHORA_NAKSHATRA_NAME_MAP = {
  Pushya: {
    syllables: ["Hu", "He", "Ho", "Da"],
    names: {
      Hu: ["Huma", "Humaira", "Hunar", "Humaan", "Hunarika"],
      He: ["Hema", "Hemal", "Hemant", "Heena", "Hetal", "Hetvi", "Heer"],
      Ho: ["Homa", "Homi", "Homika", "Hoshita", "Horya", "Hovan"],
      Da: ["Daksh", "Daksha", "Dakshit", "Darsh", "Darika", "Damini", "Darpan", "Darshan"],
    },
  },
  "Purva Bhadrapada": {
    syllables: ["Se", "So", "Da", "Di"],
    names: {
      Se: ["Sejal", "Seema", "Seerat", "Seher", "Sesha", "Sehaj"],
      So: ["Soham", "Sohini", "Sonal", "Sonam", "Soma", "Sohit"],
      Da: ["Daksh", "Dakshina", "Darshil", "Daya", "Damayanti", "Darvesh"],
      Di: ["Diya", "Divya", "Divit", "Diksha", "Disha", "Dipti", "Dinesh"],
    },
  },
  "Uttara Bhadrapada": {
    syllables: ["Du", "Tha", "Jha", "Na"],
    names: {
      Du: ["Durga", "Durvesh", "Dushyant", "Durita", "Dulari", "Durvank"],
      Tha: ["Tharun", "Thanvi", "Thaswin", "Thanuja", "Tharika", "Thanish"],
      Jha: ["Jhansi", "Jhankar", "Jhanvi", "Jharna", "Jhanak", "Jhatesh"],
      Na: ["Naina", "Nakul", "Naman", "Namrata", "Navya", "Nandita", "Nakulraj"],
    },
  },
  Swati: {
    syllables: ["Ru", "Re", "Ro", "Ta"],
    names: {
      Ru: ["Rudra", "Ruhan", "Ruchi", "Rudrika", "Rupesh", "Rutuja", "Rupali"],
      Re: ["Reyansh", "Reva", "Rehaan", "Reet", "Rekha", "Revati", "Reyanshi"],
      Ro: ["Rohan", "Rohini", "Roshan", "Rohit", "Roshni", "Romika", "Ronav"],
      Ta: ["Tanay", "Tanvi", "Tarun", "Tara", "Tanish", "Tanuj", "Tanirika"],
    },
  },
  Ardra: {
    syllables: ["Ku", "Gha", "Na", "Cha"],
    names: {
      Ku: ["Kunal", "Kuhu", "Kushal", "Kumud", "Kuber", "Kushagra", "Kusum"],
      Gha: ["Ghanashyam", "Ghanvi", "Ghanendra", "Ghazal", "Ghanika", "Ghanit"],
      Na: ["Nakul", "Namita", "Navin", "Nandini", "Nakulesh", "Naina", "Namit"],
      Cha: ["Charvi", "Charan", "Chaitra", "Chahat", "Charvik", "Chandni", "Chayan"],
    },
  },
};
const FINGERPRINT_NOTE =
  "Visible print looks whorl-dominant, which traditional fingerprint lore reads as self-driven, private, and focused. This is used only as a soft auxiliary cue.";

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

function normalizeWhitespace(value) {
  return String(value || "")
    .replace(/\s+/g, " ")
    .trim();
}

function decimalHoursToTime(decimalHours) {
  const hours = Math.floor(decimalHours);
  const minuteFloat = (decimalHours - hours) * 60;
  const minutes = Math.floor(minuteFloat);
  const seconds = Math.round((minuteFloat - minutes) * 60);
  const normalizedSeconds = seconds === 60 ? 0 : seconds;
  const carryMinute = seconds === 60 ? 1 : 0;
  const normalizedMinutes = minutes + carryMinute;
  return `${String(hours).padStart(2, "0")}:${String(normalizedMinutes).padStart(2, "0")}:${String(
    normalizedSeconds,
  ).padStart(2, "0")}`;
}

function parseHhMmStyleTimezone(rawValue) {
  const absolute = Math.abs(Number(rawValue));
  const hours = Math.trunc(absolute);
  const remainder = absolute - hours;
  const minuteCandidate = Math.round(remainder * 100);
  if (minuteCandidate >= 0 && minuteCandidate < 60) {
    return hours + minuteCandidate / 60;
  }
  return absolute;
}

function parseJhoraFile(filePath) {
  const lines = fs
    .readFileSync(filePath, "utf8")
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);

  assert(lines.length >= 14, `Unexpected JHora file structure in ${filePath}`);

  const day = Number(lines[0]);
  const month = Number(lines[1]);
  const year = Number(lines[2]);
  const birthTime = decimalHoursToTime(Number(lines[3]));

  const tzFromDecimal = Number(lines[8] || lines[9]);
  const tzSourceHours = Number.isFinite(tzFromDecimal) && Math.abs(tzFromDecimal) <= 14 ? Math.abs(tzFromDecimal) : parseHhMmStyleTimezone(lines[4]);
  const timezoneOffsetMinutes = Math.round(tzSourceHours * 60);

  // Jagannath Hora stores east longitude and east-of-UTC values with a negative sign.
  const latitude = Number(lines[6]);
  const longitude = Math.abs(Number(lines[5]));

  assert(Number.isFinite(day) && Number.isFinite(month) && Number.isFinite(year), "Invalid birth date fields in JHora file");
  assert(Number.isFinite(latitude) && Number.isFinite(longitude), "Invalid coordinate fields in JHora file");

  return {
    birthDate: `${String(year).padStart(4, "0")}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`,
    birthTime,
    timezoneOffsetMinutes,
    latitude,
    longitude,
    place: normalizeWhitespace(lines[12] || "Unknown place"),
    country: normalizeWhitespace(lines[13] || "Unknown country"),
  };
}

function parseCliArgs(argv) {
  const options = {
    jhoraPath: "D:/Untitled.jhd",
    birthDate: null,
    birthTime: null,
  };

  for (let index = 0; index < argv.length; index += 1) {
    const token = argv[index];
    if (token === "--birth-date") {
      options.birthDate = normalizeWhitespace(argv[index + 1] || "");
      index += 1;
      continue;
    }
    if (token === "--birth-time") {
      options.birthTime = normalizeWhitespace(argv[index + 1] || "");
      index += 1;
      continue;
    }
    if (!token.startsWith("--")) {
      options.jhoraPath = token;
    }
  }

  return options;
}

function applyOverrides(parsed, overrides) {
  const result = { ...parsed };
  if (overrides.birthDate) {
    assert(/^\d{4}-\d{2}-\d{2}$/.test(overrides.birthDate), "Birth date override must be YYYY-MM-DD");
    result.birthDate = overrides.birthDate;
  }
  if (overrides.birthTime) {
    assert(/^\d{2}:\d{2}(:\d{2})?$/.test(overrides.birthTime), "Birth time override must be HH:MM or HH:MM:SS");
    result.birthTime = overrides.birthTime.length === 5 ? `${overrides.birthTime}:00` : overrides.birthTime;
  }
  return result;
}

function signLabel(signIndex) {
  return ZODIAC_SIGNS[signIndex] || `Sign ${signIndex}`;
}

function parseCsv(content) {
  const rows = [];
  let row = [];
  let field = "";
  let inQuotes = false;

  for (let i = 0; i < content.length; i += 1) {
    const char = content[i];
    const next = content[i + 1];

    if (char === '"') {
      if (inQuotes && next === '"') {
        field += '"';
        i += 1;
      } else {
        inQuotes = !inQuotes;
      }
      continue;
    }

    if (char === "," && !inQuotes) {
      row.push(field);
      field = "";
      continue;
    }

    if ((char === "\n" || char === "\r") && !inQuotes) {
      if (char === "\r" && next === "\n") {
        i += 1;
      }
      row.push(field);
      if (row.some((value) => value.length > 0)) {
        rows.push(row);
      }
      row = [];
      field = "";
      continue;
    }

    field += char;
  }

  if (field.length > 0 || row.length > 0) {
    row.push(field);
    rows.push(row);
  }

  if (!rows.length) {
    return [];
  }

  const headers = rows[0].map((header) => normalizeWhitespace(header));
  return rows.slice(1).map((columns) => {
    const entry = {};
    headers.forEach((header, index) => {
      entry[header] = normalizeWhitespace(columns[index] || "");
    });
    return entry;
  });
}

function loadCsv(relativePath) {
  const fullPath = path.join(ROOT_DIR, relativePath);
  return parseCsv(fs.readFileSync(fullPath, "utf8"));
}

function buildChart(parsed) {
  const jd = julianDate({ dateString: parsed.birthDate, timeString: parsed.birthTime }, parsed.timezoneOffsetMinutes);
  const planets = calculatePlanets(jd, 4);
  const ascendant = calculateAscendant(jd, parsed.latitude, parsed.longitude, 4);
  const cusps = calculateHouses(ascendant.longitude, 4);
  const kpTable = buildKpTable(planets, cusps, 4).filter((row) => !row.body.startsWith("Cusp"));

  const placements = Object.fromEntries(
    kpTable.map((row) => [
      row.body,
      {
        ...row,
        sign_label: signLabel(row.zodiac_sign),
      },
    ]),
  );

  return {
    jd,
    planets,
    ascendant: {
      ...ascendant,
      sign_label: signLabel(ascendant.zodiac_sign),
    },
    cusps,
    placements,
  };
}

function buildDashaTimeline(moonLongitude, birthDate, reportDate) {
  const nakshatra = getNakshatra(moonLongitude);
  const fraction = (moonLongitude % NAKSHATRA_SIZE) / NAKSHATRA_SIZE;
  const birthLord = nakshatra.lord;
  const balanceYears = (1 - fraction) * DASA_YEARS[birthLord];
  const birthMoment = new Date(`${birthDate}T00:00:00Z`);
  const timeline = [];

  let currentStart = new Date(birthMoment);
  let currentEnd = new Date(birthMoment.getTime() + balanceYears * 365.25 * MILLIS_PER_DAY);
  timeline.push({
    lord: birthLord,
    start: currentStart,
    end: currentEnd,
    balanceYears: Number(balanceYears.toFixed(2)),
    is_balance: true,
  });

  let nextIndex = (DASA_ORDER.indexOf(birthLord) + 1) % DASA_ORDER.length;
  for (let i = 0; i < 12; i += 1) {
    const lord = DASA_ORDER[nextIndex];
    const years = DASA_YEARS[lord];
    currentStart = new Date(currentEnd);
    currentEnd = new Date(currentStart.getTime() + years * 365.25 * MILLIS_PER_DAY);
    timeline.push({
      lord,
      start: currentStart,
      end: currentEnd,
      balanceYears: years,
      is_balance: false,
    });
    nextIndex = (nextIndex + 1) % DASA_ORDER.length;
  }

  const active = timeline.find((item) => reportDate >= item.start && reportDate < item.end) || timeline[timeline.length - 1];
  const next = timeline[timeline.indexOf(active) + 1] || null;
  return { birthLord, balanceYears: Number(balanceYears.toFixed(2)), active, next };
}

function collectConjunctions(placements, nadiRows) {
  const rowsByKey = new Map(
    nadiRows.map((row) => [
      normalizeWhitespace(row.conjunction_key || row["conjunction_key"]).toLowerCase(),
      row,
    ]),
  );
  const bodies = Object.entries(placements);
  const matches = [];

  for (let i = 0; i < bodies.length; i += 1) {
    for (let j = i + 1; j < bodies.length; j += 1) {
      const [aName, aData] = bodies[i];
      const [bName, bData] = bodies[j];
      if (aData.zodiac_sign !== bData.zodiac_sign) {
        continue;
      }
      const rawDiff = Math.abs(aData.longitude - bData.longitude);
      const orb = Math.min(rawDiff, 360 - rawDiff);
      if (orb > 8) {
        continue;
      }

      const key = [aName.toLowerCase(), bName.toLowerCase()].sort().join("_");
      const datasetRow = rowsByKey.get(key);
      if (!datasetRow) {
        continue;
      }

      matches.push({
        key,
        pair: `${aName} + ${bName}`,
        sign: aData.sign_label,
        orb: Number(orb.toFixed(2)),
        interpretation: datasetRow.karaka_interpretation,
        prediction: datasetRow.prediction_hinglish,
      });
    }
  }

  return matches.sort((left, right) => left.orb - right.orb);
}

function collectRuleRows(chart, vedicRows, kpRows, remedyRows) {
  const vedicKeys = ["Moon", "Mercury", "Sun", "Saturn"];
  const vedicNotes = vedicKeys
    .map((body) => {
      const placement = chart.placements[body];
      if (!placement) {
        return null;
      }
      const key = `${body.toLowerCase()}_${placement.sign_label.toLowerCase().replace(/\s+/g, "_")}`;
      const match = vedicRows.find((row) => normalizeWhitespace(row.key_id).toLowerCase() === key);
      if (!match) {
        return null;
      }
      return `${body} in ${placement.sign_label}: ${match.prediction_hinglish}`;
    })
    .filter(Boolean);

  const kpKeys = ["Moon", "Mercury", "Rahu"];
  const kpNotes = kpKeys
    .map((body) => {
      const placement = chart.placements[body];
      if (!placement) {
        return null;
      }
      const match = kpRows.find(
        (row) =>
          normalizeWhitespace(row.planet).toLowerCase() === body.toLowerCase() &&
          normalizeWhitespace(row.star_lord_level_1).toLowerCase() === normalizeWhitespace(placement.nakshatra).toLowerCase(),
      );
      if (!match) {
        return null;
      }
      return `${body} in ${placement.nakshatra}: ${match.prediction_hinglish}`;
    })
    .filter(Boolean);

  const remedyTargets = [
    ["Moon", 5],
    ["Mercury", 10],
    ["Saturn", 2],
  ];
  const remedyNotes = remedyTargets
    .map(([body, house]) => {
      const match = remedyRows.find(
        (row) => normalizeWhitespace(row.planet).toLowerCase() === String(body).toLowerCase() && Number(row.house) === house,
      );
      if (!match) {
        return null;
      }
      return `${body} in House ${house}: ${match.remedy_hinglish}`;
    })
    .filter(Boolean);

  return { vedicNotes, kpNotes, remedyNotes };
}

function buildNamingSection(moonNakshatra, ascNakshatra) {
  const moonConfig = JHORA_NAKSHATRA_NAME_MAP[moonNakshatra.name];
  const ascConfig = JHORA_NAKSHATRA_NAME_MAP[ascNakshatra.name];

  assert(moonConfig, `No naming map configured for ${moonNakshatra.name}`);
  assert(ascConfig, `No naming map configured for ${ascNakshatra.name}`);

  const primarySyllable = moonConfig.syllables[moonNakshatra.pada - 1];
  const primaryNames = moonConfig.names[primarySyllable] || [];

  const groupedNames = moonConfig.syllables.map((syllable) => ({
    syllable,
    names: moonConfig.names[syllable] || [],
  }));

  const ascAlternates = ascConfig.syllables.map((syllable) => ({
    syllable,
    names: ascConfig.names[syllable] || [],
  }));

  return {
    moonNakshatraName: moonNakshatra.name,
    moonPada: moonNakshatra.pada,
    ascNakshatraName: ascNakshatra.name,
    ascPada: ascNakshatra.pada,
    primarySyllable,
    primaryNames,
    groupedNames,
    ascAlternates,
  };
}

function formatDate(date) {
  return date.toISOString().slice(0, 10);
}

function wrapText(text, width = 92) {
  const clean = normalizeWhitespace(text);
  if (!clean) {
    return [""];
  }

  const words = clean.split(" ");
  const lines = [];
  let current = "";

  for (const word of words) {
    const proposal = current ? `${current} ${word}` : word;
    if (proposal.length <= width) {
      current = proposal;
    } else {
      if (current) {
        lines.push(current);
      }
      current = word;
    }
  }

  if (current) {
    lines.push(current);
  }

  return lines;
}

function createReportLines(parsed, chart, dasha, conjunctions, rules, names) {
  const moon = chart.placements.Moon;
  const sun = chart.placements.Sun;
  const mercury = chart.placements.Mercury;
  const reportDate = new Date();

  const lines = [];
  const push = (text = "") => {
    wrapText(text).forEach((line) => lines.push(line));
  };

  push("JHora Naadi Naming Report");
  push(`Generated on ${formatDate(reportDate)}`);
  push("");
  push("Important note: this is a tradition-style, entertainment-oriented report generated from local rules and chart math.");
  push("It does not make a scientific or 99% accuracy claim.");
  push("");
  push("Parsed birth inputs");
  push(`Date: ${parsed.birthDate}`);
  push(`Time: ${parsed.birthTime} IST (UTC+05:30 inferred from JHora sign convention)`);
  push(`Place: ${parsed.place}, ${parsed.country}`);
  push(`Coordinates used: ${parsed.latitude.toFixed(2)} N, ${parsed.longitude.toFixed(2)} E`);
  push("");
  push("Core chart summary");
  push(`Ascendant: ${chart.ascendant.sign_label} ${chart.ascendant.degree_in_sign.toFixed(2)} deg`);
  push(`Moon: ${moon.sign_label} in ${moon.nakshatra} pada ${moon.pada}, House ${moon.house_number}`);
  push(`Sun: ${sun.sign_label} in ${sun.nakshatra}, House ${sun.house_number}`);
  push(`Mercury: ${mercury.sign_label} in ${mercury.nakshatra}, House ${mercury.house_number}`);
  push("");
  push("Current maha dasha window");
  push(`Birth nakshatra lord: ${dasha.birthLord} with ${dasha.balanceYears.toFixed(2)} years balance at birth.`);
  push(`Active maha dasha on ${formatDate(reportDate)}: ${dasha.active.lord} (${formatDate(dasha.active.start)} to ${formatDate(dasha.active.end)})`);
  if (dasha.next) {
    push(`Next maha dasha: ${dasha.next.lord} starting ${formatDate(dasha.next.start)}`);
  }
  push("");
  push("Naadi style observations");
  if (conjunctions.length) {
    conjunctions.slice(0, 3).forEach((item, index) => {
      push(`${index + 1}. ${item.pair} in ${item.sign} with orb ${item.orb.toFixed(2)} deg: ${item.prediction}`);
    });
  } else {
    push("1. No tight same-sign conjunction matched the local Naadi dataset.");
  }
  push("");
  push("Vedic and KP notes from the local knowledge base");
  rules.vedicNotes.forEach((note, index) => push(`${index + 1}. ${note}`));
  rules.kpNotes.forEach((note, index) => push(`${index + 1 + rules.vedicNotes.length}. ${note}`));
  push("");
  push("Traditional remedial cues");
  rules.remedyNotes.forEach((note, index) => push(`${index + 1}. ${note}`));
  push("");
  push("Fingerprint cue");
  push(FINGERPRINT_NOTE);
  push("");
  push("Naming result from Moon nakshatra");
  push(`Janma nakshatra: ${names.moonNakshatraName} pada ${names.moonPada}. Primary starting sound: ${names.primarySyllable}.`);
  push(`Primary candidates: ${names.primaryNames.join(", ")}`);
  push("");
  push(`All ${names.moonNakshatraName}-based syllable families and candidate names`);
  names.groupedNames.forEach((group) => {
    push(`${group.syllable}: ${group.names.join(", ")}`);
  });
  push("");
  push("Alternate family naming set from ascendant nakshatra");
  push(`Ascendant nakshatra: ${names.ascNakshatraName} pada ${names.ascPada}.`);
  names.ascAlternates.forEach((group) => {
    push(`${group.syllable}: ${group.names.join(", ")}`);
  });
  push("");
  push("Interpretation focus");
  push(`${names.moonNakshatraName} in the 5th house usually shifts naming toward individuality, learning, and social movement in expression.`);
  push(`${chart.ascendant.sign_label} rising with Mars in House ${chart.placements.Mars.house_number} supports a sharper and more distinctive sounding name choice.`);
  push(`Because the exact ${names.moonNakshatraName} pada is ${names.moonPada}, the report treats '${names.primarySyllable}' as the sharpest match, while the other syllables remain acceptable family options.`);
  push("");
  push("File assumption");
  push("This report assumes the Jagannath Hora file uses east longitude and east-of-UTC values with a negative sign, which was converted before calculation.");

  return lines;
}

function escapePdfText(text) {
  return String(text)
    .replace(/\\/g, "\\\\")
    .replace(/\(/g, "\\(")
    .replace(/\)/g, "\\)");
}

function buildPdf(lines, outputPath) {
  const pageWidth = 612;
  const pageHeight = 792;
  const marginLeft = 42;
  const top = 760;
  const lineHeight = 14;
  const maxLinesPerPage = 48;
  const pages = [];

  for (let i = 0; i < lines.length; i += maxLinesPerPage) {
    pages.push(lines.slice(i, i + maxLinesPerPage));
  }

  const objects = [];
  const addObject = (body) => {
    objects.push(body);
    return objects.length;
  };

  const fontId = addObject("<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>");
  const contentIds = [];
  const pageIds = [];

  pages.forEach((pageLines) => {
    const commands = ["BT", `/F${fontId} 10 Tf`, `${lineHeight} TL`, `${marginLeft} ${top} Td`];
    pageLines.forEach((line, index) => {
      if (index > 0) {
        commands.push("T*");
      }
      commands.push(`(${escapePdfText(line)}) Tj`);
    });
    commands.push("ET");

    const stream = commands.join("\n");
    const contentId = addObject(`<< /Length ${Buffer.byteLength(stream, "utf8")} >>\nstream\n${stream}\nendstream`);
    contentIds.push(contentId);
    pageIds.push(addObject("__PAGE_PLACEHOLDER__"));
  });

  const pagesId = addObject("__PAGES_PLACEHOLDER__");
  const catalogId = addObject(`<< /Type /Catalog /Pages ${pagesId} 0 R >>`);

  pageIds.forEach((pageId, index) => {
    objects[pageId - 1] =
      `<< /Type /Page /Parent ${pagesId} 0 R /MediaBox [0 0 ${pageWidth} ${pageHeight}] ` +
      `/Resources << /Font << /F${fontId} ${fontId} 0 R >> >> /Contents ${contentIds[index]} 0 R >>`;
  });

  objects[pagesId - 1] = `<< /Type /Pages /Kids [${pageIds.map((id) => `${id} 0 R`).join(" ")}] /Count ${pageIds.length} >>`;

  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  objects.forEach((body, index) => {
    offsets.push(Buffer.byteLength(pdf, "utf8"));
    pdf += `${index + 1} 0 obj\n${body}\nendobj\n`;
  });

  const xrefOffset = Buffer.byteLength(pdf, "utf8");
  pdf += `xref\n0 ${objects.length + 1}\n`;
  pdf += "0000000000 65535 f \n";
  offsets.slice(1).forEach((offset) => {
    pdf += `${String(offset).padStart(10, "0")} 00000 n \n`;
  });
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root ${catalogId} 0 R >>\nstartxref\n${xrefOffset}\n%%EOF`;

  fs.writeFileSync(outputPath, pdf, "binary");
}

function main() {
  const cli = parseCliArgs(process.argv.slice(2));
  const outputDir = path.join(ROOT_DIR, "reports");
  const outputPath = path.join(outputDir, "jhora_naadi_name_report.pdf");

  fs.mkdirSync(outputDir, { recursive: true });

  const parsed = applyOverrides(parseJhoraFile(cli.jhoraPath), cli);
  const chart = buildChart(parsed);

  const vedicRows = loadCsv("data/vedic_parashara.csv");
  const kpRows = loadCsv("data/kp_significators.csv");
  const nadiRows = loadCsv("data/nadi_conjunctions.csv");
  const remedyRows = loadCsv("data/lal_kitab_remedies.csv");

  const dasha = buildDashaTimeline(chart.planets.Moon.longitude, parsed.birthDate, new Date());
  const conjunctions = collectConjunctions(chart.placements, nadiRows);
  const rules = collectRuleRows(chart, vedicRows, kpRows, remedyRows);
  const names = buildNamingSection(getNakshatra(chart.planets.Moon.longitude), getNakshatra(chart.ascendant.longitude));
  const lines = createReportLines(parsed, chart, dasha, conjunctions, rules, names);

  buildPdf(lines, outputPath);

  process.stdout.write(
    JSON.stringify(
      {
        outputPath,
        parsed,
        moonNakshatra: getNakshatra(chart.planets.Moon.longitude),
        ascNakshatra: getNakshatra(chart.ascendant.longitude),
        primarySyllable: names.primarySyllable,
      },
      null,
      2,
    ),
  );
}

main();
