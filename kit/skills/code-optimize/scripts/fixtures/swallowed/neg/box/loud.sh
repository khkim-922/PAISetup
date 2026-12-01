#!/bin/sh
# 표본 — 실패를 알리고 멈춘다.
ls missing || exit 1
