import { LINES, SOURCE } from "./data.js";
import { Network, MetroError, summarise } from "./route.js";

const network = new Network();
const EXAMPLE = ["Giza", "Heliopolis"];

const COPY = {
  ar: {
    lang: "ar", toggle: "EN", toggleLabel: "English",
    title: "مترو القاهرة",
    subtitle: "اكتب محطتين وشوف الطريق: أقل عدد محطات، ولا أقل عدد تغييرات.",
    plan: "خطّط مشوارك", from: "من", to: "إلى",
    modeStops: "أقل محطات", modeChanges: "أقل تغييرات",
    summary: (stops, changes, minutes) =>
      `<b>${stops}</b> محطة · <b>${changes}</b> تغيير · حوالي <b>${minutes}</b> دقيقة`,
    board: "اركب خط", change: "غيّر لخط", at: "من", ride: "واتفضل",
    stops: (n) => (n === 1 ? "محطة واحدة" : n >= 3 && n <= 10 ? `${n} محطات` : `${n} محطة`),
    to: "لحد",
    same: (station) => `انت أصلًا في ${station}.`,
    needBoth: "اكتب المحطتين عشان أخطّط.",
    notFound: (message) => message,
    visited: (seen, total) => `البحث بصّ على ${seen} من ${total} محطة.`,
    compareHeading: "نفس المشوار بالطريقتين",
    thRoute: "الطريقة", thStops: "محطات", thChanges: "تغييرات", thVisited: "محطات اتشافتها",
    rows: ["أقل محطات", "أقل تغييرات"],
    compareCap: "المشوار ده هو اللي بيوريك الفرق: نفس عدد المحطات، وتغيير واحد بدل اتنين. البحث بالعرض بيضمن أقل محطات، ومش بيوعد بحاجة عن التغييرات.",
    why: "ليه البحث بالعرض بيدي أقل محطات",
    notes: [
      ["بيدور حلقة حلقة", "البحث بالعرض بيبص على كل المحطات اللي على بعد محطة واحدة، وبعدين اللي على بعد محطتين. أول مرة يوصل للمحطة اللي انت رايحها، يبقى وصلها بأقل عدد محطات ممكن."],
      ["عشان كده مش بيمشي في طريق واحد للآخر", "لو مشي في طريق واحد لحد ما يقف، ممكن يوصل متأخر أو يضيع. البحث بالعرض مش بيسيب محطة قريبة من غير ما يشوفها."],
      ["التغييرات سؤال تاني", "أقل محطات مش معناها أقل تغييرات. عشان كده فيه بحث تاني بيمشي على (محطة، خط): الركوب مجاني والتغيير بكلفة واحد."],
      ["الشبكة من مصدر مكتوب", "أسماء المحطات وترتيبها من الرسومات على ويكيبيديا لخطوط ١ و٢ و٣، مقروءة في ٢٦ ديسمبر ٢٠٢٦. فرع المطار مش موجود لأنه مقترح ومش مبني."],
    ],
    badge: "المشروع 19 من 100",
  },
  en: {
    lang: "en", toggle: "العربية", toggleLabel: "Arabic",
    title: "Cairo metro routes",
    subtitle: "Type two stations and see the way: fewest stops, or fewest changes.",
    plan: "Plan a trip", from: "From", to: "To",
    modeStops: "Fewest stops", modeChanges: "Fewest changes",
    summary: (stops, changes, minutes) =>
      `<b>${stops}</b> ${stops === 1 ? "stop" : "stops"} · <b>${changes}</b> ${changes === 1 ? "change" : "changes"} · about <b>${minutes}</b> ${minutes === 1 ? "minute" : "minutes"}`,
    board: "Board line", change: "Change to line", at: "at", ride: "ride",
    stops: (n) => (n === 1 ? "1 stop" : `${n} stops`),
    to: "to",
    same: (station) => `You are already at ${station}.`,
    needBoth: "Type both stations and the route appears.",
    notFound: (message) => message,
    visited: (seen, total) => `The search looked at ${seen} of ${total} stations.`,
    compareHeading: "The same trip, both ways",
    thRoute: "Search", thStops: "stops", thChanges: "changes", thVisited: "stations looked at",
    rows: ["fewest stops", "fewest changes"],
    compareCap: "This trip is the one that shows the difference: the same number of stops, and one change instead of two. A breadth-first search guarantees the fewest stops and promises nothing about changes.",
    why: "Why breadth-first gives the fewest stops",
    notes: [
      ["It searches ring by ring", "breadth-first looks at every station one stop away, then every station two stops away. The first time it reaches the station you asked for, it reached it by the fewest stops there is."],
      ["So it never commits to one path", "walking one path to the end can arrive late or get lost. Breadth-first never leaves a nearby station unlooked at."],
      ["Changes are a different question", "fewest stops does not mean fewest changes. That is why a second search runs over (station, line) pairs, where riding is free and changing costs one."],
      ["The network has a written source", "station names and order come from the route diagrams on Wikipedia for lines 1, 2 and 3, read on 2026-12-26. The airport branch is not here because it is proposed, not built."],
    ],
    badge: "Project 19 of 100",
  },
};

