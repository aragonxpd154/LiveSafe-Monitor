/*
 * sps-repetido.c — LiveSafe Monitor (Marcos Silva dos Santos — MIT)
 *
 * Faz o encoder H.264 por hardware do Raspberry Pi (bcm2835-codec, usado pelo h264_v4l2m2m do ffmpeg)
 * repetir o SPS/PPS antes de cada quadro-chave.
 *
 * Por quê: o driver vem com V4L2_CID_MPEG_VIDEO_REPEAT_SEQ_HEADER = 0 e o ffmpeg não liga esse controle
 * nem preenche o extradata. Aí só o primeiro segmento HLS tem SPS/PPS, e um navegador que entra no ao vivo
 * (hls.js) nunca consegue montar o vídeo: o player fica girando, sem resolução e com o buffer vazio.
 *
 * Como: é carregado no ffmpeg com LD_PRELOAD. Quando o ffmpeg configura o encoder (VIDIOC_S_EXT_CTRLS da
 * classe MPEG com HEADER_MODE):
 *   - troca o HEADER_MODE pedido pelo ffmpeg (SEPARATE) por JOINED_WITH_1ST_FRAME. Separado, cada SPS/PPS
 *     repetido sairia num buffer próprio com o mesmo horário do quadro seguinte, e o muxer HLS do ffmpeg
 *     pararia com "non monotonically increasing dts" / Conversion failed;
 *   - liga REPEAT_SEQ_HEADER no mesmo descritor.
 * Os controles do bcm2835-codec valem por contexto aberto, então isso precisa ser feito dentro do próprio
 * ffmpeg. Em qualquer outro dispositivo ou chamada, não faz nada.
 *
 * Compilar: deploy/pi/compilar-sps.sh (gera sps-repetido-arm64.so e sps-repetido-armhf.so)
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <linux/videodev2.h>
#include <stdarg.h>
#include <stddef.h>
/* <sys/ioctl.h> fica de fora de propósito: no armhf com time_t de 64 bits ele renomeia ioctl para
 * __ioctl_time64. Aqui os dois nomes são exportados, cada um chamando o original de mesmo nome. */

typedef int (*ioctl_fn)(int, unsigned long, ...);

/* Devolve 1 quando tratou a chamada (HEADER_MODE do encoder) e já guardou o resultado em *ret. */
static int repete_sps(ioctl_fn real, int fd, unsigned long request, void *arg, int *ret)
{
    if (request != VIDIOC_S_EXT_CTRLS || !arg || !real)
        return 0;
    const struct v4l2_ext_controls *c = arg;
    if (c->ctrl_class != V4L2_CTRL_CLASS_MPEG || c->count != 1 || !c->controls ||
        c->controls[0].id != V4L2_CID_MPEG_VIDEO_HEADER_MODE)
        return 0;

    struct v4l2_ext_control modo = c->controls[0];
    struct v4l2_ext_controls set = *c;
    modo.value = V4L2_MPEG_VIDEO_HEADER_MODE_JOINED_WITH_1ST_FRAME;
    set.controls = &modo;
    *ret = real(fd, VIDIOC_S_EXT_CTRLS, &set);
    if (*ret < 0) /* encoder sem esse modo: segue com o pedido original e sem repetir (o LiveSafe confere) */
        *ret = real(fd, request, arg);
    else {
        struct v4l2_ext_control rep = { .id = V4L2_CID_MPEG_VIDEO_REPEAT_SEQ_HEADER, .value = 1 };
        struct v4l2_ext_controls r = { .ctrl_class = V4L2_CTRL_CLASS_MPEG, .count = 1, .controls = &rep };
        real(fd, VIDIOC_S_EXT_CTRLS, &r);
    }
    return 1;
}

#define EMBRULHO(nome)                                                  \
    int nome(int fd, unsigned long request, ...)                        \
    {                                                                   \
        static ioctl_fn real;                                           \
        va_list ap;                                                     \
        void *arg;                                                      \
        va_start(ap, request);                                          \
        arg = va_arg(ap, void *);                                       \
        va_end(ap);                                                     \
        if (!real)                                                      \
            real = (ioctl_fn)dlsym(RTLD_NEXT, #nome);                   \
        if (!real)                                                      \
            return -1;                                                  \
        int ret;                                                        \
        if (repete_sps(real, fd, request, arg, &ret))                   \
            return ret;                                                 \
        return real(fd, request, arg);                                  \
    }

EMBRULHO(ioctl)
#if defined(__arm__)
EMBRULHO(__ioctl_time64)
#endif
