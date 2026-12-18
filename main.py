import os
import json
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from tavily import TavilyClient

import requests
from bs4 import BeautifulSoup

load_dotenv()

DIR = Path(__file__).parent / "data"
Countries = DIR / "countries.json"
Config = DIR / "config.json"
Gscroll = DIR / "results.json"

SYSTEM_PROMPT = """ You are a professional geographical informational validator. You will be given a country name & it's continent plus dedicated web search results about the country. Using only the information in those search results (don't invent anything by yourself), answer with strict JSON only (no markdown fences, no  preamble, no commentary). Here are the categories for which you need to return JSON. CATEGORIES:

{
"name" : "<string, echoed back>",
"continent" : "<string, echoed back>",
"language" : "<languages spoken in the country, max 2>",
"religion" : "<religion widely followed in the country>",
"capital" : "<capital city of the country>",
"known_for" : "<one thing the country is known for>",
"invention" : "<notable inventions by the country>",
"hdi" : "<HDI of the country>",
"currency" : "<currency of the country>",
"government" : "<type/form of government in country>"
}

Rules: 
    - Output only the JSON object nothing else.
    - if some fields have many answers like religion you might see christianity 84%, muslim 12% give the most widely followed religion to JSON
    - some categories might have a descriptive answer so for those pass most relevent 1-2 sentence
"""

# This tool will help load all the json files


def load_file(filename):
    with filename.open("r") as file:
        return json.load(file)

# This tool will help us to load our legendary scroll full of geographic knowledge


def load_results():
    if Gscroll.exists() and Gscroll.stat().st_size > 0:
        return json.loads(Gscroll.read_text(encoding="utf-8"))
    return {}

# This tool will help us save results in our Geographic Scroll of ultimate wisdom


def save_results(results):
    Gscroll.write_text(json.dumps(results, indent=2))

# This tool will check for any token limitations


def is_rate_limit_error(e):
    msg = str(e).lower()
    return "tokens per minute" in msg or "rate_limit" in msg or "429" in msg or "413" in msg


# This tool will let us know of any token exceedings
def with_retries(fn, max_retries=4, label=""):
    last_err = None
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            last_err = e
            if is_rate_limit_error(e):
                wait = 20 * (attempt + 1)
                print(f"  {label} rate limited (attempt {
                      attempt + 1}/{max_retries}); waiting {wait}s")
            else:
                wait = 2 ** attempt
                print(f"  {label} attempt {
                      attempt + 1}/{max_retries} failed ({e}); retrying in {wait}s")
            time.sleep(wait)
    raise last_err


# This tool will help us to find missing fields on web & getting the required results
def search(tavily, query: str) -> str:

    def _do():
        return tavily.search(
            query=query,
            search_depth="basic",
            topic="general",
            include_answer=False,
            include_raw_content=True,
            max_results=2
        )

    resp = with_retries(_do, label="tavily")
    results = resp.get("results", [])

    snippets = []
    for r in results:
        clean = " ".join(r.get("content", "").replace("#", "").split())[: 300]
        if clean:
            snippets.append(clean)

    return " | ".join(snippets) or "No Result"


# This tool will help clean the string for urls
def slug(text: str) -> str:
    return text.lower().strip().replace(" ", "-")

# This Tool will help extracting the url and getting the results


def extract_page(country):
    url = f"https://countries.world/{slug(country['continent'])}/{
        slug(country['name'])}"
    html = requests.get(url, timeout=10)
    html.encoding = "utf-8"
    soup = BeautifulSoup(html.text, "html.parser")
    sidebar = soup.find("aside") or soup.find(class_="sidebar")
    if not sidebar:
        return ""

    lines = []
    for row in sidebar.find_all(["tr", "div", "li"]):
        cells = [c.get_text(" ", strip=True) for c in row.find_all(
            ["th", "td", "dt", "dd"], recursive=False)]
        if len(cells) == 2 and cells[0] and cells[1]:
            lines.append(f"{cells[0]} : {cells[1]}")

    if not lines:
        dts = sidebar.find_all("dt")
        dds = sidebar.find_all("dd")
        for dt, dd in zip(dts, dds):
            lines.append(f"{dt.get_text(strip=True)} : {
                         dd.get_text(' ', strip=True)}")
    return "\n".join(lines) if lines else sidebar.get_text("\n", strip=True)

# This tool will check our config files and check if extracted results is missing any category for our countries


def missing_fields(conf, text: str) -> list[str]:
    text_low = text.lower()
    missing = []

    for name in conf['categories']:
        if name.lower() not in text_low:
            missing.append(name)

    return missing

# This tool will loop through our missing_fields :
# Check each field and run tavily search for each of them


def search_missing_fields(tavily, conf, country, missing: list[str]) -> list[str]:
    snippets = []
    category = conf["categories"]

    for name in missing:
        keyword = category[name]["search_keyword"]
        result_txt = search(tavily, f"{country['name']} {keyword}")
        snippets.append(f"{name}: {result_txt}")

    return snippets

# This tool will help us to get all the final webresults


def web_results(tavily, country, conf):
    raw_extract = extract_page(country)
    missing_cats = missing_fields(conf, raw_extract)
    search_data = search_missing_fields(tavily, conf, country, missing_cats)

    clean_extract = "\n".join(
        line.strip() for line in raw_extract.splitlines() if line.strip()
    )[:2500]

    parts = [clean_extract] + search_data
    web_contents = "\n".join(p for p in parts if p)

    category = conf["categories"]
    descriptions = {}

    for name in category:
        descriptions[name] = category[name]["description"]

    return (
        f"Web Contents:\n{web_contents}\n\n"
    )

# This tool will help extract json file using the client


def extract_json(llm, country, search_results):
    user_msg = (
        f"Country: {country['name']}\n"
        f"Continent: {country['continent']}\n"
        f"Search Results: \n{search_results}\n\n"
        "Return the JSON now"
    )

    def _do():
        return llm.chat.completions.create(
            model="geowizard",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
        )
    resp = with_retries(_do, label="llm")
    raw = (resp.choices[0].message.content or "").strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"parse_error": True, "raw_output": raw[:300]}

# This tool will actually connect both our engine, search engine & parse engine


def research(tavily, llm, country, conf):
    search_results = web_results(tavily, country, conf)
    return extract_json(llm, country, search_results)

# Main function


def main():
    tavily = TavilyClient()
    llm = OpenAI(base_url="http://localhost:20128/v1")
    countries_data = load_file(Countries)
    conf = load_file(Config)
    results = load_results()

    try:
        for country in countries_data:
            key = str(country["id"])
            existing = results.get(key)
            if existing and not existing.get("error") and not existing.get("parse_error"):
                continue
            print(f"[{country['id']}/47] researching {country['name']}...")
            try:
                record = research(tavily, llm, country, conf)
            except Exception as e:
                print(f"Error on {country['name']}: {e}")
                continue

            results[key] = record
            save_results(results)
            time.sleep(8)
    except KeyboardInterrupt:
        print(f"\n Stopped Early. {
              len(results)}/47 saved in {Gscroll} -- just re-run to resume.")
        return
    print(f"Done {len(results)}/47 countries in {Gscroll}")

    # for country in countries_data:


main()
