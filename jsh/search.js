// Loaded as a JSH module. Only the four known intents may select a query.
const http = require("http");
const agent = new http.Agent();
function model(endpoint, input, trace) {
  const start = Date.now();
  const r = http.request("http://127.0.0.1:21434/api/" + endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
  });
  r.write(JSON.stringify(input));
  const res = agent.raw.do(r.raw);
  try {
    if (!res.ok) throw new Error("모델을 사용할 수 없습니다.");
    return res.json();
  } finally {
    res.close();
    trace.push({ name: input.model, ms: Date.now() - start });
  }
}
function classify(question, trace) {
  const choices = [
    "SPACE_POINTS",
    "EQUIP_IMPACT",
    "NIGHT_RULE",
    "EUI_RANK",
    "UNSUPPORTED",
  ];
  const format = {
    type: "object",
    properties: { intent: { type: "string", enum: choices } },
    required: ["intent"],
  };
  const response = model(
    "generate",
    {
      model: "qwen2.5:1.5b",
      format,
      stream: false,
      options: { temperature: 0, num_predict: 48 },
      prompt:
        "질문을 분류해 JSON intent만 출력하세요. 실 사용량 및 온도 SPACE_POINTS, 공조기 영향 EQUIP_IMPACT, 야간 누수 과소비 NIGHT_RULE, 면적당 전력 순위 EUI_RANK, 그 외 UNSUPPORTED. 질문: " +
        question,
    },
    trace,
  );
  const obj = JSON.parse(response.response);
  if (!choices.includes(obj.intent)) throw new Error("모델 분류 형식 오류");
  return obj.intent;
}
function search(text, sql, trace) {
  const vector = model("embed", { model: "bge-m3", input: [text] }, trace)
    .embeddings[0];
  if (vector.length !== 1024) throw new Error("임베딩 차원 오류");
  const query =
    "SELECT R.node_id,R.code,R.__SEARCH_SCORE FROM HYBRID_SEARCH(TABLE ONT_NODE AS N, VECTOR N.embedding,TEXT N.search_text, QUERY_VECTOR TO_VECTOR(?,1024), QUERY_TEXT ?, SPACE 'bems-node-bge-m3',METRIC COSINE,MODE EXACT,VECTOR_CANDIDATES 50,TEXT_CANDIDATES 50,FILTER(N.node_class IN ('bot:Storey','bot:Space','brick:AHU','brick:VAV')),TOP_K 3) R ORDER BY R.__SEARCH_SCORE DESC,R.node_id";
  return sql("엔티티 연결", query, [JSON.stringify(vector), text]).map(
    ([id, code, score]) => ({ id, code, score }),
  );
}
module.exports = { classify, search };
