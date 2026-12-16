"use strict";
const http = require("http"),
  service = require("service"),
  db = require("machcli"),
  fs = require("fs");
const base = "/work/bim-demo/";
const read = (path) => fs.readFileSync(base + path, "utf8");
const json = (path) => JSON.parse(read(path));
const template = (name) =>
  read("sql/templates/" + name + ".sql")
    .replace(/^--.*$/gm, "")
    .trim()
    .replace(/;$/, "");
const client = new db.Client(),
  agent = new http.Agent();
const server = new http.Server({ network: "tcp", address: "127.0.0.1:18890" });
const dataset = json("data/dataset.json"),
  graph = json("data/graph.json"),
  rules = json("config/rules.json");
const scopeSql = template("space_points"),
  impactSql = template("impact");
const byId = {},
  byCode = {},
  byTag = {},
  byGuid = {};
for (const n of graph.nodes) {
  byId[n.id] = n;
  byCode[n.code] = n;
  if (n.tag) byTag[n.tag] = n;
  if (n.guid) byGuid[n.guid] = n;
}
const checks = require("/work/bim-demo/jsh/rules.js");
const hour = 3600000,
  day = 24 * hour,
  asOf = Date.parse(dataset.asOf);
const iso = (t) => new Date(t + 9 * hour).toISOString().slice(0, 19) + "+09:00";
const stamp = (t) => iso(t).slice(0, 19).replace("T", " ");
const unique = (a) => Array.from(new Set(a));
const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length;
const marks = (a) => a.map(() => "?").join(",");
const belongs = (id, rel) =>
  graph.edges.filter((e) => e[0] === id && e[1] === rel).map((e) => e[2]);
