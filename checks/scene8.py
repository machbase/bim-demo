"""장면 8 촬영용. 같은 벡터와 검색어로 정확 검색과 HNSW 실행 경로를 비교한다."""

import os
import subprocess
from uuid import uuid4

from loader.neo import embed, query, root, url


def explain(statement, vector):
    # Neo의 explain은 바인드를 받지 않는다. embed()가 직렬화한 숫자 배열만 넣는다.
    neo = root / ".cache/neo/50766201477/machbase-neo-v8.7.5-snapshot-linux-amd64/machbase-neo"
    result = subprocess.run(
        [
            str(neo), "shell", "-server", url, "-user", "sys",
            "-password", os.environ["BEMS_DB_PASSWORD"], "explain", "-f",
            statement.replace("?", "'" + vector.replace("'", "''") + "'"),
        ],
        text=True, capture_output=True,
    )
    if result.returncode:
        raise RuntimeError("Neo explain -f 실행 실패")
    for line in result.stdout.splitlines():
        if line.strip().startswith(("VECTOR SEARCH (", "SEARCH ACCESS (", "SEARCH WORK (")):
            print("  " + line.strip())
    return result.stdout


def main():
    if not os.getenv("BEMS_DB_PASSWORD"):
        raise SystemExit("BEMS_DB_PASSWORD를 설정하세요.")
    terms = ["1층", "2층"]
    vectors = embed(terms)
    table = "SCENE8_" + uuid4().hex[:8].upper()
    index = table + "_V"
    query(f"""CREATE TRANSACTION TABLE {table} (
        node_id LONG PRIMARY KEY, code VARCHAR(128),
        embedding VECTOR(1024) PROPERTY(EMBEDDING_SPACE='bems-node-bge-m3')
    )""")
    try:
        query(f"""INSERT INTO {table} SELECT node_id,code,embedding
            FROM ONT_NODE WHERE embedding IS NOT NULL""")
        print("복사한 벡터 수", query(f"SELECT COUNT(*) FROM {table}")[0][0])
        ddl = f"CREATE INDEX {index} ON {table}(embedding) INDEX_TYPE HNSW DISTANCE=COSINE"
        print(ddl)
        query(ddl)
        query(f"ALTER INDEX {index} WAIT TIMEOUT 60")
        for term, vector in zip(terms, vectors):
            results = {}
            for mode, access in [("EXACT", "EXACT"), ("AUTO", "ANN_DIRECT")]:
                sql = f"""SELECT R.node_id,R.code FROM VECTOR_SEARCH(
                    TABLE {table} AS N, VECTOR N.embedding,
                    QUERY_VECTOR TO_VECTOR(?,1024), SPACE 'bems-node-bge-m3',
                    METRIC COSINE, MODE {mode}, TOP_K 3) R"""
                results[mode] = query(sql, [vector])
                print(term, mode, results[mode])
                plan = explain(sql, vector)
                if f"ACTUAL={access};" not in plan or (
                    mode == "AUTO" and "VECTOR SEARCH (HNSW;" not in plan
                ):
                    raise RuntimeError(f"{term} {mode} 실행 경로를 확인하세요.")
            print("상위 3개 순서 일치", results["EXACT"] == results["AUTO"])
    finally:
        query(f"DROP TABLE {table}")


if __name__ == "__main__":
    main()
