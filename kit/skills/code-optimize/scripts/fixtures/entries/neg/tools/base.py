"""표본 — 인자 오류를 돌려 받는 바탕 파서를 내주는 모듈."""
import argparse


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise SystemExit(2)


def base_parser(prog: str) -> Parser:
    return Parser(prog=prog)
