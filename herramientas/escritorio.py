"""Saca de assets/yo-pixel.jpg las piezas de la portada animada -> assets/escritorio.png
Celdas de 340 x 345: [0] ventana de noche, [1] zona de cielo donde se ve el sol, [2] cielo sin sol, [3] sol."""
from PIL import Image
W, H = 340, 345
b = Image.open('assets/yo-pixel.jpg').convert('RGB').crop((0, 0, W, H)); p = b.load()
# hasta qué x llega la ventana en cada tramo de altura (después viene el contorno de la cabeza)
BORDE = [(6,0),(53,323),(60,313),(67,307),(74,288),(81,281),(87,276),(94,269),(101,263),(116,256),(135,250),(156,239),
         (165,243),(178,243),(192,239),(204,239),(231,244),(256,249),(277,245),(290,249),(342,245),(345,0)]
LAMAS = [(19,27),(45,54),(73,82),(100,110),(127,136),(156,166),(184,193)]
def borde(y): return next(x for lim, x in BORDE if y < lim)
def lama(y): return any(a <= y < z for a, z in LAMAS) or 316 <= y < 323
def planta(x, y):
    if y < 236 or x > 95: return False
    r, g, bl = p[x, y]; return bl < 85 or g > r or max(r, g, bl) < 75
def dentro(x, y):
    if x >= borde(y) or 11 <= x <= 25: return False
    if y >= 334 and x < 141: return False
    return not planta(x, y)
def cima(x):
    for y in range(216, 262):
        r, g, bl = p[x, y]
        if g < 112 and bl > 78: return y
    return 262
CIMA = [cima(x) for x in range(W)]
hoja = Image.new('RGBA', (W * 4, H)); q = hoja.load()
esfera = lambda x, y: p[x, y][0] > 240 and p[x, y][1] > 222 and p[x, y][2] > 95
for y in range(H):
    for x in range(W):
        if not dentro(x, y): continue
        r, g, bl = p[x, y]; cielo = y < CIMA[x]
        if lama(y): n = (r * .42, g * .34, bl * .3 + 62)
        elif cielo:
            t = y / 235; base = (20 + 44 * t, 20 + 22 * t, 62 + 52 * t); nube = max(0, r - bl) / 255 if y < 170 else .25
            n = tuple(a + c * nube for a, c in zip(base, (46, 26, 44)))
        elif y < 264: n = (r * .24 + 6, g * .22 + 8, bl * .36 + 22)
        else: n = (r * .22, g * .2, bl * .3 + 12)
        q[x, y] = tuple(int(v) for v in n) + (255,)
        if cielo and not 204 <= y < 212: q[W + x, y] = (255, 255, 255, 255)
        # cielo sin sol: cada mitad copia el color de su lado
        if cielo and 176 <= y < 236 and 76 <= x < 142:
            f = 74 if x < 108 else 146
            q[2 * W + x, y] = p[f if y < CIMA[f] else (60 if x < 108 else 150), min(y, 219)] + (255,)
# luna, detrás de las lamas
C = 6
for j in range(9):
    for i in range(9):
        if (i - 4) ** 2 + (j - 4) ** 2 > 18: continue
        color = (222, 208, 176, 255) if (i, j) in {(2, 2), (3, 2), (5, 5), (6, 5), (5, 6), (3, 7)} else (255, 243, 205, 255)
        for dy in range(C):
            for dx in range(C):
                x, y = 176 + i * C + dx, 60 + j * C + dy
                if dentro(x, y) and not lama(y): q[x, y] = color
# el sol entero, en celdas de 6 px como el original
for j in range(9):
    for i in range(9):
        if (i - 4) ** 2 + (j - 4) ** 2 <= 18:
            for dy in range(C):
                for dx in range(C): q[3 * W + i * C + dx, j * C + dy] = (255, 238, 122, 255)
hoja.save('assets/escritorio.png', optimize=True)