const $ = (id) => document.getElementById(id);
let lang = location.hash === "#en" ? "en" : "ar";
let mode = "stops";

function esc(text) {
  return String(text).replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
}

const colourOf = (number) => (LINES.find((line) => line.number === number) || { colour: "#666" }).colour;

function renderStationList() {
  $("stations").innerHTML = network.stations
    .map((name) => `<option value="${esc(name)}"></option>`)
    .join("");
}

function plan() {
  const copy = COPY[lang];
  const from = $("from").value.trim();
  const to = $("to").value.trim();
  $("error").textContent = "";
  $("legs").innerHTML = "";
  $("chain").textContent = "";

  if (!from || !to) {
    $("summary").textContent = copy.needBoth;
    return;
  }
  let route;
  try {
    route = mode === "changes" ? network.fewestChanges(from, to) : network.fewestStops(from, to);
  } catch (error) {
    if (!(error instanceof MetroError)) throw error;
    $("summary").textContent = "";
    $("error").textContent = copy.notFound(error.message);
    return;
  }
  if (!route.legs.length) {
    $("summary").textContent = copy.same(route.origin);
    return;
  }
  const { stops, changes, minutes } = summarise(route);
  $("summary").innerHTML = copy.summary(stops, changes, minutes);
  $("legs").innerHTML = route.legs.map((leg, index) => {
    const verb = index === 0 ? copy.board : copy.change;
    return `<li>
      <span class="badge-line" style="background:${colourOf(leg.line)}">${leg.line}</span>
      <span><bdi>${esc(verb)} ${leg.line} ${esc(copy.at)} ${esc(leg.board)}</bdi>, ${esc(copy.ride)} ${esc(copy.stops(leg.stops))} ${esc(copy.to)} <bdi>${esc(leg.alight)}</bdi></span>
    </li>`;
  }).join("");
  // Only the stations where this route actually changes line are marked, not
  // every interchange it happens to pass through.
  const changesAt = new Set(route.legs.slice(0, -1).map((leg) => leg.alight));
  $("chain").innerHTML = route.stations
    .map((name) => `<span class="stop${changesAt.has(name) ? " change" : ""}"><bdi>${esc(name)}</bdi></span>`)
    .join(" · ");
}

function renderCompare() {
  const copy = COPY[lang];
  const [from, to] = EXAMPLE;
  const stops = summarise(network.fewestStops(from, to));
  const changes = summarise(network.fewestChanges(from, to));
  const visitedStops = network.fewestStops(from, to).visited;
  const visitedChanges = network.fewestChanges(from, to).visited;
  $("compare").innerHTML = [
    [copy.rows[0], stops, visitedStops],
    [copy.rows[1], changes, visitedChanges],
  ].map(([label, summary, visited]) => `<tr>
      <td>${esc(label)}</td>
      <td class="n">${summary.stops}</td>
      <td class="n">${summary.changes}</td>
      <td class="n">${visited}</td>
    </tr>`).join("");
  $("compare-cap").textContent = copy.compareCap;
}

function render() {
  const copy = COPY[lang];
  document.documentElement.lang = copy.lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  document.title = lang === "ar" ? "مترو القاهرة · Cairo metro routes" : "Cairo metro routes · مترو القاهرة";
  for (const [id, key] of [["title", "title"], ["subtitle", "subtitle"], ["plan-heading", "plan"],
    ["from-label", "from"], ["to-label", "to"], ["compare-heading", "compareHeading"],
    ["th-route", "thRoute"], ["th-stops", "thStops"], ["th-changes", "thChanges"],
    ["th-visited", "thVisited"], ["why-heading", "why"], ["badge", "badge"]]) {
    $(id).textContent = copy[key];
  }
  $("lang").textContent = copy.toggle;
  $("lang").setAttribute("aria-label", copy.toggleLabel);
  $("mode-stops").textContent = copy.modeStops;
  $("mode-changes").textContent = copy.modeChanges;
  $("mode-stops").setAttribute("aria-pressed", mode === "stops" ? "true" : "false");
  $("mode-changes").setAttribute("aria-pressed", mode === "changes" ? "true" : "false");
  $("notes").innerHTML = copy.notes.map(([head, body]) => `<li><b>${esc(head)}.</b> ${esc(body)}</li>`).join("");
  renderCompare();
  plan();
}

$("from").addEventListener("input", plan);
$("to").addEventListener("input", plan);
$("mode-stops").addEventListener("click", () => { mode = "stops"; render(); });
$("mode-changes").addEventListener("click", () => { mode = "changes"; render(); });
$("lang").addEventListener("click", () => {
  lang = lang === "ar" ? "en" : "ar";
  history.replaceState(null, "", lang === "en" ? "#en" : location.pathname + location.search);
  render();
  $("lang").focus();
});

renderStationList();
$("from").value = "Helwan";
$("to").value = "Adly Mansour";
render();
