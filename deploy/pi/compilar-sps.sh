#!/usr/bin/env bash
# Compila o sps-repetido.so para o Raspberry Pi (64 e 32 bits). Rodar num PC com os compiladores cruzados
# (sudo apt install gcc-aarch64-linux-gnu gcc-arm-linux-gnueabihf) ou no próprio Pi com "cc".
set -euo pipefail
cd "$(dirname "$0")"
FLAGS=(-shared -fPIC -O2 -Wall -Wextra -s)
if command -v aarch64-linux-gnu-gcc >/dev/null; then aarch64-linux-gnu-gcc "${FLAGS[@]}" -o sps-repetido-arm64.so sps-repetido.c -ldl; fi
if command -v arm-linux-gnueabihf-gcc >/dev/null; then arm-linux-gnueabihf-gcc "${FLAGS[@]}" -o sps-repetido-armhf.so sps-repetido.c -ldl; fi
if ! command -v aarch64-linux-gnu-gcc >/dev/null && command -v cc >/dev/null; then
  case "$(uname -m)" in
    aarch64) cc "${FLAGS[@]}" -o sps-repetido-arm64.so sps-repetido.c -ldl ;;
    armv7l | armv6l) cc "${FLAGS[@]}" -o sps-repetido-armhf.so sps-repetido.c -ldl ;;
  esac
fi
ls -l sps-repetido-*.so
