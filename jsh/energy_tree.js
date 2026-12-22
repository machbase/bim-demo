module.exports = function ({ api, read, json, template, fail, stamp, hour }) {
  const nodes = json("data/tree.json"),
    out = read("data/outdir").trim().replace(/'/g, "''");
  const meters = template("meters");
  const get = (i) => {
    const n = nodes[i - 1];
    if (!n || n[0] !== i) fail(400, "잘못된 노드");
    return n;
  };
  const kindOf = (ctx) => ctx.query("kind") || "electricity";
  function leaves(id, k) {
    const n = get(id);
    if (n[2] === "METER") return n[4] === k ? [n] : [];
    return nodes
      .filter((v) => v[1] === id)
      .reduce((a, b) => a.concat(leaves(b[0], k)), []);
  }
  function yearOf(v) {
    const y = Number(v || 2017);
    if (![2016, 2017].includes(y)) fail(400, "연도 확인");
    return y;
  }
  function metric(id) {
    if (get(id)[2] !== "METER") fail(400, "계량기를 선택하세요.");
  }
  api("energy/tree", (ctx) => {
    const id = Number(ctx.query("parentId") || 1),
      k = kindOf(ctx);
    let n = get(id),
      path = [];
    while (n) {
      path.unshift(n);
      n = n[1] ? get(n[1]) : null;
    }
    const children = nodes
      .filter((n) => n[1] === id)
      .map((n) => ({ node: n, count: leaves(n[0], k).length }))
      .filter((v) => v.count);
    return {
      path,
      children,
      meters: leaves(id, k).map((n) => [n[0], get(n[1])[3]]),
    };
  });
  api("energy/usage", (ctx, sql) => {
    const id = Number(ctx.query("nodeId") || 1),
      k = kindOf(ctx),
      year = yearOf(ctx.query("year")),
      fill = ctx.query("fill") || "null";
    const first = Date.parse(year + "-01-01T00:00:00+09:00");
    const start = Number(ctx.query("start") || 0),
      size = year === 2016 ? 8784 : 8760,
      count = Number(ctx.query("count") || size);
    const policies = { linear: "LINEAR MAX GAP 3h", null: "NULL", zero: "0" };
    if (
      !Number.isInteger(start) ||
      !Number.isInteger(count) ||
      start < 0 ||
      count < 1 ||
      start + count > size ||
      !["linear", "zero", "null"].includes(fill)
    )
      fail(400, "조회 범위 확인");
    const keys = sql("하위 계량기", meters, {
      root_id: get(id)[0],
      meter_kind: k,
    }).map((r) => r[0]);
    if (!keys.length || keys.some((t) => !/^BDG2\.M\d+$/.test(t)))
      fail(400, "이 종류의 계량기가 없습니다.");
    const list = keys.map((t) => "'" + t + "'").join(","),
      t0 = stamp(first + start * hour),
      t1 = stamp(first + (start + count) * hour);
    const scope =
      " FROM ET_USAGE WHERE name IN (" +
      list +
      ") AND time>=TO_DATE(:t0) AND time<TO_DATE(:t1)";
    const raw =
      "SELECT time AS bucket, KSUM(value) AS v, COUNT(*) AS n" +
      scope +
      " GROUP BY time ORDER BY bucket";
    // The meter list also supplies EXPECT KEYS, including meters without readings.
    const rows = sql("재귀 계층과 TAG 관측 합계", template("tree"), {
      root_id: id, meter_kind: k, t0, t1,
    });
    const slots = Array.from({ length: count }, (_, i) => [
      stamp(first + (i + start) * hour),
      null,
      0,
      null,
      0,
    ]);
    for (const [t, v, n] of rows) {
      const i =
        (Date.parse(JSON.parse(JSON.stringify(t))) - first) / hour - start;
      slots[i][1] = v;
      slots[i][2] = n;
      slots[i][3] = v;
    }
    const stats = sql(
      "완전 관측 시각의 극값과 첫 값",
      "SELECT ARG_MAX(bucket,v),ARG_MIN(bucket,v),FIRST_NOT_NULL(v),KSUM(v) FROM (" +
        raw +
        ") hours WHERE n=" +
        keys.length,
      { t0, t1 },
    )[0];
    const observed = sql("수집 계량기", "SELECT DISTINCT name" + scope, {
      t0,
      t1,
    }).map((r) => r[0]);
    if (fill !== "null" || count <= 168) {
      const batch = Math.max(1, Math.floor(40000 / count));
      for (const s of slots) s[3] = null;
      for (let offset = 0; offset < keys.length; offset += batch) {
        const group = keys.slice(offset, offset + batch),
          names = group.map((t) => "'" + t + "'").join(",");
        const samples = sql(
          "결측 정책",
          "SELECT name,time AS bucket,MAX(value) AS v" +
            scope.replace(list, names) +
            " SAMPLE BY 1h FROM TO_DATE(:t0) TO TO_DATE(:t1) FILL(" +
            policies[fill] +
            ") EXPECT KEYS(" +
            names +
            ") ORDER BY name,bucket",
          { t0, t1 },
        );
        if (samples.length !== count * group.length)
          fail(503, "기대 계량기 수 불일치");
        for (const [, t, v] of samples) {
          if (v == null) continue;
          const s =
            slots[
              (Date.parse(JSON.parse(JSON.stringify(t))) - first) / hour - start
            ];
          s[3] = (s[3] || 0) + v;
          s[4]++;
        }
      }
    } else for (const s of slots) s[4] = s[2];
    const sum = (i) =>
      slots.some((s) => s[i] != null)
        ? slots.reduce((a, s) => a + (s[i] || 0), 0)
        : null;
    return {
      id,
      year,
      keys,
      observed,
      fill,
      stats,
      total: sum(1),
      adjusted: sum(3),
      slots,
    };
  });
  api("energy/curve", (ctx, sql) => {
    const id = Number(ctx.query("meterId")),
      yr = yearOf(ctx.query("year"));
    metric(id);
    const start = Number(ctx.query("start") || 0),
      count = Number(ctx.query("count") || 168),
      stride = Number(ctx.query("stride") || 1);
    if (
      ![start, count, stride].every(Number.isSafeInteger) ||
      start < 0 ||
      count < 1 ||
      stride < 1 ||
      stride > 8784 ||
      start + (count - 1) * stride >= (yr === 2016 ? 8784 : 8760)
    )
      fail(400, "슬라이스 범위 확인");
    const slice = "ARRAY_SLICE(curve,?,?,?)";
    const [length, size, mask] = sql(
      "연간 배열",
      "SELECT ARRAY_LENGTH(curve),ARRAY_LENGTH(" +
        slice +
        "),ARRAY_VALID_MASK(" +
        slice +
        ") FROM ET_ANNUAL WHERE meter_id=? AND yr=?",
      [start, count, stride, start, count, stride, id, yr],
    )[0];
    const values = sql(
      "시간 위치",
      "SELECT I.slot_no,ARRAY_AT(A.curve,I.slot_no) AS v FROM ET_ANNUAL A,ET_AXIS I WHERE A.yr=I.yr AND A.meter_id=? AND A.yr=? AND I.slot_no>=? AND I.slot_no<=? ORDER BY I.slot_no",
      [id, yr, start, start + (count - 1) * stride],
    ).filter((r, i) => i % stride === 0);
    return { id, yr, length, size, mask, values };
  });
  api(
    "energy/export",
    (ctx, sql, trace, exec) => {
      const b = ctx.request.body || {},
        id = Number(b.meterId),
        yr = yearOf(b.year),
        ext = b.format;
      metric(id);
      if (!["npy", "npz"].includes(ext)) fail(400, "형식 확인");
      const file = "meter-" + id + "-" + yr + "-" + Date.now() + "." + ext,
        path = out + "/" + file;
      const q =
        "SELECT A.meter_id,A.yr,I.slot_no,ARRAY_AT(A.curve,I.slot_no) AS v FROM ET_ANNUAL A,ET_AXIS I WHERE A.yr=I.yr AND A.meter_id=" +
        id +
        " AND A.yr=" +
        yr +
        " ORDER BY I.slot_no";
      exec("내보내기", "COPY (" + q + ") TO FILE '" + path + "' FORMAT " + ext);
      const opts = ext === "npz" ? ",'arrays_as_columns=true'" : "";
      const [rows, valid, total] = sql(
        "왕복 확인",
        "SELECT COUNT(*),COUNT(v),KSUM(v) FROM READ('" +
          path +
          "','format=" +
          ext +
          "','nan_as_null=true'" +
          opts +
          ")",
      )[0];
      return { file, rows, valid, total };
    },
    "post",
  );
};
