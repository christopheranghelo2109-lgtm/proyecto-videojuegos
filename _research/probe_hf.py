import time

import duckdb

BASE = (
    "https://huggingface.co/api/datasets/"
    "GianLucaSpagnolo/Steam_Reviews_Dataset_2021/parquet/default/train/0.parquet"
)

con = duckdb.connect()
con.execute("INSTALL httpfs")
con.execute("LOAD httpfs")
con.execute("SET enable_progress_bar=false")

start = time.time()
rows = con.execute(
    "SELECT language, count(*) AS n FROM read_parquet(?) GROUP BY 1 ORDER BY n DESC",
    [BASE],
).fetchall()
print("segundos", round(time.time() - start, 1))
for lang, n in rows:
    print(f"{lang!r}: {n}")
