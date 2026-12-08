"""표본 — 시험 몸 안에서 add_help=False 파서를 짓는다. 이 파일의 입구(__main__)는 unittest 라 그 파서는 입구 약속이 아니다."""
import argparse
import unittest


class T(unittest.TestCase):
    def test_parser(self):
        p = argparse.ArgumentParser(add_help=False)
        p.add_argument("--x")
        self.assertIsNone(p.parse_args([]).x)


if __name__ == "__main__":
    unittest.main()
