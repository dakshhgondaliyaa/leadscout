import requests

query = """
[out:json][timeout:25];
(
  node["shop"="supermarket"](around:1000,21.1702,72.8311);
way["shop"="supermarket"](around:1000,21.1702,72.8311);
node["shop"="convenience"](around:1000,21.1702,72.8311);
way["shop"="convenience"](around:1000,21.1702,72.8311);
node["shop"="grocery"](around:1000,21.1702,72.8311);
way["shop"="grocery"](around:1000,21.1702,72.8311);
);
out center;
"""
headers = {"User-Agent": "LeadScout-CLI-Tool/1.0 (github.com/dakshhgondaliyaa/leadscout)"}
response = requests.post("https://overpass-api.de/api/interpreter", data={"data": query}, headers=headers)
print(response.status_code)
print(response.text[:200])
