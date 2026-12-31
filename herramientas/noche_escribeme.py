"""assets/yo-programando.gif -> assets/yo-noche.webp y .jpg: los 12 cuadros en fila, con la pieza a oscuras
y la vista de la ventana pintada de nuevo (cielo, luna, cerros y ciudad)."""
import sys
from PIL import Image, ImageSequence
g = Image.open('assets/yo-programando.gif'); W, H = g.size; FIN = 154
LAMAS = {y for a in (13, 28, 41, 54, 67, 80) for y in range(a, a + 4)}
POSTES = set(range(12, 20)) | set(range(141, 150)) | set(range(165, 178))
CERROS = [(0, 122), (22, 117), (40, 103), (62, 116), (83, 106), (108, 118), (132, 125), (178, 130)]

def cerro(x):
    for (a, ya), (b, yb) in zip(CERROS, CERROS[1:]):
        if a <= x <= b: return round((ya + (yb - ya) * (x - a) / (b - a)) / 2) * 2

def contorno(p):
    """Por fila, primer x que ya es Claudio: pelo oscuro arriba, contorno encendido o piel abajo."""
    osc = lambda x, y, n: max(p[x, y]) < n
    crudo = {}
    for y in range(5, FIN + 3):
        x = None
        if y < 108:
            for k in range(112, 165):
                if osc(k, y, 85) and osc(k + 1, y, 95):
                    if 139 <= k <= 149 and sum(osc(j, y, 110) for j in range(151, 161)) < 5: continue  # poste, no pelo
                    x = k - 5; break
        elif y < 124:  # el cielo encendido se parece al contorno: exige pelo oscuro pegado
            x = next((k for k in range(108, 160) if p[k, y][2] < 98 and p[k + 1, y][2] < 98 and any(osc(j, y, 100) for j in range(k + 1, k + 8))), None)
        elif sum(p[k, y][2] < 98 for k in range(98, 112)) < 5:
            x = next((k for k in range(108, 166) if p[k, y][2] < 98 and p[k + 1, y][2] < 98), None)
        if x: crudo[y] = x
    fin = {}
    for y in range(5, FIN + 3):
        cerca = sorted(crudo[k] for k in range(y - (9 if y > 92 else 3), y + (10 if y > 92 else 4)) if k in crudo)
        fin[y] = cerca[len(cerca) // 2] if len(cerca) > 3 else 178
    return fin

def vista(x, y, c):
    if y < cerro(x):
        m = (x - 98) ** 2 + (y - 49) ** 2
        if m <= 104: return (224, 208, 190) if (x - 95) ** 2 + (y - 51) ** 2 <= 5 or (x - 102) ** 2 + (y - 47) ** 2 <= 3 else (255, 242, 208)
        k = min(1, max(0, (y // 4 * 4 + (2 if (x + y) % 2 and y % 4 == 3 else 0)) / 118))
        return (24 + 66 * k, 22 + 28 * k, 74 + 62 * k)
    if c[0] < 175 and c[1] < 85 and y > 124: return (24, 18, 60)      # edificios
    return (52, 34, 100) if y < 132 else (44, 30, 90)

hoja = Image.new('RGB', (W * 12, H))
for i, f in enumerate(ImageSequence.Iterator(g)):
    p = f.convert('RGB').load(); o = Image.new('RGB', (W, H)); q = o.load(); fin = contorno(p)
    for y in range(H):
        for x in range(W):
            c = r, gg, b = p[x, y]
            planta = y > 106 and x < 50 and r < 200 and (b < 75 or gg > r * .8)
            poste = x in POSTES and y < 118
            if 4 < y < FIN and x < min(fin[y], 173) and not planta and not poste:
                n = (r * .5, gg * .42, b * .3 + 48) if y in LAMAS else vista(x, y, c)
            elif b > 150 and gg > 120 and r < 150: n = c                      # pantallas y logos siguen encendidos
            elif r > 235 and gg > 190 and b < 90 and x > 230: n = c           # destellos del pulgar
            else: n = (r * .66, gg * .60, b * .86)
            q[x, y] = tuple(min(255, int(v)) for v in n)
    if i == 0: o.save('assets/yo-noche.jpg', quality=88)
    hoja.paste(o, (i * W, 0))
hoja.save('assets/yo-noche.webp', quality=84, method=6)
if len(sys.argv) > 1:
    v = Image.new('RGB', (W * 4, H * 2))
    for j, i in enumerate((0, 1, 3, 4, 5, 7, 9, 11)): v.paste(hoja.crop((i*W, 0, i*W+W, H)), (j % 4 * W, j // 4 * H))
    v.save(sys.argv[1])
