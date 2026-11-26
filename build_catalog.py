import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from dotenv import load_dotenv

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
        
def main():                 # glues everything together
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

if __name__ == "__main__":
    main()
