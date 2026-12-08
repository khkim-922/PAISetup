"""표본 — __main__ 이 부르는 main 이 add_help=False 파서를 짓는다. 이 파일의 입구가 도움말을 끈다."""
import argparse


def main():
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--x")
    print(p.parse_args().x)


if __name__ == "__main__":
    main()
