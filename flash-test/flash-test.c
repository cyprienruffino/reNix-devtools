// A native AppLoad app that shows which refreshes flash on the screen: one
// thing every few seconds, numbered in xochitl's log, for someone to watch.
// Installed by rm-flash-test.
#include <fcntl.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

#define STEP_SECONDS 5
enum { FAST = 1, UI = 4 };

// AppLoad's messages (its src/qtfb/common.h)
struct client_message {
    uint8_t type;
    union {
        struct { int key; uint8_t format; } init;
        struct { int type, x, y, w, h; } update;
        int mode;
    };
};
struct server_message {
    uint8_t type;
    union {
        struct { int shm_key; size_t shm_size; } init;
        int other[5];
    };
};

static int fd, width, height;
static uint16_t *pixels;

static void tell(struct client_message message)
{
    if (send(fd, &message, sizeof message, MSG_NOSIGNAL) < 0) {
        exit(0); // the window was closed
    }
}

static void set_mode(int mode) { tell((struct client_message) { .type = 5, .mode = mode }); }

static void refresh(int x, int y, int w, int h)
{
    tell((struct client_message) { .type = 1, .update = { 1, x, y, w, h } });
}

static void fill(int x, int y, int w, int h, uint16_t color)
{
    for (int j = y; j < y + h; j++) {
        for (int i = x; i < x + w; i++) {
            pixels[j * width + i] = color;
        }
    }
}

// The stripes, moved by half of one each time
static void stripes(bool moved)
{
    fill(60, 400, width - 120, height - 460, 0xffff);
    for (int y = 400 + (moved ? 30 : 0); y < height - 90; y += 60) {
        fill(60, y, width - 120, 24, 0);
    }
}

// Something small: a square at the top
static void square(int n)
{
    fill(60 + n * 120, 120, 80, 80, 0);
    refresh(60 + n * 120, 120, 80, 80);
}

static bool is_move(void)
{
    char text[256] = { 0 };
    FILE *f = fopen("/proc/device-tree/compatible", "r");
    if (f) {
        const size_t n = fread(text, 1, sizeof text - 1, f);
        fclose(f);
        for (size_t i = 0; i < n; i++) {
            text[i] = text[i] ? text[i] : ' ';
        }
    }
    return strstr(text, "imx93") != NULL;
}

int main(void)
{
    const char *key = getenv("QTFB_KEY");
    if (!key) {
        fprintf(stderr, "flash-test: start it from AppLoad\n");
        return 1;
    }
    const bool move = is_move();
    width = move ? 954 : 1620;
    height = move ? 1696 : 2160;
    fd = socket(AF_UNIX, SOCK_SEQPACKET, 0);
    struct sockaddr_un where = { .sun_family = AF_UNIX, .sun_path = "/tmp/qtfb.sock" };
    if (connect(fd, (struct sockaddr *)&where, sizeof where) != 0) {
        perror("flash-test: AppLoad");
        return 1;
    }
    tell((struct client_message) { .type = 0, .init = { atoi(key), move ? 6 : 3 } });
    struct server_message reply;
    do {
        if (recv(fd, &reply, sizeof reply, 0) < 1) {
            perror("flash-test: no answer from AppLoad");
            return 1;
        }
    } while (reply.type != 0);
    char name[64];
    snprintf(name, sizeof name, "/dev/shm/qtfb_%d", reply.init.shm_key);
    const int shm = open(name, O_RDWR);
    pixels = shm < 0 ? MAP_FAILED : mmap(NULL, reply.init.shm_size, PROT_READ | PROT_WRITE, MAP_SHARED, shm, 0);
    if (pixels == MAP_FAILED) {
        perror("flash-test: the framebuffer");
        return 1;
    }

    fill(0, 0, width, height, 0xffff);
    stripes(false);
    set_mode(UI);
    refresh(0, 0, width, height);
    static const char *const steps[] = {
        "small, UI mode", "nothing: to fast mode", "small, fast mode", "nothing: to UI mode",
        "small, UI mode", "large, UI mode", "large, fast mode",
    };
    for (int step = 0; step < 7; step++) {
        sleep(STEP_SECONDS);
        fprintf(stderr, "flash-test: %d. %s\n", step + 1, steps[step]);
        switch (step) {
        case 1: set_mode(FAST); break;
        case 3: set_mode(UI); break;
        case 5: stripes(true); refresh(60, 400, width - 120, height - 460); break;
        case 6: set_mode(FAST); stripes(false); refresh(60, 400, width - 120, height - 460); break;
        default: square(step / 2); break;
        }
    }
    sleep(STEP_SECONDS);
    return 0;
}
