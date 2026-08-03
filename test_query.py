from leadscout.osm_client import geocode_location, KEYWORD_TAG_MAP

keyword = "grocery"
radius = 1000
lat = 21.1702
lon = 72.8311

tags = KEYWORD_TAG_MAP.get(keyword.lower(), [f'name~"{keyword}",i'])

query_parts = []
for tag in tags:
    if "~" in tag:
        k, v = tag.split("~")
        query_parts.append(f'node[{k}~{v}](around:{radius},{lat},{lon});\n')
        query_parts.append(f'way[{k}~{v}](around:{radius},{lat},{lon});\n')
    else:
        k, v = tag.split("=")
        query_parts.append(f'node["{k}"="{v}"](around:{radius},{lat},{lon});\n')
        query_parts.append(f'way["{k}"="{v}"](around:{radius},{lat},{lon});\n')

query_body = "".join(query_parts)
overpass_query = f"""
[out:json][timeout:25];
(
  {query_body}
);
out center;
"""
print(overpass_query)
