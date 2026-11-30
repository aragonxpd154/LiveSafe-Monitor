"""LiveSafe Lite v1.0 descrita como código - Marcos Silva dos Santos (MarcosObel).

Placa de expansão para o Raspberry Pi 4 (formato HAT, 65 x 56,5 mm), só com componentes de furo
passante encontrados em loja de eletrônica comum no Brasil:

- entrada de 12 V com fusível de vidro, diodo contra inversão e TVS contra surto;
- regulador chaveado LM2576T-5.0 (5 V / 3 A) que alimenta o Pi pelos pinos 2 e 4 do GPIO;
- 4 LEDs de painel (energia, OK, alarme, streaming) e controle de ventoinha de 12 V;
- passagem do cabo do módulo HDMI -> CSI-2 (TC358743) e conector do áudio I2S desse módulo.

A captura do HDMI é feita por um módulo pronto com saída de áudio I2S (Geekworm C790 ou equivalente),
ligado no conector de câmera do Pi. O áudio vem por I2S para os GPIO 18/19/20.

Uso dos GPIO (BCM): 5 LED_OK, 6 LED_ALM, 13 LED_STREAM, 17 ventoinha, 18/19/20 I2S (PCM).
"""
import parts
import designs


class Lite(designs.Board):
    title = 'LiveSafe Lite'
    rev = '1.0'
    root = {
        'title': 'LiveSafe Lite v1.0 - esquema elétrico',
        'intro': 'Placa de expansão (formato HAT) do Raspberry Pi 4 para o LiveSafe Monitor: 12 V, LEDs de painel, '
                 'ventoinha e o áudio I2S do módulo de captura HDMI -> CSI-2. Só componentes de furo passante.',
        'rails': ['+12V_IN -> fusível 5x20 (2,5 A retardo) -> 1N5822 (inversão) -> +12V; TVS P6KE18A contra surto',
                  '+12V -> LM2576T-5.0 (52 kHz) + 100 uH + 1N5822 -> +5V -> PTC 3 A -> +5V_PI (pinos 2 e 4 do GPIO)',
                  '+12V -> ventoinha (chaveada pelo BC337 no GPIO 17)'],
        'buses_title': 'GPIO do Raspberry Pi 4',
        'buses': ['GPIO 5 / 6 / 13: LEDs OK, ALARME e STREAMING (3,3 V, 330 Ohm)',
                  'GPIO 17: ventoinha (dtoverlay=gpio-fan, liga pela temperatura do processador)',
                  'GPIO 18 / 19 / 20: I2S (BCK / LRCK / DATA) do módulo HDMI -> CSI-2 (dtoverlay=tc358743-audio)',
                  'Cabo de 15 vias do módulo de captura: passa pelo rasgo da placa até o conector CAMERA do Pi'],
    }


def build():
    parts.build()
    b = Lite()
    entrada(b)
    gpio(b)
    painel(b)
    designs.check(b)
    return b


def entrada(b):
    b.sheet('alimentacao', 'Alimentação 12 V -> 5 V',
            'Entrada de 12 V do abrigo (9 a 18 V) protegida por fusível de vidro, diodo Schottky em série contra '
            'inversão e TVS de 600 W contra surto. O LM2576T-5.0 gera os 5 V do Raspberry Pi (até 3 A) e alimenta o '
            'Pi pelos pinos 2 e 4 do GPIO, através de um fusível rearmável.',
            ['Não ligue a fonte USB-C do Pi junto com os 12 V: a placa já alimenta o Pi.',
             'O LM2576 trabalha morno a 2 A; use um dissipador pequeno (TO-220) se a ventoinha não ficar sobre ele.'])
    b.group('Entrada de 12 V e proteção')
    b.part('TERM_2P_KRE', '12 V', {'1': '+12V_IN', '2': 'GND'}, ref='J1')
    b.two('F_5X20', '2,5 A retardo', '+12V_IN', 'VIN_F', 'F', note='Fusível de vidro 5x20 mm 2,5 A (T)')
    b.D('D_DO201', '1N5822', '+12V', 'VIN_F', note='Proteção contra inversão de polaridade')
    b.D('TVS_DO15', 'P6KE18A', '+12V', 'GND', note='TVS unidirecional 18 V / 600 W')
    b.C('470uF 35V', '+12V', 'GND', 'CP', fp='Capacitor_THT:CP_Radial_D10.0mm_P5.00mm')
    b.comps[b.grp[1][-1]].sym = 'CP_D10'
    b.two('C_DISC', '100nF', '+12V', 'GND', 'C')
    b.group('Regulador 5 V / 3 A (LM2576T-5.0)')
    b.part('LM2576T-5', 'LM2576T-5.0', {'VIN': '+12V', 'OUT': '5V_SW', 'GND': 'GND', 'FB': '+5V', 'ON_OFF': 'GND'},
           ref='U1')
    b.D('D_DO201', '1N5822', '5V_SW', 'GND', note='Diodo de roda livre (Schottky 3 A)')
    b.L('L_RAD12', '100uH 3A', '5V_SW', '+5V')
    b.two('CP_D10', '1000uF 10V', '+5V', 'GND', 'C', note='Baixa ESR')
    b.two('C_DISC', '100nF', '+5V', 'GND', 'C')
    b.two('PTC_RAD', '3 A', '+5V', '+5V_PI', 'F', note='Fusível rearmável 3 A (RXEF300 / MF-RG300)')
    b.R('1k', '+5V_PI', 'LED_PWR_A', 'AX')
    b.D('LED_3MM', 'verde (energia)', 'GND', 'LED_PWR_A')


