import time

import duckdb

t = time.time()
con = duckdb.connect()
con.execute("SET threads=4")
con.execute("SET memory_limit='6GB'")
n = con.execute(
    """
    SELECT count(*)
    FROM read_csv_auto(
        'datos/crudo/steam_reviews_2021.csv',
        header=true,
        delim=',',
        quote='"',
        escape='"',
        ignore_errors=true,
        sample_size=200000
    )
    """
).fetchone()[0]
print("filas", n, "segundos", round(time.time() - t, 1))
con.close()
