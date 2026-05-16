import json
import psycopg2
from shapely.geometry import shape

# -------------------------------
# DATABASE CONNECTION
# -------------------------------
conn = psycopg2.connect(
    dbname="wastemanagement",
    user="postgres",
    password="pavithra7306",
    host="localhost",
    port="5432"
)
cur = conn.cursor()

# -------------------------------
# IMPORT CLUSTER FUNCTION
# -------------------------------
def import_cluster_geojson(file_path, table_name):
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    count = 0
    for feature in data["features"]:
        props = feature["properties"]
        geom_wkt = shape(feature["geometry"]).wkt

        mapped_props = props.copy()

        # Remove id to avoid duplicate primary key
        if 'id' in mapped_props:
            mapped_props.pop('id')

        # Ensure required fields exist (or allow NULL if DB allows)
        if 'name' not in mapped_props:
            mapped_props['name'] = None

        columns = list(mapped_props.keys()) + ["geom"]
        values = list(mapped_props.values()) + [f"SRID=4326;{geom_wkt}"]

        col_sql = ",".join(columns)
        val_sql = ",".join(["%s"] * len(values))

        sql = f"INSERT INTO {table_name} ({col_sql}) VALUES ({val_sql})"
        cur.execute(sql, values)
        count += 1

    conn.commit()
    print(f"✅ Inserted {count} records into {table_name}")

# -------------------------------
# RUN CLUSTER IMPORT
# -------------------------------
import_cluster_geojson(r"C:\pavithra\django project\palakkadewastemanagement\palakkade\static\geojson\cluster.geojson", "palakkade_cluster")

cur.close()
conn.close()