def gpio(b):
    b.sheet('gpio', 'Raspberry Pi: GPIO e captura',
            'Soquete fêmea de 40 pinos, montado embaixo da placa, que encaixa no GPIO do Raspberry Pi 4. Pelos pinos '
            '2 e 4 entram os 5 V da placa. Os GPIO 18, 19 e 20 recebem o áudio I2S do módulo de captura HDMI -> CSI-2.',
            ['Módulo de captura: TC358743 com áudio I2S (Geekworm C790 ou equivalente). O cabo de 15 vias passa pelo '
             'rasgo da placa até o conector CAMERA.',
             'No /boot/firmware/config.txt: dtoverlay=tc358743 e dtoverlay=tc358743-audio (o instalador faz isso).'])
    b.group('Soquete do GPIO (40 pinos)')
    nets = {'5V': '+5V_PI', 'GND': 'GND', 'GPIO5': 'LED_OK', 'GPIO6': 'LED_ALM', 'GPIO13': 'LED_STREAM',
            'GPIO17': 'FAN_CTL', 'GPIO18': 'I2S_BCK', 'GPIO19': 'I2S_LRCK', 'GPIO20': 'I2S_DATA'}
    b.part('RPI_GPIO_40', 'Raspberry Pi GPIO', nets, ref='J2')
    b.group('Áudio I2S do módulo de captura')
    b.part('HDR_1x04', 'I2S', {'1': 'I2S_BCK', '2': 'I2S_LRCK', '3': 'I2S_DATA', '4': 'GND'}, ref='J3',
           note='1 SCK/BCK, 2 WFS/LRCK, 3 SD/DATA, 4 GND')
    b.group('Fixação')
    for i in range(1, 5):
        b.part('MH_M25', 'M2,5', {'1': 'GND'}, ref=f'H{i}')


def painel(b):
    b.sheet('painel', 'Painel: LEDs e ventoinha',
            'LEDs de 3 mm acionados direto pelos GPIO (3,3 V, cerca de 4 mA) e ventoinha de 12 V chaveada por um BC337. '
            'O LiveSafe acende OK quando todos os canais estão normais, ALARME com qualquer alarme ativo e STREAMING '
            'enquanto o vídeo ao vivo está sendo gerado. A ventoinha é ligada pelo próprio Linux conforme a temperatura '
            '(dtoverlay=gpio-fan).',
            ['Ventoinha de até 300 mA em 12 V.'])
    b.group('LEDs de painel')
    for net, cor in (('LED_OK', 'verde (OK)'), ('LED_ALM', 'vermelho (alarme)'), ('LED_STREAM', 'amarelo (streaming)')):
        b.R('330', net, net + '_A', 'AX')
        b.D('LED_3MM', cor, 'GND', net + '_A')
    b.group('Ventoinha 12 V')
    b.R('470', 'FAN_CTL', 'FAN_B', 'AX')
    b.R('10k', 'FAN_B', 'GND', 'AX')
    b.part('BC337', 'BC337', {'B': 'FAN_B', 'C': 'FAN_N', 'E': 'GND'}, ref='Q1')
    b.D('D_DO35', '1N4148', '+12V', 'FAN_N', note='Roda livre da ventoinha')
    b.part('FAN_2P', 'Ventoinha 12 V', {'+12V': '+12V', 'FAN-': 'FAN_N'}, ref='J4')


if __name__ == '__main__':
    b = build()
    print(len(b.comps), 'componentes')
    for c in sorted(b.comps.values(), key=lambda c: c.ref):
        print(f'{c.ref:5} {c.value:22} {c.sym:12} {c.fp}')
