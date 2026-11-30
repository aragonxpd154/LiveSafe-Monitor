#!/usr/bin/env bash
# Prepara o Raspberry Pi 4 para a placa LiveSafe Lite (Marcos Silva dos Santos — MIT).
#
#   sudo /opt/livesafe/deploy/lite/configurar-lite.sh            liga a Lite (pede reinício)
#   sudo /opt/livesafe/deploy/lite/configurar-lite.sh --remover  tira tudo o que este script pôs
#
# O que faz:
#   - config.txt: módulo de captura TC358743 (vídeo + áudio I2S), ventoinha no GPIO 17 e os LEDs de painel
#     nos GPIO 5 / 6 / 13, num bloco marcado "LiveSafe Lite" (rodar de novo só reescreve o bloco);
#   - cmdline.txt: cma=96M, só se a memória CMA atual for menor que isso (o TC358743 precisa dela);
#   - regra do udev para o serviço (usuário livesafe) acender os LEDs sem ser root;
#   - instala o v4l-utils (v4l2-ctl), que grava o EDID e lê o formato do HDMI.
set -euo pipefail

[[ $EUID -eq 0 ]] || {
  echo "Rode com sudo: sudo $0 $*" >&2
  exit 1
}
BOOTCFG=/boot/firmware/config.txt
[[ -f "$BOOTCFG" ]] || BOOTCFG=/boot/config.txt
CMDLINE=/boot/firmware/cmdline.txt
[[ -f "$CMDLINE" ]] || CMDLINE=/boot/cmdline.txt
RULE=/etc/udev/rules.d/99-livesafe-lite.rules
MARCA_CMA=/etc/livesafe-lite-cma # existe só se o cma=96M foi posto por este script
INICIO="# >>> LiveSafe Lite (não edite entre as marcas; use deploy/lite/configurar-lite.sh)"
FIM="# <<< LiveSafe Lite"

[[ -f "$BOOTCFG" ]] || {
  echo "Não achei o config.txt do Raspberry Pi ($BOOTCFG). Isto é um Raspberry Pi?" >&2
  exit 1
}

tirar_bloco() {
  local tmp
  tmp=$(mktemp)
  awk -v a="$INICIO" -v b="$FIM" '$0==a{skip=1;next} $0==b{skip=0;next} !skip' "$BOOTCFG" >"$tmp"
  cat "$tmp" >"$BOOTCFG"
  rm -f "$tmp"
}

if [[ "${1:-}" == "--remover" ]]; then
  cp -a "$BOOTCFG" "$BOOTCFG.livesafe-bak"
  tirar_bloco
  if [[ -f "$MARCA_CMA" ]]; then
    sed -i '1 s/ cma=96M//' "$CMDLINE"
    rm -f "$MARCA_CMA"
  fi
  rm -f "$RULE"
  udevadm control --reload 2>/dev/null || true
  echo "LiveSafe Lite removida do config.txt. Reinicie o Pi (sudo reboot)."
  exit 0
fi

grep -qa "Raspberry Pi 4\|Raspberry Pi Compute Module 4" /proc/device-tree/model 2>/dev/null ||
  echo "Aviso: a LiveSafe Lite foi feita para o Raspberry Pi 4 ($(tr -d '\0' 2>/dev/null </proc/device-tree/model || echo '?'))."

if ! command -v v4l2-ctl >/dev/null; then
  echo "Instalando o v4l-utils…"
  apt-get install -y -qq v4l-utils >/dev/null
fi

cp -a "$BOOTCFG" "$BOOTCFG.livesafe-bak"
tirar_bloco
cat >>"$BOOTCFG" <<EOF
$INICIO
[all]
# Captura HDMI: módulo TC358743 no conector CAMERA (vídeo CSI-2) e áudio I2S nos GPIO 18/19/20
camera_auto_detect=0
dtoverlay=tc358743
dtoverlay=tc358743-audio
# Ventoinha de 12 V (BC337 no GPIO 17): liga a 60 °C
dtoverlay=gpio-fan,gpiopin=17,temp=60000
# LEDs de painel: OK, ALARME, STREAMING
dtoverlay=gpio-led,gpio=5,label=livesafe-ok
dtoverlay=gpio-led,gpio=6,label=livesafe-alarme
dtoverlay=gpio-led,gpio=13,label=livesafe-stream
$FIM
EOF

# Memória CMA: o TC358743 em 1080p precisa de ~96 MB contíguos.
CMA_KB=$(awk '/^CmaTotal:/ {print $2}' /proc/meminfo 2>/dev/null || echo 0)
if [[ -f "$CMDLINE" ]] && ((${CMA_KB:-0} < 98304)) && ! grep -q 'cma=' "$CMDLINE"; then
  sed -i '1 s/$/ cma=96M/' "$CMDLINE"
  touch "$MARCA_CMA"
  echo "cmdline.txt: cma=96M"
fi

# LEDs: o serviço roda como "livesafe"; o udev libera brightness e trigger para o grupo dele.
cat >"$RULE" <<'EOF'
# Instalado pelo LiveSafe (deploy/lite/configurar-lite.sh): LEDs de painel da LiveSafe Lite
SUBSYSTEM=="leds", KERNEL=="livesafe-*", RUN+="/bin/sh -c 'chgrp livesafe /sys%p/brightness /sys%p/trigger && chmod g+w /sys%p/brightness /sys%p/trigger'"
EOF
udevadm control --reload 2>/dev/null || true
if id livesafe &>/dev/null; then
  for g in video audio gpio; do getent group "$g" >/dev/null && usermod -aG "$g" livesafe; done
fi

echo "LiveSafe Lite configurada em $BOOTCFG (cópia anterior em $BOOTCFG.livesafe-bak)."
echo "Reinicie o Pi (sudo reboot). Depois, no painel, em /setup, escolha a entrada \"TC358743 HDMI -> CSI-2 (LiveSafe Lite)\"."
