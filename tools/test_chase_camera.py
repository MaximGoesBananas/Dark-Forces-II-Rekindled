"""Exercise the chase camera through vertical at several player headings."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

src = Path(sys.argv[1]) / "src"
camera = (src / "Engine/sithCamera.c").read_text()
matrix = (src / "Primitives/rdMatrix.c").read_text()
vector = (src / "Primitives/rdVector.c").read_text()


def function(source, signature):
    start = source.index(signature)
    return source[start:source.index("\n}", start) + 2] + "\n"


start = camera.index("if (jkRpg_IsActive(focusThing))", camera.index("case 4:"))
aim = camera[camera.index("{", start):camera.index("else", start)]
code = r"""
#include <assert.h>
#include <math.h>
#define stdMath_Sqrt sqrtf
typedef float flex_t;
typedef struct { flex_t x,y,z; } rdVector3;
typedef struct { rdVector3 rvec,lvec,uvec,scale; } rdMatrix34;
typedef struct { rdMatrix34 orient; } SithCamera;
"""
for name in ("rdVector3* rdVector_Sub3(", "flex_t rdVector_Dot3(", "flex_t rdVector_Len3(",
             "flex_t rdVector_Normalize3Acc("):
    code += function(vector, name)
code += function(matrix, "void rdMatrix_Normalize34(")
code += r"""
int main(void) {
    for (int h = 0; h < 360; h += 15) {
        float a = h * M_PI / 180;
        rdVector3 right = {cosf(a), sinf(a), 0};
        rdVector3 previous = {0};
        for (int step = -890; step <= 890; ++step) {
            float p = step * M_PI / 1800;
            rdVector3 forward = {-sinf(a)*cosf(p), cosf(a)*cosf(p), sinf(p)};
            rdVector3 up = {sinf(a)*sinf(p), -cosf(a)*sinf(p), cosf(p)};
            SithCamera cam = {.orient={.rvec=right, .lvec=forward, .uvec=up}}, *pCamera = &cam;
            rdMatrix34 out = {0};
            rdVector3 eye = {-.2f*forward.x+.06f*up.x, -.2f*forward.y+.06f*up.y, -.2f*forward.z+.06f*up.z};
            cam.orient.scale = eye;
            out.scale = (rdVector3){.3f*forward.x, .3f*forward.y, .3f*forward.z};
""" + aim + r"""
            assert(rdVector_Dot3(&cam.orient.rvec, &right) > .99999f);
            assert(rdVector_Dot3(&cam.orient.lvec, &forward) > .99f);
            if (step > -890) assert(rdVector_Dot3(&cam.orient.uvec, &previous) > .99999f);
            previous = cam.orient.uvec;
        }
    }
}
"""
with tempfile.TemporaryDirectory(dir=os.environ.get("JK_SCRATCH")) as tmp:
    exe = Path(tmp) / "camera"
    subprocess.run(["cc", "-x", "c", "-", "-lm", "-o", str(exe)], input=code, text=True, check=True)
    subprocess.run([str(exe)], check=True)
