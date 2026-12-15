"""Move the game from one finished battle to the next one, on a private display.

Three screens follow a battle on this build:

  * Elite Loot: five face-down cards, "Please select a skill card". Tap one card,
    then Confirm. The ad button ("Watch ad to select a card again") is never
    touched.
  * Defeat: Back to the stage list, then Battle again.
  * Starter Pack popup: appears over the stage list and swallows the Battle tap.
    Close it with its X, then tap Battle again.

  python recon/nextrun.py --display 7
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engine"))

import agentplay as A  # noqa: E402

ELITE_TOP_CARD = (540, 792)
ELITE_CONFIRM = (540, 1898)
BACK = (157, 1881)
BATTLE = (540, 1930)
POPUP_X = (975, 446)


def mean(png: Path, crop: str) -> tuple[int, int, int]:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-vf",
                        f"{crop},scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, check=False)
    return tuple(r.stdout[:3])  # type: ignore[return-value]


def shot(d: int, tag: str) -> Path:
    p = A.OUT / f"nextrun_{tag}.png"
    A.capture_to(p, d)
    return p


def tap(d: int, xy: tuple[int, int], label: str) -> None:
    A.adb("shell", "input", "-d", str(d), "tap", str(xy[0]), str(xy[1]))
    print(f"  tap {label} {xy}", flush=True)
    time.sleep(1.0)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--display", type=int, required=True)
    args = ap.parse_args(argv)
    A.resolve_serial()
    d = args.display

    # The "Rewards x2" button and the Back button are only on the result screen.
    # Both are bright there and almost black over the Elite Loot panel; that pair
    # of tests is what separates the two, because brightness alone did not:
    # the result screen's bottom band reads (105,44,119) but a dark gap under it
    # reads sum 15, which once sent the defeat screen down the Elite Loot path.
    p = shot(d, "a")
    rewards = mean(p, "crop=200:80:440:1840")
    back = mean(p, "crop=280:90:60:1840")
    header = mean(p, "crop=880:90:100:400")
    print(f"rewards {rewards}  back {back}  header {header}", flush=True)

    if sum(rewards) < 60 and back[2] < 45:
        print("Elite Loot: take the top card, then Confirm", flush=True)
        tap(d, ELITE_TOP_CARD, "elite card")
        time.sleep(2.5)
        tap(d, ELITE_CONFIRM, "elite confirm")
        return 0

    print("Defeat or stage: Back, then Battle", flush=True)
    tap(d, BACK, "back")
    time.sleep(4.0)
    tap(d, BATTLE, "battle")
    time.sleep(7.0)
    q = shot(d, "b")
    r, g, b = mean(q, "crop=880:90:100:400")
    if r > 90 and r > b + 20:
        print(f"popup over the stage list ({r},{g},{b}): close it, then Battle", flush=True)
        tap(d, POPUP_X, "popup x")
        time.sleep(3.0)
        tap(d, BATTLE, "battle again")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
