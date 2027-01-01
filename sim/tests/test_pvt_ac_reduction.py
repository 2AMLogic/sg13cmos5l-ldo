"""Each PVT row builder opens every trace in a nine-trace deck once."""

import sys
import unittest
from pathlib import Path
from unittest import mock

BENCH = Path(__file__).resolve().parents[1] / "ldo-cmos5l-pvt-sweep"
sys.path.insert(0, str(BENCH))

import reduce  # noqa: E402


class TraceReads(unittest.TestCase):
    def test_one_read_per_trace(self):
        unit = dict(core="redrawn", mos="tt", res="typ", temp=27, vin=3.3, esr=0, cc=1)
        out = Path("out")
        loopgain = "".join(f"{i + 1} {100.5 - i} {i + 1} -90\n" for i in range(201))
        psrr = "".join(f"{10 ** (i / 20)} {i}\n" for i in range(161))
        for name, builder, trace in (("loopgain", reduce.lg_rows, loopgain),
                                     ("psrr", reduce.psrr_rows, psrr)):
            opened = mock.mock_open(read_data=trace)
            with self.subTest(bench=name), mock.patch("builtins.open", opened):
                self.assertEqual(len(builder(unit, out)), 9)
                self.assertCountEqual(
                    [call.args[0] for call in opened.call_args_list],
                    [out / f"{name}_l{n}_c{m}.dat" for n in range(3) for m in range(3)])
