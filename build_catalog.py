import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from dotenv import load_dotenv
from mapping import COUNTRIES, GENRES, LANGUAGES

load_dotenv()


def read_list(path):        # Part 1 → returns list of (title, year)
    text = Path(path).read_text(encoding="utf-8")
    lines = text.splitlines()
    lines = [line.strip() for line in lines]
    lines = [line for line in lines if not line.startswith("#")]
    return [(line.split("|")[0].strip(), line.split("|")[1].strip()) for line in lines if "|" in line]

def ask_omdb(title, year):  # Part 2 → returns one OMDb answer (dict)
    api_key = os.environ.get("OMDB_API_KEY")
    if not api_key:
        raise ValueError("OMDB_API_KEY is not set in .env")
    if title.startswith("tt"):
        params = {"i": title, "apikey": api_key}
    else:
        params = {"t": title, "y": year, "type": "movie", "apikey": api_key}

    url = "http://www.omdbapi.com/?" + urlencode(params)

    try:
        with urlopen(url, timeout=15) as response:
            return json.load(response)
    except OSError:
        return {"Response": "False", "Error": "network error"}
def convert(raw, unknown):  # Part 3 → returns one catalog answer (dict)
    catalog = {}
    catalog["title"] = raw["Title"]
    catalog["year"] = int(raw["Year"][:4])
    catalog["minutes"] = int(raw["Runtime"].split()[0])
    catalog["genres"] = translate(raw["Genre"], GENRES, "Genre", unknown)
    catalog["countries"] = translate(raw["Country"], COUNTRIES, "Country", unknown)
    catalog["languages"] = translate(raw["Language"], LANGUAGES, "Language", unknown)
    catalog["source"] = f"https://www.imdb.com/title/{raw['imdbID']}/"
    return catalog    

def translate(text, table, kind, unknown):
    result = []
    for word in text.split(","):
        word = word.strip()
        if not word:
            continue
        if word in table:
            result.append(table[word])
        else:
            unknown.add(f"{kind}: {word}")
    return result        

def main():                 # glues everything together
    """
    results = read_list("list_movies.txt")
    found_movies = []
    missing_movies = []
    for title, year in results:
        omdb_result = ask_omdb(title, year)
        if omdb_result.get("Response") == "True":
            found_movies.append(omdb_result)
            print(f"Found: {omdb_result.get('Title', 'Unknown Title')} ({omdb_result.get('Year', 'Unknown Year')}) ({omdb_result.get('imdbID', 'Unknown ID')})")
        else:
            missing_movies.append((title, year, omdb_result.get("Error", "unknown error")))
    Path("omdb_raw.json").write_text(json.dumps(found_movies, ensure_ascii=False, indent=2), encoding="utf-8")        
    print(f"Found {len(found_movies)} movies in list_movies.txt")
    #print(found_movies[:3])
    print(f"Missing {len(missing_movies)} movies in list_movies.txt")
    for title, year, error in missing_movies:
        print(f"{title} ({year}): {error}")
    """
    
    raw_data = json.loads(Path("omdb_raw.json").read_text(encoding="utf-8"))
    unknown = set()
    catalog_data = [convert(raw, unknown) for raw in raw_data]
    
    if unknown:
        print("No translation for:", sorted(unknown))
        return  
    Path("catalog.json").write_text(json.dumps(catalog_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Converted {len(catalog_data)} movies to catalog.json")    

if __name__ == "__main__":
    main()
