"""Publish a complete snapshot once, or watch for daily and input changes."""
import argparse
from .inference.service import service


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watch", action="store_true")
    args = parser.parse_args()
    if args.watch:
        service._run()
    else:
        print(service.check(force=True))


if __name__ == "__main__":
    main()
