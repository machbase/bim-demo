import { building } from "./scene.js";
const $ = (s) => document.querySelector(s),
  all = (s) => Array.from(document.querySelectorAll(s));
const fmt = (n, d = 2) =>
  n == null ? "—" : n.toLocaleString("ko-KR", { maximumFractionDigits: d });
const labels = {
  ELEC: "전력량",
  WATER: "수도",
  TEMP: "구역 온도",
  OCC: "재실",
};
const units = { ELEC: "kWh", WATER: "m³", TEMP: "°C", OCC: "0 / 1" };
const colors = ["#008975", "#397bd3", "#e47751"];
const charts = {};
let version = 0,
  trace = [],
  spaces,
  show,
  selected,
  metric,
  live = false,
  night,
  impact,
  active = "clinic",
  floor = "F2",
  lastTick = 0;
const spaceBy = (code) => spaces.find((s) => s.code === code);
const time = (t) =>
  new Date(+new Date(t) + 9 * 3600000).toISOString().slice(11, 16);
function message(text) {
  $("#msg").hidden = !text;
  $("#msg").textContent = text;
}
async function request(p, data) {
  const r = await fetch(
    "../api/" + p,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  const result = await r.json();
  if (!r.ok)
    throw Error(
      r.status === 503 && p === "ask"
        ? "모델 연결을 확인해 주세요. 공간 탐색은 계속 사용할 수 있습니다."
        : result.error?.message || r.statusText,
    );
  return result;
}
async function task(run) {
  const id = ++version;
  message("조회 중…");
  try {
    const result = await run();
    if (id !== version) return;
    message("");
    result();
  } catch (e) {
    if (id === version) message(e.message);
  }
}
function chart(id, options) {
  if (!charts[id]) {
    charts[id] = echarts.init($(id));
    new ResizeObserver(() => charts[id].resize()).observe($(id));
  }
  charts[id].setOption(
    { animation: false, textStyle: { fontFamily: "system-ui" }, ...options },
    true,
  );
  return charts[id];
}
function lines(id, x, sets, unit, threshold, shade) {
  chart(id, {
    color: colors,
    legend: { show: sets.length > 1, top: 1, right: 10 },
    grid: { left: 52, right: 16, top: 32, bottom: 30 },
    tooltip: { trigger: "axis", valueFormatter: (v) => fmt(v, 6) + " " + unit },
    xAxis: {
      type: "category",
      boundaryGap: false,
      data: x,
      axisLabel: { color: "#61758a", hideOverlap: true },
      axisLine: { lineStyle: { color: "#d8e1e8" } },
    },
    yAxis: {
      type: "value",
      name: unit,
      scale: true,
      splitNumber: 4,
      splitLine: { lineStyle: { color: "#edf1f6" } },
    },
    series: sets.map(([name, data], i) => ({
      type: "line",
      name,
      data,
      showSymbol: data.length <= 6,
      smooth: false,
      lineStyle: { width: 2.3 },
      areaStyle: !i ? { opacity: 0.09 } : undefined,
      markArea:
        !i && shade
          ? {
              itemStyle: { color: "#f8a57020" },
              data: [[{ xAxis: "22:00" }, { xAxis: "06:00" }]],
            }
          : undefined,
      markLine:
        !i && threshold
          ? {
              symbol: "none",
              label: {
                position: "insideEndTop",
                formatter: "기준 " + fmt(threshold, 4),
              },
              lineStyle: { color: "#da6243" },
              data: [{ yAxis: threshold }],
            }
          : undefined,
    })),
  });
}
function alarmCard(code, title, desc, value, icon, type) {
  const button = document.createElement("button");
  button.dataset.code = code;
  button.innerHTML =
    '<div class="ico ' +
    type +
    '"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="' +
    icon +
    '"/></svg></div><div><b>' +
    title +
    "</b><span>" +
    desc +
    "</span></div><strong>" +
    value +
    "</strong>";
  button.onclick = () =>
    type === "t"
      ? loadImpact("F2")
      : choose(spaceBy(code), type === "e" ? "ELEC" : "WATER");
  $("#alarms").append(button);
}
function alarms() {
  $("#alarms").replaceChildren();
  for (const a of night.data.alerts) {
    const e = a.rule === "NIGHT_POWER";
    alarmCard(
      a.spaceCode,
      spaceBy(a.spaceCode).label,
      e ? "야간 과소비 의심" : "야간 누수 의심",
      e ? fmt(a.observed / a.baseline) + "배" : fmt(1000 * a.observed) + " L/h",
      e
        ? "M14 2 4 14H11L10 22 20 9H13Z"
        : "M12 2Q5 11 5 14A7 7 0 0 0 19 14Q19 11 12 2ZM8 14Q8 17 11 18",
      e ? "e" : "w",
    );
  }
  for (const z of impact.data.zones.filter((z) => z.alert)) {
    const room =
      spaces.find((n) => z.rooms.includes(n.id) && n.code === "2D20") ||
      spaces.find((n) => z.rooms.includes(n.id));
    alarmCard(
      room.code,
      "AHU-02 · " + z.tag.split(".")[2].slice(2),
      "공조 불균형 · " + z.rooms.length + "실",
      "+" + fmt(z.delta) + " °C",
      "M9 14V5A3 3 0 0 1 15 5V14A5 5 0 1 1 9 14ZM12 9V18M17 6H21M17 10H20",
      "t",
    );
  }
}
function graph(d) {
  const g = d.graph,
    byId = (id) => g.nodes.find((n) => n.id === id);
  let ids;
  if (d.zones) {
    const z = d.zones[0],
      v = g.edges.find((e) => e[2] === z.id && e[1] === "brick:feeds");
    ids = [
      d.focus.id,
      v[0],
      z.id,
      ...z.rooms,
      g.nodes.find((n) => n.tag === z.tag).id,
    ];
  } else if (d.focus.cls === "bot:Storey") {
    const main = g.nodes.find((n) =>
      n.tag?.endsWith("." + d.focus.code + ".ELEC"),
    );
    const meter = g.edges.find((e) => e[2] === main?.id)?.[0];
    ids = [
      d.focus.id,
      ...(meter ? [meter, main.id] : []),
      ...g.nodes
        .filter((n) => n.cls === "bot:Space")
        .slice(0, 4)
        .map((n) => n.id),
    ];
  } else ids = g.nodes.slice(0, 18).map((n) => n.id);
  const nodes = ids.map(byId),
    links = g.edges.filter((e) => ids.includes(e[0]) && ids.includes(e[2]));
  const groups = d.zones
    ? [[nodes[0]], [nodes[1]], [nodes[2]], nodes.slice(3)]
    : [
        [nodes[0]],
        nodes.slice(1).filter((n) => !n.tag),
        nodes.slice(1).filter((n) => n.tag),
      ];
  const points = groups.flatMap((col, i) =>
    col.map((n, j) => ({
      name: n.code,
      id: String(n.id),
      x: i * 180,
      y: (j - (col.length - 1) / 2) * 45,
      symbol: "roundRect",
      symbolSize: [Math.min(106, 56 + n.code.length * 3), 24],
      itemStyle: { color: ["#163952", "#008776", "#4674af", "#4674af"][i] },
      label: {
        show: true,
        color: "white",
        fontSize: 10,
        formatter: n.tag ? labels[n.code.split(".").pop()] || n.code : n.code,
      },
    })),
  );
  const edges = links.map(([a, p, b]) => ({
    source: String(a),
    target: String(b),
    value: p.split(":")[1],
  }));
  const c = chart("#network", {
    tooltip: {
      formatter: (p) => {
        const n = byId(+p.data.id);
        return n ? [n.label, n.cls, n.origin].join(" · ") : p.value;
      },
    },
    series: [
      {
        type: "graph",
        layout: "none",
        roam: true,
        data: points,
        links: edges,
        edgeSymbol: ["none", "arrow"],
        edgeSymbolSize: 6,
        lineStyle: { color: "#96adbb", opacity: 0.9, width: 1.3 },
        edgeLabel: {
          show: true,
          fontSize: 9,
          color: "#536c80",
          formatter: "{c}",
          backgroundColor: "#fff",
        },
        left: 65,
        right: 63,
        top: 19,
        bottom: 19,
      },
    ],
  });
  c.off("click");
  c.on("click", (e) => {
    const n = byId(+e.data.id);
    if (n?.tag) {
      metric = n.tag.split(".").pop();
      plot();
    } else if (n?.cls === "bot:Space") choose(n);
  });
  $("#edges").textContent =
    (d.zones
      ? "최대 편차 경로 · "
      : d.focus.cls === "bot:Storey"
        ? "대표 경로 · "
        : "") +
    nodes.length +
    " 노드 / " +
    links.length +
    " 관계";
  $("#detail").textContent = d.zones
    ? d.zones.length +
      "개 구역 · " +
      d.rooms.length +
      "실 공급 · 강조 구역 " +
      d.zones[0].rooms.map((i) => byId(i).code).join(", ")
    : d.focus.code +
      "  ·  " +
      fmt(d.focus.area) +
      " m²  ·  IFC  " +
      d.focus.guid;
}
function setFloor(f, n, affected) {
  floor = f;
  all("#floor button").forEach((b) =>
    b.classList.toggle("on", b.dataset.f === floor),
  );
  $("#room").replaceChildren(
    ...spaces
      .filter(
        (s) => (s.floor === floor && s.cls === "bot:Space") || s.code === floor,
      )
      .sort((a, b) => a.code.localeCompare(b.code))
      .map((s) => new Option(s.code + " · " + s.label, s.code)),
  );
  $("#room").value = n?.code || floor;
  $("#ahu").hidden = f === "RF";
  $("#ahu").textContent =
    (floor === "F2" ? "AHU-02" : "AHU-01") + " 공급 범위 ↗";
  show(f, n?.id, affected);
}
function plot() {
  const d = selected;
  $("#mode").hidden = !!d.zones || !d.series?.length;
  $("#mode").textContent = live ? "● 실시간 · 가상 시각" : "● 고정 시각";
  $("#metrics").replaceChildren();
  if (d.zones) {
    const z = d.zones[0],
      peers = d.zones.filter((p) => p.id !== z.id && p.avg != null);
    $("#period").textContent = "12.15 13–18시 · 10분 평균";
    $("#title").textContent = d.focus.label + " · " + z.tag.split(".")[2];
    lines(
      "#plot",
      z.points.map((p) => time(p[0])),
      [
        ["구역", z.points.map((p) => p[1])],
        [
          "나머지 구역",
          z.points.map(
            (_, i) =>
              peers.reduce((v, p) => v + p.points[i][1], 0) / peers.length,
          ),
        ],
      ],
      "°C",
    );
    $("#tag").textContent =
      z.tag + " · 온도 편차 " + fmt(z.delta) + " °C · 경고 기준 3 °C";
    return;
  }
  $("#title").textContent = d.focus.label + " · " + d.focus.code;
  const s = d.series.find((v) => v.metric === metric) || d.series[0];
  if (!s) {
    $("#period").textContent = "연결된 계측점 없음";
    charts["#plot"]?.clear();
    $("#tag").textContent = "";
    return;
  }
  metric = s.metric;
  const same = d.series.filter((x) => x.metric === metric);
  const combined = same.length > 1;
  if (combined) {
    $("#mode").hidden = true;
    live = false;
  }
  for (const k of new Set(d.series.map((t) => t.metric))) {
    const b = document.createElement("button");
    b.textContent = labels[k];
    b.classList.toggle("on", k === metric);
    b.onclick = () => {
      metric = k;
      plot();
    };
    $("#metrics").append(b);
  }
  const alert = night.data.alerts.find((a) => a.tag === s.tag);
  $("#period").textContent = "최근 24시간 · 시간별";
  $("#tag").textContent =
    s.tag +
    (alert
      ? "  ·  22–06시 비점유 · " +
        (metric === "WATER"
          ? "최소 유량 " + fmt(alert.observed * 1000) + " L/h"
          : "기저부하 " + fmt(alert.baseline, 4) + " kW")
      : "");
  let pts = s.points;
  if (combined) {
    const buckets = new Map();
    for (const entry of same)
      for (const [t, v] of entry.points) {
        if (!buckets.has(t)) buckets.set(t, []);
        buckets.get(t).push(v);
      }
    pts = [...buckets]
      .sort((a, b) => a[0] - b[0])
      .map(([t, vs]) => [
        t,
        vs.length !== same.length
          ? null
          : metric === "OCC"
            ? Math.max(...vs)
            : vs.reduce((a, v) => a + v, 0) /
              (metric === "TEMP" ? vs.length : 1),
      ]);
    $("#tag").textContent =
      same.length +
      "개 계측점 · " +
      (metric === "OCC"
        ? "재실 최댓값"
        : metric === "TEMP"
          ? "구역 평균"
          : "사용량 합계");
  }
  lines(
    "#plot",
    pts.map((p) => time(p[0])),
    [[labels[metric], pts.map((p) => p[1])]],
    units[metric],
    combined ? null : alert?.threshold,
    !combined && !!alert,
  );
  if (live) refresh();
}
async function refresh() {
  const d = selected,
    s = d?.series?.find((t) => t.metric === metric);
  if (!live || !s || active !== "clinic") return;
  const tick = ++lastTick;
  try {
    const result = await request("live?tag=" + encodeURIComponent(s.tag));
    if (!live || tick !== lastTick || d !== selected || metric !== s.metric)
      return;
    const a = result.data.points;
    $("#period").textContent = a.length
      ? "가상 " + time(a.at(-1)[0]) + " · 최근 " + a.length + "분"
      : "MQTT 대기 중";
    if (!a.length) return;
    trace = result.trace;
    lines(
      "#plot",
      a.map((p) => time(p[0])),
      [[labels[metric], a.map((p) => p[1])]],
      units[metric],
    );
    $("#tag").textContent =
      s.tag + " · " + (result.data.ruleInput?.status || "분 단위 원시값");
  } catch (e) {
    message(e.message);
  }
}
setInterval(refresh, 5000);
function display(d, m) {
  selected = d;
  metric = m;
  live = false;
  if (d.zones)
    setFloor(
      d.focus.code === "AHU-2" ? "F2" : "F1",
      null,
      d.rooms.map((r) => r.id),
    );
  else setFloor(d.focus.floor || d.focus.code, d.focus);
  graph(d);
  plot();
}
function choose(n, m) {
  return task(async () => {
    const r = await request("space/" + encodeURIComponent(n.guid));
    return () => {
      trace = r.trace;
      $("#answer").hidden = true;
      display(r.data, m);
    };
  });
}
function loadImpact(f = floor) {
  return task(async () => {
    const r = await request(
      "equip/" + (f === "F1" ? "AHU-01" : "AHU-02") + "/impact",
    );
    return () => {
      trace = r.trace;
      $("#answer").hidden = true;
      display(r.data);
    };
  });
}
$("#ask").onsubmit = (e) => {
  e.preventDefault();
  task(async () => {
    const r = await request("ask", {
      question: $("#question").value || $("#question").placeholder,
    });
    return () => {
      const d = r.data;
      trace = r.trace;
      live = false;
      if (d.focus)
        display(
          d,
          d.template === "SPACE_POINTS" && $("#question").value.includes("수도")
            ? "WATER"
            : null,
        );
      $("#answer").hidden = false;
      $("#answer").textContent = d.answer
        ? d.answer +
          " · " +
          d.rank
            .slice(0, 3)
            .map((a) => a.place + "위 " + a.code + "  " + fmt(a.eui, 4))
            .join(" / ")
        : d.alerts
          ? "야간 경고 " +
            d.alerts.length +
            "건 · " +
            d.alerts.map((a) => a.spaceCode).join(", ")
          : d.focus.label + " · " + d.template;
      if (d.latest)
        $("#answer").textContent +=
          " · " +
          d.latest[0] +
          " · " +
          time(d.latest[1]) +
          " 기준 " +
          fmt(d.latest[2], 6) +
          " kWh/분";
    };
  });
};
$("#room").onchange = (e) => choose(spaceBy(e.target.value));
all("#floor button").forEach(
  (b) => (b.onclick = () => choose(spaceBy(b.dataset.f))),
);
$("#ahu").onclick = () => loadImpact();
$("#mode").onclick = () => {
  live = !live;
  plot();
};
$("#sql").onclick = () => {
  $("pre").textContent = trace
    .map(
      (t) =>
        t.name +
        "  " +
        (t.ms ?? "—") +
        " ms  " +
        (t.rows ?? "") +
        "\n" +
        (t.sql || "") +
        "\n" +
        JSON.stringify(t.binds ?? t, null, 2),
    )
    .join("\n\n");
  $("dialog").showModal();
};
$("#close").onclick = () => $("dialog").close();
all("nav button").forEach(
  (b) =>
    (b.onclick = () => {
      active = b.dataset.tab;
      version++;
      message("");
      all("nav button").forEach((v) => v.classList.toggle("on", v === b));
      all("section").forEach((s) => (s.hidden = s.id !== active));
      if (active === "energy") tree(1);
      if (active === "clinic" && selected) {
        if (selected.zones) loadImpact();
        else choose(selected.focus, metric);
      }
      if (active === "dashboard")
        task(async () => {
          const r = await request("dashboard");
          return () => {
            trace = r.trace;
          };
        });
      if (active === "dashboard")
        all("iframe").forEach((i) => (i.src = i.dataset.src));
    }),
);
async function init() {
  const [geo, n, a] = await Promise.all(
    ["layout", "rules/night", "equip/AHU-02/impact"].map((p) => request(p)),
  );
  night = n;
  impact = a;
  spaces = geo.data.spaces;
  show = building($("#scene"), geo.data.layout, spaces, choose);
  alarms();
  choose(spaceBy("2C22"), "WATER");
}
init().catch((e) => message(e.message));
let currentNode = 1,
  usageTrace = [],
  meterNames;
const calendar = (y, i) =>
  new Date(Date.UTC(y, 0, 1, i)).toISOString().slice(5, 16).replace("T", " ");
function tree(id) {
  const kind = $("#kind").value,
    year = $("#year").value,
    fill = $("#fill").value,
    count = +$("#range").value;
  currentNode = id;
  return task(async () => {
    const t = await request("energy/tree?parentId=" + id + "&kind=" + kind);
    const r = await request(
      "energy/usage?nodeId=" +
        id +
        "&kind=" +
        kind +
        "&year=" +
        year +
        "&fill=" +
        fill +
        (count ? "&count=" + count : ""),
    );
    return () => {
      const d = r.data,
        g = t.data;
      usageTrace = trace = r.trace;
      $("#path").replaceChildren();
      $("#tree").replaceChildren();
      function link(node, container, num) {
        const b = document.createElement("button");
        b.textContent = node[3];
        b.dataset.id = node[0];
        b.onclick = () => tree(node[0]);
        if (num) {
          const a = document.createElement("span");
          a.textContent = num + " ›";
          b.append(a);
        }
        $(container).append(b);
      }
      g.path.forEach((n) => link(n, "#path"));
      for (const c of g.children) link(c.node, "#tree", c.count);
      const u = kind === "electricity" ? " kWh" : " 원자료 단위";
      $("#scope").textContent =
        g.path.map((n) => n[3]).join(" / ") +
        " · " +
        year +
        " · " +
        d.slots.length +
        "시간";
      $("#total").textContent = fmt(d.total) + u;
      const peak = d.stats?.[0];
      $("#info").textContent =
        "수집 " +
        d.observed.length +
        " / " +
        d.keys.length +
        "대 · 보정 합계 " +
        fmt(d.adjusted) +
        u +
        " · 완전 관측 최대 시각 " +
        (peak
          ? new Date(Date.parse(peak) + 32400000)
              .toISOString()
              .slice(5, 16)
              .replace("T", " ")
          : "없음");
      const series = [["관측값", d.slots.map((x) => x[1])]];
      if (fill !== "null") series.push(["보정값", d.slots.map((x) => x[3])]);
      lines(
        "#trend",
        d.slots.map((x) => x[0].slice(5, 16)),
        series,
        u,
      );
      meterNames = new Map(g.meters);
      const opts = g.meters.map(([i, label]) => new Option(label, i));
      $("#left").replaceChildren(...opts);
      $("#right").replaceChildren(
        new Option("같은 계량기 · " + (year === "2017" ? 2016 : 2017), "0"),
        ...g.meters.map(([i, label]) => new Option(label, i)),
      );
      $("#download").replaceChildren();
      curves();
    };
  });
}
function curves() {
  const l = +$("#left").value,
    r = +$("#right").value,
    y = +$("#year").value;
  const pair = [
    [l, y],
    [r || l, r ? y : 4033 - y],
  ];
  return task(async () => {
    const results = await Promise.all(
      pair.map(([i, yr]) =>
        request(
          "energy/curve?meterId=" +
            i +
            "&year=" +
            yr +
            "&count=" +
            (yr === 2016 ? 8784 : 8760),
        ),
      ),
    );
    return () => {
      trace = usageTrace.concat(...results.map((x) => x.trace));
      const axis = Array.from(
        { length: pair.every((p) => p[1] === 2017) ? 8760 : 8784 },
        (_, i) => calendar(pair.every((p) => p[1] === 2017) ? 2017 : 2016, i),
      );
      const sets = results.map(({ data: d }) => {
        const v = new Map(d.values.map(([i, x]) => [calendar(d.yr, i), x]));
        return [
          meterNames.get(d.id) + " · " + d.yr,
          axis.map((key) => v.get(key) ?? null),
        ];
      });
      lines(
        "#curve",
        axis,
        sets,
        $("#kind").value === "electricity" ? "kWh" : "원 단위",
      );
      $("#curveinfo").textContent =
        results
          .map(
            ({ data: d }) =>
              d.yr +
              "년 · 유효 " +
              fmt(d.values.filter((v) => v[1] != null).length) +
              " / " +
              fmt(d.length) +
              "시간",
          )
          .join("    |    ") + " · 평년 2월 29일은 해당 날짜 없음";
    };
  });
}
all("#kind,#year,#range,#fill").forEach(
  (el) => (el.onchange = () => tree(el.id === "kind" ? 1 : currentNode)),
);
all("#left,#right").forEach(
  (el) =>
    (el.onchange = () => {
      $("#download").replaceChildren();
      curves();
    }),
);
all("[data-export]").forEach(
  (b) =>
    (b.onclick = () =>
      task(async () => {
        const r = await request("energy/export", {
          meterId: +$("#left").value,
          year: +$("#year").value,
          format: b.dataset.export,
        });
        return () => {
          trace = r.trace;
          const d = r.data,
            a = document.createElement("a");
          a.textContent = d.valid + " / " + d.rows + " · 파일 저장";
          a.download = d.file;
          a.href = "download/" + d.file;
          $("#download").replaceChildren(a);
        };
      })),
);
