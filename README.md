# helioconvrt.com

- `site/`: the website, served as it is.
- `feed/`: reads public contract data (Find a Tender, SAM.gov, CanadaBuys, AusTender, Tasmanian tenders). `python3 feed/run.py FOLDER` does one refresh.
- `.github/workflows/contracts.yml`: refreshes about every 15 minutes (each run starts the next) and saves it to the `data` branch.
- `netlify/`: `/live/*` serves that data; the edge function passes the visitor's country and state to the page.
