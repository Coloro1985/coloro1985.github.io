"""assets/yo-programando.gif -> assets/yo-noche.webp: los 12 cuadros en fila, con la pieza y la ventana de noche."""
import sys
from PIL import Image, ImageSequence
g = Image.open('assets/yo-programando.gif'); W, H = g.size; FIN = 157

def contorno(p):
    """Por fila, primer x que ya es Claudio: pelo oscuro arriba, contorno encendido o piel abajo."""
    crudo = {}
    for y in range(5, FIN):
        if sum(p[x, y][2] < 125 and p[x, y][0] > 235 for x in (96, 100, 104, 108)) >= 3 and y > 106: continue  # lama
        if y < 108: x = next((x for x in range(112, 166) if max(p[x, y]) < 85 and max(p[x+1, y]) < 95), None); x = x and x - 5
        else: x = next((x for x in range(108, 166) if p[x, y][2] < 98 and p[x+1, y][2] < 98), None)
        if x: crudo[y] = x
    fin = {}
    for y in range(5, FIN):
        cerca = sorted(crudo[k] for k in range(y - 5, y + 6) if k in crudo)
        fin[y] = cerca[len(cerca) // 2] if cerca else 166
    return fin

hoja = Image.new('RGB', (W * 12, H))
for i, f in enumerate(ImageSequence.Iterator(g)):
    p = f.convert('RGB').load(); o = Image.new('RGB', (W, H)); q = o.load(); fin = contorno(p)
    for y in range(H):
        for x in range(W):
            r, gg, b = p[x, y]
            planta = y > 100 and x < 48 and (b < 85 or gg > r)
            if 4 < y < FIN and 20 <= x < fin[y] and not planta and not (x < 80 and y > 150):
                fila = [p[k, y] for k in (92, 98, 104)]
                lama = all(c[0] > 225 and c[1] > 120 and c[2] < 135 for c in fila) and (y < 74 or y > 106)
                if lama: n = (r * .42, gg * .34, b * .3 + 62)
                elif y < 106 and not (y > 92 and b > 118 and r < 235):
                    t = y / 106; k = max(0, r - b) / 255 * .8 if y < 74 else .2; n = (20 + 44*t + 46*k, 20 + 22*t + 26*k, 62 + 52*t + 44*k)
                else: n = (r * .24, gg * .22, b * .34 + 14)
            elif b > 150 and gg > 120 and r < 150: n = (r, gg, b)                # pantallas y logos siguen encendidos
            elif r > 235 and gg > 190 and b < 90 and x > 230: n = (r, gg, b)     # destellos del pulgar
            else: n = (r * .66, gg * .60, b * .86)
            q[x, y] = tuple(min(255, int(v)) for v in n)
    hoja.paste(o, (i * W, 0))
hoja.save('assets/yo-noche.webp', quality=82, method=6)
if len(sys.argv) > 1:
    v = Image.new('RGB', (W * 4, H * 2))
    for j, i in enumerate((0, 1, 2, 4, 6, 7, 8, 9)): v.paste(hoja.crop((i*W, 0, i*W+W, H)), (j % 4 * W, j // 4 * H))
    v.save(sys.argv[1])
