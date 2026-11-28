"""Download the F1DB CSV release (CC BY 4.0) into data/."""
import urllib.request, zipfile, io, pathlib
URL = "https://github.com/f1db/f1db/releases/latest/download/f1db-csv.zip"
out = pathlib.Path("data"); out.mkdir(exist_ok=True)
z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(URL).read()))
for n in ["f1db-races-qualifying-results.csv", "f1db-races.csv", "f1db-constructors.csv", "f1db-circuits.csv"]:
    (out / n).write_bytes(z.read(n)); print("saved", n)
