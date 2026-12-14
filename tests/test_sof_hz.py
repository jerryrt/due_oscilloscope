"""The measured MCK at the spans a board really reaches.

`sof_hz.h` run on the host, against Python's unbounded integers. The
defect it replaced multiplied MCK by the whole span and passed 2^64
after 57 hours: two boards up 15.9 days reported 9.8 MHz.
"""
import os
import subprocess

import pytest

import hostcc

pytestmark = [pytest.mark.smoke,
              pytest.mark.skipif(hostcc.cc() is None,
                                 reason="no host C compiler")]

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(os.path.dirname(HERE), "lib", "due_shared", "src")
HOUR_MS = 3_600_000
WRAP_MS = 1 << 32                       # the frame count's wrap, 49.7 days

MAIN = r"""
#include <inttypes.h>
#include <stdio.h>
#include "sof_hz.h"
int main(void)
{
	uint32_t mck, frames;
	uint64_t us;
	while (scanf("%" SCNu32 " %" SCNu32 " %" SCNu64, &mck, &frames, &us) == 3)
		printf("%" PRIu32 "\n", sof_mck_hz(mck, frames, us));
	return 0;
}
"""


@pytest.fixture(scope="module")
def sof_hz(tmp_path_factory):
    d = tmp_path_factory.mktemp("sof")
    src, exe = d / "main.c", d / "sof"
    src.write_text(MAIN, encoding="utf-8")
    build = subprocess.run([hostcc.cc(), "-std=c11", "-Wall", "-Wextra",
                            "-Werror", *hostcc.sanitize_flags(), "-I", SHARED,
                            "-o", str(exe), str(src)],
                           capture_output=True, text=True, env=hostcc.cc_env())
    assert build.returncode == 0, build.stderr

    def run(cases):
        text = "".join("%d %d %d\n" % c for c in cases)
        out = subprocess.run([str(exe)], input=text, capture_output=True,
                             text=True, check=True, env=hostcc.cc_env())
        return [int(v) for v in out.stdout.split()]
    return run


@pytest.mark.parametrize("mck", [84_000_000, 90_000_000])
@pytest.mark.parametrize("ppm", [-30, -7, 0, 12, 500])
def test_the_figure_holds_at_every_span(sof_hz, mck, ppm):
    spans = [60_000, HOUR_MS, 56 * HOUR_MS, 58 * HOUR_MS, 16 * 24 * HOUR_MS,
             WRAP_MS - 1, WRAP_MS + 5, 3 * WRAP_MS + 12345, 365 * 24 * HOUR_MS]
    us = [f * (1_000_000 + ppm) // 1000 for f in spans]
    got = sof_hz([(mck, f % WRAP_MS, u) for f, u in zip(spans, us)])
    for f, u, hz in zip(spans, us, got):
        assert abs(hz - mck * u // (f * 1000)) <= 1, f"{f / HOUR_MS / 24:.1f} days"


def test_the_two_boards_that_showed_it(sof_hz):
    """Their own counters at 15.97 days, where they said 9.80 MHz."""
    got = sof_hz([(90_000_000, 1380020260, 1380011156979),
                  (90_000_000, 1380014460, 1380000940992)])
    assert [round(hz / 90 - 1e6, 1) for hz in got] == [-6.6, -9.8]


def test_no_frames_is_no_figure(sof_hz):
    assert sof_hz([(90_000_000, 0, 60_000_000), (90_000_000, 0, 0)]) == [0, 0]
