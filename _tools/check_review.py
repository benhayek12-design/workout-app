"""Check that Ben can fetch the current review build without a portal login."""

from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, build_opener

SITE = "https://workout-review-ben12.woodsyfrond8192.chatgpt.site/"
DIST = Path(__file__).resolve().parents[1] / "app" / "dist"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def main():
    index = DIST / "index.html"
    assets = sorted(p for p in (DIST / "assets").rglob("*") if p.is_file())
    if not index.exists() or not assets or 'src="/assets/' not in index.read_text():
        raise SystemExit("In app/, run npm run build -- --base=/ first.")

    # A login page can return HTTP 200. Require the actual HTML and assets,
    # including every lazy-loaded statue. Do not follow sign-in redirects.
    client = build_opener(NoRedirect)
    for path in [index, *assets]:
        url = SITE if path == index else SITE + quote(path.relative_to(DIST).as_posix())
        expected = path.read_bytes()
        try:
            with client.open(url, timeout=30) as response:
                if response.status != 200 or response.read(len(expected) + 1) != expected:
                    raise SystemExit(f"Review build mismatch at {url}")
        except (URLError, TimeoutError) as error:
            raise SystemExit(f"Cannot verify anonymous access to {url} ({error})") from error

    print(f"Verified {SITE} without sign-in. HTML and {len(assets)} assets match.")


if __name__ == "__main__":
    main()
