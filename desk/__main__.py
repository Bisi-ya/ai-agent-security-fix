"""Start the Approval Desk:  python -m desk   (add --no-browser to skip opening the page)"""

import sys

from .server import main

main(open_browser="--no-browser" not in sys.argv)