function fail(status, message) {
  throw Object.assign(new Error(message), { status });
}
function plain(x) {
  if (x == null || typeof x !== "object") return x;
  const valid = x.valid === undefined ? x.Valid : x.valid;
  if (valid === false) return null;
  if (valid === true)
    return x[Object.keys(x).find((k) => k.toLowerCase() !== "valid")];
  return x;
}
function api(path, run, method = "get") {
  server[method]("/api/" + path, (ctx) => {
    const trace = [],
      start = Date.now();
    let c;
    function sql(name, text, args = []) {
      const t = Date.now();
      const r = Array.isArray(args)
        ? c.query(text, ...args)
        : c.query(text, args);
      const out = [];
      try {
        for (let step = r.next(); !step.done; step = r.next())
          out.push(step.value.buffer.map(plain));
      } finally {
        r.close();
      }
      trace.push({
        name,
        sql: text,
        binds: Array.isArray(args)
          ? args.map((v) =>
              typeof v === "string" && v.length > 500 ? "[1024 dimensions]" : v,
            )
          : args,
        rows: out.length,
        ms: Date.now() - t,
      });
      return out;
    }
    try {
      c = client.connect();
      const data = run(ctx, sql, trace, (name, text) => {
        c.exec(text);
        trace.push({ name, sql: text });
      });
      ctx.json(
        200,
        JSON.parse(
          JSON.stringify({
            requestId: String(start),
            asOf: dataset.asOf,
            data,
            trace,
            error: null,
          }),
        ),
      );
    } catch (e) {
      console.println(path + ": " + String(e));
      ctx.json(e.status || 503, {
        data: null,
        trace,
        error: { code: e.status || 503, message: e.message || String(e) },
      });
    } finally {
      if (c) c.close();
    }
  });
}
function project(n) {
  return {
    id: n.id,
    code: n.code,
    cls: n.cls,
    label: n.ko || n.label,
    guid: n.guid,
    origin: n.origin,
    tag: n.tag,
    area: n.area,
    floor: n.floor,
  };
}
function subgraph(ids) {
  const set = new Set(ids);
  return {
    nodes: unique(ids).map((i) => project(byId[i])),
    edges: graph.edges.filter((e) => set.has(e[0]) && set.has(e[2])),
  };
}
function points(sql, root) {
  return sql("공간과 계측점", scopeSql, { root_id: root });
}
function rollup(sql, tags, from, to, minutes = 60) {
  const out = {};
  if (!tags.length) return out;
  const unit = minutes === 10 ? "'min',10" : "'hour',1";
  for (let i = 0; i < tags.length; i += 80) {
    const keys = tags.slice(i, i + 80);
    const rows = sql(
      "시간 집계",
      "SELECT name,ROLLUP(" +
        unit +
        ",time) AS tm,SUM(value),MAX(value),COUNT(value) FROM BEMS_DATA WHERE name IN (" +
        marks(keys) +
        ") AND time>=TO_DATE(?) AND time<TO_DATE(?) GROUP BY name,tm ORDER BY tm",
      [...keys, stamp(from), stamp(to)],
    );
    for (const [tag, t, sum, max, count] of rows) {
      const metric = byTag[tag].metric;
      if (!out[tag]) out[tag] = [];
      out[tag].push([
        Date.parse(JSON.parse(JSON.stringify(t))),
        metric === "TEMP" ? sum / count : metric === "OCC" ? max : sum,
        count,
      ]);
    }
  }
  if (minutes === 60) {
    const missing = tags.filter(
      (k) =>
        !out[k] ||
        out[k].length !== (to - from) / hour ||
        out[k].some((p) => p[2] !== 60),
    );
    const finer = rollup(sql, missing, from, to, 10);
    for (const key of missing) {
      const metric = byTag[key].metric,
        buckets = {};
      for (const [t, v, n] of finer[key] || []) {
        const h = Math.floor(t / hour) * hour;
        const b = buckets[h] || (buckets[h] = [h, 0, 0]);
        b[1] =
          metric === "TEMP"
            ? b[1] + v * n
            : metric === "OCC"
              ? Math.max(b[1], v)
              : b[1] + v;
        b[2] += n;
      }
      out[key] = Object.values(buckets).map(([t, v, n]) => [
        t,
        metric === "TEMP" ? v / n : v,
        n,
      ]);
    }
  }
  return out;
}
function space(sql, n, from = asOf - day, to = asOf) {
  if (!n || !["bot:Space", "bot:Storey"].includes(n.cls))
    fail(404, "공간을 찾을 수 없습니다.");
  const pairs = points(sql, n.id);
  let tags = unique(pairs.map((p) => p[1]));
  if (n.cls === "bot:Storey") {
    const main = graph.nodes.find(
      (p) => p.owner === n.code && p.metric === "ELEC",
    );
    if (main)
      tags = [main.tag, ...tags.filter((t) => byTag[t].metric !== "ELEC")];
  }
  const values = rollup(sql, tags, from, to);
  const ids = new Set([
    n.id,
    ...pairs.map((p) => p[0]),
    ...tags.map((t) => byTag[t].id),
  ]);
  for (const [s, p, t] of graph.edges) {
    if (
      (p === "brick:hasPoint" && ids.has(t)) ||
      (p === "brick:hasLocation" && t === n.id)
    )
      ids.add(s);
  }
  const series = tags.map((t) => ({
    tag: t,
    unit: byTag[t].unit,
    metric: byTag[t].metric,
    points: values[t] || [],
  }));
  return { focus: project(n), series, graph: subgraph([...ids]) };
}
function impact(sql, n) {
  if (!n || n.cls !== "brick:AHU") fail(404, "공조기를 찾을 수 없습니다.");
  const pairs = sql("공급 구역", impactSql, { ahu_id: n.id });
  const values = rollup(
    sql,
    unique(pairs.map((r) => r[1])),
    asOf - 23 * hour,
    asOf - 18 * hour,
    10,
  );
  const zones = pairs.map(([id, tag]) => ({
    id,
    tag,
    rooms: belongs(id, "brick:hasPart"),
    points: values[tag] || [],
  }));
  const complete = zones.filter(
    (z) => z.points.length === 30 && z.points.every((p) => p[2] === 10),
  );
  for (const z of zones) {
    z.avg = complete.includes(z) ? mean(z.points.map((p) => p[1])) : null;
    const peers = complete.filter((x) => x.id !== z.id);
    z.delta =
      z.avg === null || !peers.length
        ? null
        : z.avg - mean(peers.map((x) => mean(x.points.map((p) => p[1]))));
    z.alert = z.delta != null && z.delta >= rules.temperatureDelta - 1e-6;
  }
  zones.sort((a, b) => b.delta - a.delta);
  const rooms = unique(zones.reduce((a, x) => a.concat(x.rooms), []));
  const ids = [
    n.id,
    ...belongs(n.id, "brick:feeds"),
    ...rooms,
    ...zones.map((z) => z.id),
    ...zones.map((z) => byTag[z.tag].id),
  ];
  return {
    focus: project(n),
    rooms: rooms.map((i) => project(byId[i])),
    zones,
    graph: subgraph(ids),
  };
}
function roomGroups(sql) {
  const groups = {};
  for (const [id, tag] of points(sql, 1)) {
    if (!groups[id]) groups[id] = {};
    const metric = byTag[tag].metric;
    if (groups[id][metric] && groups[id][metric] !== tag && metric !== "TEMP")
      fail(409, "중복 계량 범위");
    groups[id][metric] = tag;
  }
  return groups;
}
function night(sql, date, cutoff = asOf) {
  const end = Date.parse(date + "T06:00:00+09:00");
  if (!Number.isFinite(end) || iso(end).slice(0, 10) !== date || end > cutoff)
    fail(400, "완료된 야간 날짜를 지정하세요.");
  const start = end - 8 * hour,
    groups = roomGroups(sql);
  const all = Object.values(groups);
  const usages = rollup(
    sql,
    all.map((g) => g.ELEC).filter(Boolean),
    start - 7 * day,
    end,
  );
  Object.assign(
    usages,
    rollup(
      sql,
      all.reduce((a, g) => a.concat([g.WATER, g.OCC].filter(Boolean)), []),
      start,
      end,
    ),
  );
  function window(tag, offset) {
    const t = start - offset * day;
    return checks.windowValues(usages[tag] || [], t);
  }
  const results = [];
  for (const key of Object.keys(groups)) {
    const id = Number(key),
      g = groups[key],
      occ = window(g.OCC, 0);
    for (const m of ["ELEC", "WATER"]) {
      if (!g[m]) continue;
      const water = m === "WATER",
        v = window(g[m], 0);
      const prior = water
        ? []
        : [1, 2, 3, 4, 5, 6, 7].map((i) => window(g[m], i));
      const result = checks.evaluate(v, occ, prior, water, rules);
      results.push(
        Object.assign(result, {
          id,
          spaceCode: byId[id].code,
          rule: water ? "NIGHT_LEAK" : "NIGHT_POWER",
          from: iso(start),
          to: iso(end),
          unit: water ? "m3/h" : "kW",
          tag: g[m],
        }),
      );
    }
  }
  return { results, alerts: results.filter((r) => r.status === "ALERT") };
}
api("dashboard", (ctx, sql, trace) => {
  for (const name of ["power", "water"])
    trace.push({ name, sql: read("tql/" + name + ".tql") });
  return {};
});
api("health", (ctx, sql) => ({
  dataset,
  nodes: sql("상태", "SELECT COUNT(*) FROM ONT_NODE")[0][0],
}));
api("layout", () => ({
  layout: json("data/space_layout.json"),
  spaces: graph.nodes.filter((n) => n.cls.indexOf("bot:") === 0).map(project),
}));
api("space/:guid", (ctx, sql) => space(sql, byGuid[ctx.param("guid")]));
api("equip/:label/impact", (ctx, sql) =>
  impact(sql, byCode[ctx.param("label").replace("AHU-0", "AHU-")]),
);
api("rules/night", (ctx, sql) => night(sql, ctx.query("date") || "2026-12-16"));
api("graph", (ctx) => {
  const focus = Number(ctx.query("focus")),
    depth = Number(ctx.query("depth") || 2);
  if (!byId[focus] || !Number.isInteger(depth) || depth < 0 || depth > 4)
    fail(400, "범위를 확인하세요.");
  const ids = new Set([focus]);
  for (let i = 0; i < depth; i++) {
    const old = new Set(ids);
    for (const [a, rel, b] of graph.edges)
      if (old.has(a) || old.has(b)) {
        ids.add(a);
        ids.add(b);
      }
  }
  return subgraph([...ids]);
});
const search = require("/work/bim-demo/jsh/search.js");
function ranking(sql, floors) {
  const groups = roomGroups(sql);
  const rooms = graph.nodes.filter(
    (n) => n.cls === "bot:Space" && floors.includes(n.floor),
  );
  const tags = rooms.map((n) => (groups[n.id] || {}).ELEC).filter(Boolean);
  const values = rollup(sql, tags, asOf - day, asOf);
  const excluded = { noMeter: 0, noArea: 0, incomplete: 0 },
    rank = [];
  for (const room of rooms) {
    const tag = (groups[room.id] || {}).ELEC;
    const samples = values[tag] || [];
    const reason = checks.exclude(tag, room.area, samples);
    if (reason) {
      excluded[reason]++;
      continue;
    }
    const kwh = samples.reduce((sum, p) => sum + p[1], 0);
    rank.push({
      code: room.code,
      id: room.id,
      tag,
      kwh,
      area: room.area,
      eui: kwh / room.area,
    });
  }
  rank.sort((a, b) => b.eui - a.eui || a.id - b.id);
  const population = {
    totalRooms: rooms.length,
    eligibleRooms: rank.length,
    excludedByReason: excluded,
  };
  if (!rank.length) return { population, rank, answer: "비교 가능한 실 없음" };
  for (let i = 0; i < rank.length;) {
    let end = i + 1;
    while (
      end < rank.length &&
      rank[i].eui - rank[end].eui <= 1e-6 * Math.max(1, rank[i].eui)
    )
      end++;
    const tied = rank.slice(i, end).sort((a, b) => a.id - b.id);
    for (const entry of tied) entry.place = i + 1;
    rank.splice(i, end - i, ...tied);
    i = end;
  }
  const winner = rank[0],
    leaders = rank.filter((r) => r.place === 1);
  const title =
    leaders.map((r) => byId[r.id].ko).join(" · ") +
    (leaders.length > 1 ? " 공동 1위" : " 1위");
  const latest = sql(
    "마지막 관측",
    "SELECT name,time,value FROM BEMS_DATA WHERE name=? AND time<TO_DATE(?) LATEST ON time PARTITION BY name",
    [winner.tag, stamp(asOf)],
  )[0];
  return Object.assign(space(sql, byId[winner.id]), {
    rank,
    population,
    latest,
    answer:
      "전체 " +
      rooms.length +
      "실 중 계량과 비교가 가능한 " +
      rank.length +
      "실에서 " +
      title +
      " · " +
      winner.eui.toFixed(4) +
      " kWh/m²",
  });
}
function resolve(text, sql, trace) {
  const candidates = search.search(text, sql, trace);
  const exact = graph.nodes.filter((n) =>
    [n.code, n.ko, ...(n.aliases || [])].includes(text),
  );
  if (
    exact.length > 1 ||
    (!exact.length &&
      candidates.length > 1 &&
      candidates[0].score === candidates[1].score)
  )
    fail(409, "층 또는 실 번호를 지정하세요.");
  return { matches: candidates, entity: exact[0] || byId[candidates[0].id] };
}
api("find", (ctx, sql, trace) => {
  const term = ctx.query("q");
  if (["사무실", "공조기", "방"].includes(term))
    fail(409, "층 또는 실 번호를 지정하세요.");
  if (!term || term.length > 80) fail(400, "검색어를 확인하세요.");
  const x = resolve(term, sql, trace);
  return { focus: project(x.entity), matches: x.matches };
});
api(
  "ask",
  (ctx, sql, trace) => {
    const question = String((ctx.request.body || {}).question || "").trim();
    if (!question || question.length > 240)
      fail(400, "질문 길이를 확인하세요.");
    if (/^(사무실|공조기|방)( 사용량)?$/.test(question))
      fail(409, "층 또는 실 번호를 지정하세요.");
    if (
      !/전력|면적|누수|야간|과소비|온도|수도|공조기|영향|사용량|탕비실|회의실|AHU|호/.test(
        question,
      )
    )
      fail(422, "공간 사용량, 공조 영향, 누수, 면적당 전력을 질문하세요.");
    const predicted = search.classify(question, trace);
    const intent =
      /면적|순위/.test(question) && /전력|에너지/.test(question)
        ? "EUI_RANK"
        : /야간|누수|과소비/.test(question)
          ? "NIGHT_RULE"
          : /영향|공조기|AHU/.test(question)
            ? "EQUIP_IMPACT"
            : /사용량|온도|수도|전력/.test(question)
              ? "SPACE_POINTS"
              : predicted;
    trace.push({ name: "의도 검증", predicted, intent });
    let result,
      entities = [];
    const floors = ["1층", "2층", "옥상"].filter((name) =>
      question.includes(name),
    );
    if (intent === "EUI_RANK" && /면적|순위/.test(question)) {
      if (!floors.length) floors.push("1층", "2층");
      entities = floors.map((t) => resolve(t, sql, trace));
      result = ranking(
        sql,
        entities.map((x) => x.entity.code),
      );
    } else if (intent === "NIGHT_RULE" && /야간|누수|과소비/.test(question)) {
      result = night(sql, "2026-12-16");
    } else if (intent === "EQUIP_IMPACT" || intent === "SPACE_POINTS") {
      const keys = [];
      for (const n of graph.nodes)
        for (const t of [n.ko, ...(n.aliases || []), n.code]) {
          if (
            t &&
            t.length >= 2 &&
            question.includes(t) &&
            ["bot:Storey", "bot:Space", "brick:AHU"].includes(n.cls)
          )
            keys.push(t);
        }
      keys.sort((a, b) => b.length - a.length);
      if (!keys.length) fail(409, "대상 실이나 설비를 지정하세요.");
      const found = resolve(keys[0], sql, trace);
      entities = [found];
      result =
        intent === "EQUIP_IMPACT"
          ? impact(sql, found.entity)
          : space(sql, found.entity);
    } else fail(422, "지원하는 질문 예시를 선택하세요.");
    return Object.assign(result, {
      template: intent,
      entities: entities.map((x) => ({ id: x.entity.id, matches: x.matches })),
    });
  },
  "post",
);
api("live", (ctx, sql) => {
  const tag = ctx.query("tag");
  if (!byTag[tag]) fail(404, "알 수 없는 계측점");
  const recent = sql(
    "최근 실측",
    "SELECT time,value FROM BEMS_DATA WHERE name=? AND time>=TO_DATE(?) ORDER BY time DESC LIMIT 60",
    [tag, stamp(asOf)],
  ).reverse();
  const n = byTag[tag];
  const ruleInput = { status: "실시간 표본 대기" };
  if (recent.length) {
    const last = Date.parse(
      JSON.parse(JSON.stringify(recent[recent.length - 1][0])),
    );
    const end = last + 60000;
    const hourStart = Math.floor(last / hour) * hour;
    const keys = graph.nodes
      .filter((p) => p.tag && p.owner === n.owner)
      .map((p) => p.tag);
    const inputs = sql(
      "진행 중인 시간의 규칙 입력",
      "SELECT name,COUNT(DISTINCT time),SUM(value),MAX(value) FROM BEMS_DATA WHERE name IN (" +
        marks(keys) +
        ") AND time>=TO_DATE(?) AND time<TO_DATE(?) GROUP BY name",
      [...keys, stamp(hourStart), stamp(end)],
    );
    ruleInput.to = iso(end);
    ruleInput.inputs = inputs;
    const localHour = Number(iso(last).slice(11, 13));
    ruleInput.status =
      (localHour >= 22 || localHour < 6
        ? "잠정 · 야간 판정 중"
        : "야간 판정 시간 외") +
      " · " +
      (end - hourStart) / 60000 +
      "분";
    if (n.metric === "TEMP") {
      const temp = inputs.find((r) => r[0] === tag);
      ruleInput.average = temp ? temp[2] / temp[1] : null;
      ruleInput.status = "공조 온도 · " + (end - hourStart) / 60000 + "분";
    } else if (byCode[n.owner] && byCode[n.owner].cls === "bot:Space") {
      // The last completed 22:00–06:00 window is separate from the current partial hour.
      const dayKey = iso(end - 6 * hour).slice(0, 10);
      const occ = inputs.find((r) => r[0].endsWith(".OCC"));
      ruleInput.occupancyMax = occ ? occ[3] : null;
      ruleInput.completedNight = night(sql, dayKey, end).results.filter(
        (r) => r.spaceCode === n.owner,
      );
    }
  }
  return { tag, points: recent, ruleInput };
});

require("/work/bim-demo/jsh/energy_tree.js")({
  api,
  read,
  json,
  template,
  fail,
  stamp,
  hour,
});
server.staticFile("/ui/", base + "web/demo.html");
server.staticFile("/ui", base + "web/demo.html");
server.staticFile("/ui/demo.html", base + "web/demo.html");
for (const f of [
  "style.css",
  "app.js",
  "scene.js",
  "three.module.min.js",
  "THREE-LICENSE.txt",
  "power.html",
  "power.js",
  "water.html",
  "water.js",
])
  server.staticFile("/ui/" + f, base + "web/" + f);
server.static("/ui/download", base + "web/download");
server.serve(() => {
  for (const prefix of ["/ui/", "/api/"])
    service.proxy.register(
      {
        service: "bems",
        prefix,
        target: "http://127.0.0.1:18890",
        stripPrefix: "/web/services/bems",
      },
      (err) => {
        if (err) console.println(String(err));
      },
    );
});
