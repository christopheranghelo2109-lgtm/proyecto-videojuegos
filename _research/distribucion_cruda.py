import duckdb

con = duckdb.connect()
q = con.execute(
    """
    SELECT recommended, count(*) AS n
    FROM read_parquet('datos/crudo/resenas_es.parquet')
    GROUP BY 1
    ORDER BY 1
    """
).fetchall()
total = sum(n for _, n in q)
print(q)
print("total", total)
for r, n in q:
    print(r, n, round(n / total * 100, 2))
con.close()
