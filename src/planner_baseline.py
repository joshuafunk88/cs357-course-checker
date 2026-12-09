"""One-prompt baseline for the schedule: the model gets the same allowlisted sheet facts (people as F01... IDs) and must propose the whole term. No stages, no gates."""
import json
def run(parsed, teach, reqs, ids, term, year, load, llm, seed=101):
    par = "odd" if year % 2 else "even"; lines = []
    for c in parsed["catalog"]:
        if not c.get("usable"): continue
        who = [ids[p] for p in teach.get(c["row"], [])]
        lines.append(f'{"/".join(c["depts"])}-{c["number"]} | {c["name"]} | term: {c["semester"] or "?"} | every year: {c.get("every_year_raw")} | can teach: {", ".join(who) or "none listed"} | required for: {"; ".join(reqs.get(c["row"], [])) or "-"}')
    msg = [{"role": "system", "content": "You plan a university term schedule. Use only the table. Reply with JSON only."},
           {"role": "user", "content": f"Draft the {term} {year} schedule ({par}-numbered year: courses marked 'No (odd)' run only in odd years, 'No (even)' only in even years). Offer every course the table says runs in {term} that year. "
            f"Give each offered course one instructor from its 'can teach' list, at most {load} courses per instructor, or null if none can. Output {{\"offerings\": [{{\"course\": \"BIO-205\", \"instructor\": \"F01\"}}]}}.\n\n" + "\n".join(lines)}]
    r = llm.chat(msg, temperature=0.2, seed=seed)
    try: offerings = json.loads(r["content"]).get("offerings", []); ok = isinstance(offerings, list)
    except ValueError: offerings, ok = [], False
    return {"offerings": [o for o in offerings if isinstance(o, dict)] if ok else [], "valid_json": ok, "prompt_tokens": r["prompt_tokens"], "completion_tokens": r["completion_tokens"], "ms": r["ms"]}
