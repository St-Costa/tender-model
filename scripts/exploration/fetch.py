import json, sys, urllib.request, urllib.error, time
country, maxn, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
FIELDS = ["publication-number","buyer-country","notice-type","procedure-type","contract-nature",
 "classification-cpv","received-submissions-type-code","received-submissions-type-val",
 "tender-value","tender-value-lowest","tender-value-highest","estimated-value-lot","estimated-value-proc",
 "result-value-lot","result-value-notice","winner-name","winner-identifier","winner-size","winner-country",
 "organisation-name-tenderer","tender-rank","award-criterion-type-lot","result-lot-identifier","identifier-lot",
 "framework-agreement-lot","buyer-name","tender-value-cur","winner-decision-date"]
q = f"classification-cpv=45* AND notice-type in (can-standard, can-social, can-desg) AND buyer-country={country} AND publication-date>=20250101 AND publication-date<=20251231"
res, token = [], None
while len(res) < maxn:
    body = {"query": q, "fields": FIELDS, "limit": 250, "paginationMode": "ITERATION"}
    if token: body["iterationNextToken"] = token
    req = urllib.request.Request("https://api.ted.europa.eu/v3/notices/search", data=json.dumps(body).encode(), headers={"Content-Type":"application/json"})
    for attempt in range(8):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=90)); break
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(5*(attempt+1))
    ns = d.get("notices", [])
    for n in ns: n.pop("links", None)
    res += ns
    token = d.get("iterationNextToken")
    if not ns or not token: break
    time.sleep(1.5)
json.dump(res[:maxn], open(out, "w"))
print(country, len(res[:maxn]))
